# Graph and Zotero recipes

`SKILL.md` is tool-agnostic. This file covers the tools teams use today. For PDF and figure tools, see the **figure-extraction** skill's `references/tools.md`.

## Roam

- **Conventions:** `get_graph_guidelines(graph)` returns the graph's node formats, candidate tags and relation names. Some Roam servers refuse other calls until it has been read once in the session. If the call errors on one connected Roam server, try another.
- **Existing evidence from this paper:**
  - `search` for the citekey and key terms
  - `get_backlinks` on the `@source` page
  - with the Discourse Graph MCP server, `search_nodes` (filter by node type without a regex if the regex filter errors)
- **Staging:** create the Source block, then its candidate children, with `create_block`. Upload each image with `file_upload` and embed the returned URL. Read the page back with `get_page` to confirm the nesting.
- **Linking a discourse node** needs doubled brackets around the typed title: `[[[[QUE]] - How do cells …?]]`. Copy titles exactly, including any double spaces.
- **Promotion** is the person's step. The Discourse Graph plugin turns a candidate into a node and carries the parent's `[[@citekey]]` with it.

## Obsidian vaults

- Read the vault's `CLAUDE.md` and any conventions or template notes before writing.
- A paper's candidates usually live on its source page (`@{citekey}.md`), nested under the question they speak to. Follow the vault's own layout.
- Images go in the vault's attachments folder and embed as `![[filename.png]]`.

**With the Discourse Graphs plugin** (observed with plugin version 1.9.0, December 2026):
- **Format it promotes from.** The source bullet is the parent of its candidates. Each statement carries the candidate tag and its own block anchor (`^e1`, `^e2`), and is short enough to be a node title. The title also becomes the file name, so keep it well under the 255-byte file-name limit.
- **What promotion does.** The person selects the statement and presses the plugin's node hotkey. The plugin writes a node file in its node folder with the node type in its frontmatter, a `**Source:**` link and a block embed of the candidate. Then it replaces the candidate's text with a link to the new node. The embed now points at that link, so the new page shows no quote, grounding, observable or caveat: those stay behind in the staging file. After a promotion, open the page. Filling it from the candidate's children is an edit to a node, so offer to do it, or do it when the person asks.
- **Titles drop a trailing parenthetical,** such as `(Fig. 1D)` or a statistics clause. Restore it in the page body.

## No graph tool connected

Write the blocks to a markdown file in the skill's candidate format (evidence-candidates step 4, or the template in claim-candidates section 2), with images beside it. Put the hand-off items (verdicts, unchecked items, pages staging would create) in a comment at the top of the file and in your reply. Say which conventions you assumed.

## Checking a quote against the PDF

A literal search fails on correct quotes. The PDF's text layer breaks lines, hyphenates words and flattens superscripts, and it interleaves figure legends and footers with the body text. The bundled script ignores all of that but still catches a changed word, number, sign or inequality:

```bash
python3 {this skill's folder}/scripts/check_quote.py paper.pdf "The quoted sentence (Fig. 2E)."
python3 {this skill's folder}/scripts/check_quote.py paper.pdf --file quotes.txt   # one quote per line
```

For each quote it prints the PDF page or pages, then one of three results:
- `verbatim` (exit 0)
- `verbatim if the skipped text is an interruption` (exit 2): look at the listed text. A legend, header or page break is fine, but words from the sentence are not.
- `NOT VERBATIM` (exit 1): it shows the words or signs that differ.

A quote that stops partway through a sentence still counts as verbatim, so make sure a cut doesn't drop a qualifier. The script needs PyMuPDF (`pip install pymupdf`). `tests/test_check_quote.py` at the repository root is its regression test.

## Zotero

- **Search every library.** `zotero_list_libraries`, then `zotero_switch_library` into each group, then `zotero_search_items("Author Year")`. Switch back afterwards.
- **Citekey:** read it with `zotero_get_item_metadata(item_key, format="markdown")`. Look for a `Citation Key:` line in Extra, or the BetterBibTeX or `citationKey` field.
  - Use the markdown format. `format="bibtex"` returns an empty string on group libraries.
  - `zotero_search_by_citation_key` returns false negatives, even for keys pinned in Extra. A miss there means nothing.
  - For a read-only lookup across every library, query `zotero.sqlite` directly. The query is in figure-extraction's `references/tools.md` and returns the `citationKey` alongside the attachment.
- **Item keys belong to one library.** Many papers sit in both a personal library and a group, and the personal copy often has an empty Extra. If an item seems to have no citekey, check which library you are in before deciding the key is unpinned. Never record an item key read from the wrong library.
- **Don't write to a shared group library** (adding papers, pinning keys or merging duplicates) without the person's go-ahead. It affects the whole team.
- **Writing:** `zotero_update_item(extra=…)` replaces the whole Extra field, and `tags=` replaces every tag. Read the current value first and append. If writes fail with "local-only mode", the Zotero MCP is configured without a Web API key, often by a project-level config that overrides the global one.
- **Pinning a citekey.** BetterBibTeX generates keys in each person's local database. Only a key pinned in Extra (`Citation Key: …`) is shared, so an unpinned key can differ between people, cause sync conflicts, and change when someone corrects the item's metadata, which breaks every link to it. To pin: if the graph already uses a key for this paper, pin that one even if it differs from what BetterBibTeX would generate; check no other item has the key; append the line to Extra; read the item back.
- **Attachments:** don't believe a tool's "PDF attached". Read the item's children back. To attach a file to an existing item, use the **paper-acquisition** skill's `scripts/zotero_attach.py`.
- **Duplicates:** if two items share a DOI, use the one whose key the graph already uses. If the graph uses neither, use the key without a disambiguation suffix. Mention the duplicate either way. Merging the items in Zotero can change the surviving key, so leave that to the person.
