#!/usr/bin/env python3
"""OA-first PDF resolver with a per-paper acquisition ledger.

Part of the `paper-acquisition` skill. Resolves each DOI through legitimate
open-access routes (Unpaywall -> Crossref -> OpenAlex -> Europe PMC -> bioRxiv),
downloads the first working PDF, and appends one JSONL ledger row per DOI per
run so retries are deliberate, not blind. Never attempts to bypass paywalls.

Usage:
  resolve_oa.py DOI [DOI ...] [--out DIR] [--ledger PATH] [--email ADDR]
  resolve_oa.py --file dois.txt --dry-run

Email (Unpaywall requires one; OpenAlex is politer with one) is taken from
--email or the UNPAYWALL_EMAIL / OA_CONTACT_EMAIL env vars. Without it the
Unpaywall step is skipped and the other routes still run.

Stdlib only — no pip installs needed.
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TIMEOUT = 30


def user_agent(email):
    contact = email or "email-not-set"
    return f"paper-acquisition-skill/0.1 (mailto:{contact})"


def http_json(url, ua):
    """GET url, parse JSON. Returns (data, None) or (None, 'notfound'|error str)."""
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        return None, "notfound" if e.code == 404 else f"http {e.code}"
    except Exception as e:  # URLError, timeout, JSON decode
        return None, str(e)


def resolve_unpaywall(doi, email, ua):
    if not email:
        return [], "skipped (no email)"
    url = f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={urllib.parse.quote(email)}"
    j, err = http_json(url, ua)
    if j is None:
        return [], err
    urls = []
    for loc in [j.get("best_oa_location")] + (j.get("oa_locations") or []):
        if loc:
            for k in ("url_for_pdf", "url"):
                if loc.get(k) and loc[k] not in urls:
                    urls.append(loc[k])
    return urls, None


def resolve_crossref(doi, email, ua):
    """Publisher-declared full-text links (content-type application/pdf) — often
    the highest-quality route for OA publishers like eLife/PLOS."""
    url = f"https://api.crossref.org/works/{urllib.parse.quote(doi)}"
    if email:
        url += f"?mailto={urllib.parse.quote(email)}"
    j, err = http_json(url, ua)
    if j is None:
        return [], err
    urls = []
    for link in ((j.get("message") or {}).get("link") or []):
        if "pdf" in (link.get("content-type") or "") and link.get("URL") not in urls:
            urls.append(link["URL"])
    return urls, None


def resolve_openalex(doi, email, ua):
    url = f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi)}"
    if email:
        url += f"?mailto={urllib.parse.quote(email)}"
    j, err = http_json(url, ua)
    if j is None:
        return [], err
    urls = []
    locs = [j.get("best_oa_location"), j.get("primary_location")] + (j.get("locations") or [])
    for loc in locs:
        if loc and loc.get("pdf_url") and loc["pdf_url"] not in urls:
            urls.append(loc["pdf_url"])
    oa_url = (j.get("open_access") or {}).get("oa_url")
    if oa_url and oa_url not in urls:
        urls.append(oa_url)
    return urls, None


def resolve_europepmc(doi, ua):
    q = urllib.parse.quote(f'DOI:"{doi}"')
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}&format=json&pageSize=5"
    j, err = http_json(url, ua)
    if j is None:
        return [], err
    urls = []
    for res in ((j.get("resultList") or {}).get("result") or []):
        pmcid = res.get("pmcid")
        if pmcid:
            # Both PMC mirrors often serve scripts an HTML interstitial (rejected
            # by the %PDF check downstream) — kept as low-hope fallbacks.
            urls.append(f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/pdf/")
            urls.append(f"https://europepmc.org/articles/{pmcid}?pdf=render")
    return urls, None


def resolve_biorxiv(doi, ua):
    if not doi.startswith("10.1101/"):
        return [], "skipped (not a bioRxiv DOI)"
    j, err = http_json(f"https://api.biorxiv.org/details/biorxiv/{doi}", ua)
    if j is None:
        return [], err
    coll = j.get("collection") or []
    if not coll:
        return [], None
    version = coll[-1].get("version", "1")
    return [f"https://www.biorxiv.org/content/{doi}v{version}.full.pdf"], None


def download_pdf(url, dest, ua):
    """Download url to dest; require %PDF magic. Returns (bytes, None) or (0, err)."""
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "application/pdf,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = r.read()
    except Exception as e:
        return 0, str(e)
    if not data[:5].startswith(b"%PDF"):
        return 0, f"not a PDF (starts {data[:12]!r})"
    dest.write_bytes(data)
    return len(data), None


def safe_name(doi):
    return re.sub(r"[^A-Za-z0-9._-]", "_", doi) + ".pdf"


def load_ledger(path):
    done = {}
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                row = json.loads(line)
                done[row["doi"]] = row
            except Exception:
                continue
    return done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dois", nargs="*", help="DOIs to resolve")
    ap.add_argument("--file", help="file with one DOI per line (# comments ok)")
    ap.add_argument("--out", default="pdfs", help="download directory (default ./pdfs)")
    ap.add_argument("--ledger", default="acquisitions-ledger.jsonl", help="ledger path")
    ap.add_argument("--email", default=None, help="contact email (or UNPAYWALL_EMAIL / OA_CONTACT_EMAIL env)")
    ap.add_argument("--dry-run", action="store_true", help="resolve only: no downloads, no ledger rows")
    ap.add_argument("--force", action="store_true", help="retry DOIs already downloaded per ledger")
    ap.add_argument("--sleep", type=float, default=1.0, help="pause between DOIs (politeness)")
    args = ap.parse_args()

    import os
    email = args.email or os.environ.get("UNPAYWALL_EMAIL") or os.environ.get("OA_CONTACT_EMAIL")
    ua = user_agent(email)

    dois = list(args.dois)
    if args.file:
        for line in pathlib.Path(args.file).read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                dois.append(line)
    if not dois:
        ap.error("no DOIs given")

    out_dir = pathlib.Path(args.out)
    if not args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = pathlib.Path(args.ledger)
    prior = load_ledger(ledger_path)

    summary = []
    for i, doi in enumerate(dois):
        doi = doi.strip().removeprefix("https://doi.org/").removeprefix("doi:")
        prev = prior.get(doi)
        if prev and prev.get("outcome") == "downloaded" and not args.force:
            f = prev.get("file")
            if f and pathlib.Path(f).exists():
                summary.append((doi, "already_downloaded", prev.get("route", ""), f))
                continue

        row = {
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "doi": doi, "routes_tried": [], "outcome": None, "route": None,
            "url": None, "file": None, "bytes": 0, "error": None,
        }
        notfound = 0
        candidates = []  # (route, url)
        for route, fn in (
            ("unpaywall", lambda: resolve_unpaywall(doi, email, ua)),
            ("crossref", lambda: resolve_crossref(doi, email, ua)),
            ("openalex", lambda: resolve_openalex(doi, email, ua)),
            ("europepmc", lambda: resolve_europepmc(doi, ua)),
            ("biorxiv", lambda: resolve_biorxiv(doi, ua)),
        ):
            urls, err = fn()
            row["routes_tried"].append({"route": route, "urls": len(urls), "error": err})
            if err == "notfound":
                notfound += 1
            for u in urls:
                if u not in [c[1] for c in candidates]:
                    candidates.append((route, u))

        if args.dry_run:
            row["outcome"] = "oa_found_dry_run" if candidates else (
                "not_found" if notfound >= 2 else "no_oa_found")
            row["url"] = candidates[0][1] if candidates else None
            row["route"] = candidates[0][0] if candidates else None
        elif not candidates:
            # Both index APIs 404ing usually means the DOI itself is wrong.
            row["outcome"] = "not_found" if notfound >= 2 else "no_oa_found"
        else:
            dest = out_dir / safe_name(doi)
            failures = []
            for route, url in candidates:
                nbytes, err = download_pdf(url, dest, ua)
                if nbytes:
                    row.update(outcome="downloaded", route=route, url=url,
                               file=str(dest), bytes=nbytes, error=None)
                    break
                failures.append(f"{route} {url} -> {err}")
            else:
                row["outcome"] = "oa_found_download_failed"
                row["error"] = " | ".join(failures)

        if not args.dry_run:  # a dry run reports; it leaves the ledger alone
            with ledger_path.open("a") as fh:
                fh.write(json.dumps(row) + "\n")
        summary.append((doi, row["outcome"], row.get("route") or "", row.get("file") or row.get("error") or ""))
        if i < len(dois) - 1:
            time.sleep(args.sleep)

    width = max(len(d) for d, *_ in summary)
    print(f"\n{'DOI'.ljust(width)}  OUTCOME                    ROUTE       DETAIL")
    for doi, outcome, route, detail in summary:
        print(f"{doi.ljust(width)}  {str(outcome).ljust(25)}  {route.ljust(10)}  {detail}")
    print("\nDry run: nothing downloaded, ledger unchanged." if args.dry_run else f"\nLedger: {ledger_path}")
    bad = [s for s in summary if s[1] not in ("downloaded", "already_downloaded", "oa_found_dry_run")]
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
