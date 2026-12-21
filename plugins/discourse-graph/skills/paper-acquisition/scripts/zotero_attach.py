#!/usr/bin/env python3
"""Attach local PDFs to EXISTING Zotero items through the Zotero Web API.

Part of the `paper-acquisition` skill. It exists because the Zotero MCP's
tools have done the wrong thing here: `zotero_add_from_file` creates a new
top-level item instead of attaching to the one you meant, and
`zotero_add_by_doi` has reported "PDF attached" for papers that had no
attachment at all. This script attaches to the item you name, then reads the
item's children back and reports only what it saw.

Usage:
  zotero_attach.py LIBRARY ITEMKEY=/path/to/paper.pdf[::Attachment title] ... [--dry-run]

  LIBRARY   groups/<id> for a group library, users/<id> for a personal one
  --dry-run check every file and item and say what would happen; write nothing

Example:
  zotero_attach.py groups/1234567 ABCD1234=pdfs/10.7554_eLife.49840.pdf --dry-run
  zotero_attach.py groups/1234567 "EFGH5678=pdfs/preprint.pdf::PREPRINT PDF: bioRxiv <DOI>, not the published version"

It refuses a file that isn't a PDF and a file whose name is already attached
to that item, and warns when the item already has another PDF. Label a
preprint copy on a published item in its title, as above.

The API key needs write access to the library. It is read from the
ZOTERO_API_KEY environment variable, then ~/.zotero_api_key, then the zotero
MCP server's env block in ~/.claude.json, and is never printed.

Exit status: 0 if every file was attached and verified (or would be, with
--dry-run), 1 otherwise. Stdlib only.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.zotero.org"


def get_api_key():
    key = os.environ.get("ZOTERO_API_KEY")
    if not key:
        p = pathlib.Path.home() / ".zotero_api_key"
        if p.exists():
            key = p.read_text().strip()
    if not key:
        p = pathlib.Path.home() / ".claude.json"
        try:
            cfg = json.loads(p.read_text())
            key = cfg.get("mcpServers", {}).get("zotero", {}).get("env", {}).get("ZOTERO_API_KEY")
        except (OSError, ValueError):
            key = None
    if not key:
        sys.exit("No Zotero API key: set ZOTERO_API_KEY or write it to ~/.zotero_api_key")
    return key


def call(url, key, method="GET", data=None, headers=None, timeout=180):
    h = {"Zotero-API-Key": key, "Zotero-API-Version": "3"}
    h.update(headers or {})
    r = urllib.request.Request(url, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def children(base, key, parent):
    st, body = call(f"{base}/items/{parent}/children", key)
    return (json.loads(body), None) if st == 200 else (None, f"children lookup HTTP {st}")


def attach(base, key, parent, path, title, dry_run):
    path = pathlib.Path(path)
    if not path.is_file():
        return False, f"no such file: {path}"
    raw = path.read_bytes()
    if not raw.startswith(b"%PDF"):
        return False, f"not a PDF (starts {raw[:8]!r})"
    fname = path.name
    md5 = hashlib.md5(raw).hexdigest()

    st, body = call(f"{base}/items/{parent}", key)
    if st != 200:
        return False, f"item {parent} not found in this library (HTTP {st})"
    if json.loads(body)["data"].get("itemType") == "attachment":
        return False, f"{parent} is itself an attachment; give the paper's item key"
    kids, err = children(base, key, parent)
    if err:
        return False, err
    pdfs = [c["data"] for c in kids if c["data"].get("contentType") == "application/pdf"]
    if any(c.get("filename") == fname for c in pdfs):
        return False, f"already attached (same filename {fname})"
    note = ""
    if pdfs:
        note = f"; note: item already has {len(pdfs)} PDF(s): " + ", ".join(
            repr(c.get("title", "")) for c in pdfs)
    if dry_run:
        return True, f"would attach {fname} ({len(raw):,} bytes) as {title!r}{note}"

    # 1. Create the attachment item under the parent.
    item = [{"itemType": "attachment", "parentItem": parent, "linkMode": "imported_file",
             "title": title, "contentType": "application/pdf", "filename": fname,
             "tags": [], "relations": {}}]
    st, body = call(f"{base}/items", key, "POST", json.dumps(item).encode(),
                    {"Content-Type": "application/json",
                     "Zotero-Write-Token": hashlib.md5(os.urandom(16)).hexdigest()})
    res = json.loads(body) if st == 200 else {}
    if "0" not in res.get("successful", {}):
        return False, f"create attachment HTTP {st}: {body[:200]!r}"
    akey = res["successful"]["0"]["key"]

    # 2. Ask for upload authorization, 3. upload, 4. register the upload.
    form = urllib.parse.urlencode({"md5": md5, "filename": fname, "filesize": len(raw),
                                   "mtime": int(path.stat().st_mtime * 1000)}).encode()
    form_hdr = {"Content-Type": "application/x-www-form-urlencoded", "If-None-Match": "*"}
    st, body = call(f"{base}/items/{akey}/file", key, "POST", form, form_hdr)
    if st != 200:
        return False, f"upload authorization HTTP {st}; attachment {akey} was created empty"
    auth = json.loads(body)
    if not auth.get("exists"):
        payload = auth["prefix"].encode() + raw + auth["suffix"].encode()
        up = urllib.request.Request(auth["url"], data=payload, method="POST",
                                    headers={"Content-Type": auth["contentType"]})
        try:
            urllib.request.urlopen(up, timeout=300).read()
        except urllib.error.HTTPError as e:
            return False, f"upload HTTP {e.code}; attachment {akey} was created empty"
        st, body = call(f"{base}/items/{akey}/file", key, "POST",
                        urllib.parse.urlencode({"upload": auth["uploadKey"]}).encode(), form_hdr)
        if st != 204:
            return False, f"register upload HTTP {st}; attachment {akey} may be empty"

    # 5. Read the children back: success means the server shows the file.
    kids, err = children(base, key, parent)
    if err:
        return False, f"attached as {akey}, but read-back failed: {err}"
    got = [c["data"] for c in kids if c["key"] == akey]
    if not got or got[0].get("md5") != md5:
        return False, f"attachment {akey} exists but its file is missing or differs on the server"
    return True, f"attached and verified as {akey}{note}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("library", help="groups/<id> or users/<id>")
    ap.add_argument("pairs", nargs="+", metavar="ITEMKEY=PATH[::TITLE]")
    ap.add_argument("--dry-run", action="store_true", help="check everything, write nothing")
    args = ap.parse_args()

    if not re.fullmatch(r"(groups|users)/\d+", args.library):
        ap.error("LIBRARY must look like groups/123456 or users/123456")
    base = f"{API}/{args.library}"
    key = get_api_key()

    ok_all = True
    for i, pair in enumerate(args.pairs):
        if "=" not in pair:
            ap.error(f"expected ITEMKEY=PATH, got {pair!r}")
        item_key, rest = pair.split("=", 1)
        path, _, title = rest.partition("::")
        ok, msg = attach(base, key, item_key.strip(), path, title or "Full Text PDF", args.dry_run)
        ok_all &= ok
        print(f"{item_key}  {pathlib.Path(path).name}  {'OK ' if ok else 'ERR'}  {msg}")
        if i < len(args.pairs) - 1:
            time.sleep(1)
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
