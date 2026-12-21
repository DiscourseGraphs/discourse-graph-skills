---
name: paper-acquisition
description: Use when papers' PDFs need to be on disk or attached in Zotero, such as bulk-fetching full texts for quote checks or figure grounding, "get / download the PDFs", filling missing attachments after DOI imports, or finding open-access copies. Also use when paywalled papers need a browser or a person, when Zotero says a PDF is attached but none is, or when a fetch effort needs an audit trail of what was tried, what failed and what's left.
---

# Paper acquisition

Getting PDFs is what slows a literature pipeline down. One download is easy. Things go wrong at scale and in the bookkeeping: blind retries, effort spent paper by paper, duplicates after bulk imports, attachments that were reported but never made, and paywalled papers reported as prose instead of a list someone can act on.

Core principle: **resolve through legitimate open-access routes first, record every attempt in a ledger, and hand the person only what's left.**

## Workflow

1. **Inventory the targets** from a DOI list or a Zotero collection. Switch to the right Zotero library first: many Zotero tools default to the personal library, where a group's items don't exist. Find each paper's item key by searching its DOI or title, and check what is already attached by reading the item's children. Never re-fetch what is attached. A paper with no item yet has to be imported first, which is a write to the library. To find a paper's PDF wherever it already is, use the **figure-extraction** skill, step 1.
2. **Run the resolver** (Python standard library only):
   ```
   python3 {this skill's folder}/scripts/resolve_oa.py DOI [DOI ...] --out pdfs --ledger acquisitions-ledger.jsonl
   ```
   It tries Unpaywall, then publisher links from Crossref, then OpenAlex, Europe PMC and bioRxiv. It keeps a download only if the file starts with `%PDF`. Re-runs skip what the ledger already has (`--force` retries); `--file dois.txt` reads one DOI per line. `--dry-run` lists the candidate URLs without downloading or touching the ledger; a URL found there can still refuse the download. Unpaywall needs a contact email in `UNPAYWALL_EMAIL`: ask the person once and don't guess one. If there is no one to ask, run without it; the other routes still run. Each download's path is in its ledger row's `file` field.
3. **Attach to Zotero with the bundled script, not the Zotero MCP:**
   ```
   python3 {this skill's folder}/scripts/zotero_attach.py groups/{id} ITEMKEY={file from the ledger} --dry-run
   python3 {this skill's folder}/scripts/zotero_attach.py groups/{id} ITEMKEY={file from the ledger}
   ```
   The MCP's `zotero_add_from_file` makes a new top-level item instead of attaching to the existing one, and `zotero_add_by_doi` has reported "PDF attached" when nothing was attached. The script attaches to the item you name, refuses non-PDFs and a filename already attached, and reports success only after reading the item's children back from the server. If the dry run warns that the item already has a PDF, stop: either the paper is already attached, or the item key is wrong. Use `users/{id}` for a personal library. In a shared group library, get the person's go-ahead before writing; a request to put these PDFs in the group is that go-ahead for attaching them, but not for importing new items. When the file is a preprint and the item is the published paper, say so in the title: `ITEMKEY=file.pdf::PREPRINT PDF: bioRxiv {DOI}, not the published version`.
4. **Handle the residue.** The ledger's outcome says what to do with each paper:
   - `no_oa_found` (usually paywalled): offer the **browser lane**. The person's own browser, signed in to their institution, can fetch it with their approval for each site. Download, then attach as in step 3. If the person declines or the site blocks it, give them a list with **one direct URL per paper**, one line each, not a paragraph about why it couldn't be fetched.
   - `oa_found_download_failed`: an open copy is indexed but scripts are refused (the `error` field lists each URL). Treat it like `no_oa_found`.
   - `not_found` (both Crossref and OpenAlex return 404): the DOI itself is suspect. Check it before trying anything else.
5. **Clean up after a bulk import.** Look for duplicates by fuzzy title and DOI match; don't rely on `zotero_find_duplicates` alone (it found 1 of 8 real pairs in one library). Then check every new item has a pinned citekey and none carries a disambiguation suffix. The **evidence-candidates** skill's `references/graphs-and-zotero.md` covers citekeys and duplicates.

## Ledger outcomes

| outcome | meaning | next action |
|---|---|---|
| `downloaded` / `already_downloaded` | PDF on disk, starts with `%PDF` | attach (step 3) |
| `oa_found_download_failed` | open copy indexed, every fetch refused | browser lane or URL list |
| `no_oa_found` | indexed, no open copy | browser lane or URL list |
| `not_found` | Crossref and OpenAlex both 404 | check the DOI |

## Rules of the road

- **Legitimate routes only:** open-access indexes, publisher APIs, and the person's own access through their real browser. Never bypass access controls. Never make a script pretend to be a browser: the resolver sends an honest user agent, and interactive fetching belongs in the actual browser.
- Keep the resolver's pause between requests. Retry through the ledger, not in a loop.
- Files land in the project (`./pdfs` and `./acquisitions-ledger.jsonl` by default); Zotero is where they belong. Don't commit paywalled PDFs to a shared repository.

## Common mistakes

- Re-fetching a whole list because one paper failed. The ledger already skips the successes.
- Attaching with the Zotero MCP. You get a duplicate item, or a "PDF attached" message with nothing attached.
- Believing an attachment without reading the item's children back.
- Reporting paywalled papers as prose. Give one URL per paper instead.
- Treating a landing page, or PubMed Central's `pdf/` interstitial page, as a PDF. Trust the `%PDF` check.
- A bulk import with no duplicate check afterwards.
