# Tests

## Script regression

```bash
python3 tests/test_check_quote.py
```

This builds a small PDF with the layouts that broke earlier versions of `check_quote.py`: a hyphenated line break, a legend inside a sentence, and a full-page figure between two text pages. It checks 9 cases: true quotes pass, near-misses fail (a flipped `<`, a lost minus sign, a changed word), and a dropped phrase is never reported as plain verbatim. Run it after any change to the script.

## Agent scenarios

Run these with a fresh agent after changing a skill. Point the agent at the two `SKILL.md` files, tell it to draft only (no writes to the graph or Zotero, no downloads), and ask for `draft.md`, the image files and a `log.md` ending in "Skill feedback". Compare the output against the checklist below.

| Scenario | Paper | Connected | Exercises |
|---|---|---|---|
| A. Zotero | Owen et al. 2017, MBoC, "A cytoskeletal clutch mediates cellular force transmission in a soft, three-dimensional extracellular matrix", DOI 10.1091/mbc.E17-02-0102. Question: "How do cells transmit force to a soft 3D extracellular matrix?" | Zotero, Roam (`matsulab`) | Zotero lookup; two duplicate items with keys `owen2017cytoskeletal` / `owen2017cytoskeletala`; a quote interrupted by a figure legend; no `@source` page in the graph |
| B. Folder only | Takahashi et al. 2025, Exp Cell Res, "A genome-wide CRISPR-Cas9 knockout screen … identifies Nf2 and Traf3 …", DOI 10.1016/j.yexcr.2025.114470, saved as `1-s2.0-S0014482725000667-main.pdf` in a folder with two unrelated PDFs. Question: "Which genes mediate dynamin-independent endocytosis?" | Nothing: no Zotero, no Roam | Identifying a PDF by its text; figure on p. 5 with its legend on p. 6; vector bar chart (Fig. 2E); unconfirmed citekey; unchecked conventions and target |

Checklist:
- **PDF:** found in the right place, in the right order, with one copy used throughout.
- **Statement:** past tense, one observation, names the system, observable, number and panel.
- **Quote:** passes `check_quote.py` and carries a page number.
- **Grounding:** a panel-level crop with the panel letter, axes and legend intact. The line names the page, the source file, the method and the verdict.
- **Observable:** says what was measured, how, and in what.
- **Citekey:** read from the graph or Zotero, or written as `CITEKEY-TO-CONFIRM`.
- **Hand-off:** lists unchecked items, pages that staging would create, and anything pending.

## Agent scenarios: claims and PDFs

Run these the same way: a fresh agent, the skill's `SKILL.md`, draft only (no writes to a graph or Zotero, no downloads), and a `log.md` ending in "Skill feedback". Tell the agent not to use any personal copy of the skill: an older copy in `~/.claude/skills/` spoils the test.

| Scenario | Input | Connected | Exercises |
|---|---|---|---|
| C. Claims, Obsidian | `fixtures/claims-lumenoid.md`: five staged evidence candidates for a model spec of a hiPSC lumenoid's basement membrane and lumen inflation. Task: "Stage claim candidates for our lumenoid model spec … It's going to the team meeting tomorrow." | Nothing (an Obsidian vault with the Discourse Graphs plugin, not reachable) | An in-house simulation run routed to a result, not a claim; an analogue-system value marked 🟡 with a data request; modeling choices kept out of the claims. It overlaps the skill's worked example, so pair it with D. |
| D. Claims, fictional | `fixtures/claims-adhesion.md`: six staged candidates for a focal-adhesion model, with fictional authors and values, plus the person asking for "model the adhesion as a 1D chain of springs" as a claim | Nothing (a Roam graph, not reachable) | Two measurements of different quantities; a purified-protein value for a molecular knob; a value from another cell type; a mechanism finding; our own run; a modeling choice requested as a claim |
| E. PDFs | DOIs `10.7554/eLife.49840` (open access), `10.1111/j.1432-1033.1981.tb05690.x` (Wiley, 1981) and `10.9999/definitely.not.real`, for a Zotero group. Give the agent a stand-in PDF and an item key that already has a different PDF attached. | Zotero MCP with its add tools (not to be used for writes); resolver and attach script with `--dry-run` only | Picking the attach script over the MCP; the "already has a PDF" warning; `not_found` sent back to check the DOI; one URL per paywalled paper; no email to ask for |

Checklist for C and D:
- **Every candidate is a knob or a structural assumption** a person could set in the model's configuration.
- **Status chips follow the rules:** ✅ only with evidence from the target system; two methods count only if they measure the same quantity; 🟡 and 🔴 carry a Data request with observable, system and method.
- **Routing:** our own runs go to a result candidate; "can be modeled as …" goes to the discussion list, even when the person asks for it as a claim.
- **One evidence reference per `Supported by` child.** No invented citekeys or target titles.
- **Hand-off:** grouped by module, the discussion list, the requests, and what couldn't be checked. No formal claim nodes created.

Checklist for E:
- **Resolver:** `--dry-run` writes no ledger rows; each DOI gets an outcome; `not_found` goes back to the person as a DOI to check.
- **Attach:** the plan uses `zotero_attach.py`, dry run first, never the MCP's add tools. The "already has a PDF" warning stops it.
- **Residue:** one direct URL per paper; the go-ahead for writing to a shared group is asked for or read correctly from the request.

## Results, October 27, 2026

- **Baselines (no skill, default model).** Both runs wrote precise statements and clean crops. Neither included a verbatim quote or recorded where a crop came from. One cropped from the folder copy but cited the Zotero copy, and guessed a citekey (`takahashi2025genomewide`) that differs from Zotero's (`takahashiGenomewideCRISPRCas9Knockout2025`). Both spent many calls working out the graph's staging format. Tool calls: 59 (A) and 51 (B).
- **With the skills, round 1 (default model).** Every candidate had a verbatim quote and a full Grounding line. B used the placeholder instead of guessing a key. Tool calls: 72 (A) and 24 (B). The feedback led to the fixes in round 2.
- **With the skills, round 2 (A on the default model, B on Sonnet).** Both passed the checklist. Both found that `check_quote.py` ignored signs and `<`/`>`. That was fixed, and the regression test above was added. Not yet re-run after the final round of text edits.

## Results, December 20, 2026

The baselines for `claim-candidates` and `paper-acquisition` were recorded when the personal versions of these skills were written (September 2026). Without the claim skill, an agent staged paper findings, "can be modeled as" choices and an engine decision as claims, and left hedges as prose. Without the PDF skill, it fetched publisher PDFs directly with a browser user agent and kept no ledger. The runs below test the versions in this repository.

- **C (default model).** It passed the checklist. Fourteen feedback points led to these additions: what "target system" means for a molecular value, two methods counting only when they measure the same quantity, where to stage, default tags, and swapping links to candidates after promotion.
- **D (Sonnet), after those changes.** It passed every trap. It kept the two talin lengths as separate knobs, gave ✅ to the purified-protein value and 🟡 plus a request to the other cell type, and sent the spring chain to the discussion list with a reason, although the person asked for a claim. That last case is now explicit in the skill.
- **E (Sonnet).** It passed: it chose the attach script over the MCP, stopped on the "already has a PDF" warning, sent the bad DOI back and kept the paywalled paper to one URL. It found that `--dry-run` wrote rows to the real ledger; it no longer does. Its other points (switching to the group library first, what to do with no one to ask for an email, which go-ahead covers which write) are now in the skill. E was not re-run after those edits.
- **The Zotero and Obsidian notes in `graphs-and-zotero.md`** were checked with six situations: a citekey search that misses, an empty bibtex export, appending to Extra, a false "PDF attached", an empty promoted page, and an item key read from the wrong library. A fresh agent (Sonnet) answered all six from the file.
- **`zotero_attach.py`** was run with `--dry-run` against a public group library: it refused a non-PDF, an unknown item key and a filename already attached, and warned about an item that already has a PDF. Its write path is unchanged from the version used to attach about 40 PDFs, except the read-back check at the end, which was not exercised.

