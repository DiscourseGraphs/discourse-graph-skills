---
name: claim-candidates
description: Use when staging Claim (CLM) candidates for a model specification in a discourse graph (Roam, Obsidian, or another tool). Triggers include "make / stage claim candidates", turning staged evidence into the claim layer of a model spec, drafting model parameters or structural assumptions as claims, or adding evidence-status chips. Also use when drafted claims read like paper findings or implementation decisions, or when follow-up experiments are proposed in prose and never reach anyone.
---

# Claim candidates

A claim candidate is **one settable model knob or one structural assumption about the biology**, in the present tense, staged so the team can consolidate it. Stage it; never formalize it yourself.

The test for every candidate: *could you set this value, or choose this structure, in the model's configuration?* A paper's finding is evidence, not a claim. An implementation decision is a question for the team, not a claim.

This skill is for the claim layer of a model specification, which is where it was built and tested. For claims that synthesize the literature without a model behind them, the knob test doesn't apply; follow the graph's own conventions.

## 1. Orient

- **Read the graph's conventions** before writing anything: the claim node format, the candidate tag (often `#clm-candidate`), the request node type and its candidate tag (some graphs use `REQ`, others `ISS`), and the relation names. In Roam they're in the graph guidelines. In an Obsidian vault they're in its `CLAUDE.md` or conventions notes. If the conventions leave something out, copy how existing staged candidates look. The **evidence-candidates** skill's `references/graphs-and-zotero.md` has recipes for Roam, Obsidian and running with no graph tool.
- **Know what the claims inform.** That is the question, or the model-spec node the graph uses (a module, a level of detail, an objective). Link it by its exact title. If none exists, say that staging would create it.
- **Know the evidence.** Claims rest on evidence nodes or staged evidence candidates. If a claim needs a finding that isn't staged yet, stage it with the **evidence-candidates** skill first, or mark the claim 🔴.
- **Check what already exists:** claims and candidates on the same knob. Don't restage one; note an overlap for the reviewer.
- **Where to stage:** wherever the person says. If they haven't said, propose a place and confirm it before writing.
- **If you can't check something here** (conventions, the target, existing nodes), use the format below and list each unchecked item in the hand-off.

## 2. The shape of one candidate

```
- {knob value or structural assumption, present tense, one per block} #clm-candidate
  - **Status:** {✅ literature-constrained | 🟡 analogue-only | 🔴 needs measuring}
  - **Supported by:**
    - {one evidence node or candidate per child: one child per future Supports edge}
  - **Data request:** {observable} · {system} · {suggested method} #req-candidate   ← REQUIRED when Status is 🟡 or 🔴
  - **Caveat:** {one limitation; optional, repeatable}
  - **Informs:** {the target node, by its exact title}
```

Follow the graph's label style (Roam graphs often write `Status::` as an attribute) and its tags, but keep every slot. When you can't read the conventions, the tags in the template are the default. Any claim may carry a Data request; 🟡 and 🔴 claims must.

A claim is promoted the same way as evidence, so the statement must survive becoming a node title: keep it short, and in Obsidian give it a block anchor. The **evidence-candidates** skill's `references/graphs-and-zotero.md` lists what promotion does in each tool.

**Pointing at evidence.** Each `Supported by` child names one piece of evidence:
- **Roam:** the `[[EVD]]` page, or an aliased block ref to a staged candidate, `[evd](((uid)))`. On team-facing pages a block ref is always aliased, never bare.
- **Obsidian:** a link to the evidence note, or a block link to a staged candidate, `[[page#^anchor]]`.
- A link to a staged candidate stops pointing at the evidence once that candidate is promoted. Swap it for a link to the new node then, and say so in the hand-off.
- **No graph access:** plain text, `Author Year — the observation in one line`, flagged in the hand-off to be swapped for a link.

**A worked pair:**
- **Knob claim:** `Collagen-IV inter-crosslink spacing is ≈ 125 nm`. Status ✅: two independent methods agree (rotary-shadowing EM, Timpl 1981; single-molecule AFM, Al-Shaer 2021). It is settable: it is the network's mesh-scale parameter.
- **Not a claim:** "Collagen IV network formation is a percolation transition controlled by crosslinker ratio." That is a finding dressed as a claim, and adopting percolation as the network-integrity *criterion* is a modeling choice. Route the finding to evidence and the choice to the discussion list.

## 3. Route every drafted statement into one of three bins

| The statement is… | It becomes | Required children |
|---|---|---|
| A biological parameter value or structural assumption (settable) | `#clm-candidate` | Status · Supported by · Data request (if 🟡/🔴) · Informs |
| A modeling or implementation decision: "can be modeled as…", adopting an engine, choosing a criterion or a representation, pinning a version | a bullet under **Modeling choices for team discussion**, untagged; the team decides | the options, one line each, and what would settle it |
| An outcome of our own simulation or validation runs | the graph's result candidate (e.g. `#res-candidate`), with its plot as a child; never a claim | the plot · the source run |

If the person asks for a modeling choice to be staged as a claim, it still goes on the discussion list. Tell them so in the hand-off, and why.

## 4. Status rules

- **✅ literature-constrained:** at least one solid piece of evidence from the target system. Two independent methods is the gold standard. They count as two only if they measure the same quantity; check the evidence names the same thing.
- **The target system** is whatever the knob describes. For a property of a molecule (a spacing, a stiffness, a rate constant), measurements on that molecule count, purified or not. For a property of cells or tissue (a pressure, a growth rate), only the model's own cell type or tissue counts.
- **🟡 analogue-only:** evidence exists, but from an analogue system (e.g. MDCK cysts when the model is of hiPSC lumenoids) or from an indirect readout. A prose caveat is not enough: the chip carries the state. Keep the caveat as well.
- **🔴 needs measuring:** no adequate measurement found.
- **🟡 or 🔴 requires a `Data request` child,** written as a request candidate: the observable, the system and a suggested method (e.g. laser ablation, AFM or cryo-ET *in our system*). An intention in prose ("candidate experiment: …", "propose a literature-mining pass") routes nowhere; the tagged request is what reaches the experimental team.

## 5. Sources

Name sources only by citekeys read from Zotero or found in the graph. When neither can be checked, write the source as plain text (`Timpl 1981`). A made-up `[[@placeholder]]` becomes an empty page and breaks the source attaching on promotion.

## 6. Hand off

Present the candidates grouped by model module: each claim's statement with its status chip, then the **Modeling choices for team discussion** list, then the Data requests listed again on their own so the meeting can see them together. Add what you couldn't check and the pages that staging would create.

Then stop. Formalizing and consolidating claims is the team's decision: don't create formal claim nodes, and don't settle the discussion list.

## Common mistakes

- "The basement membrane **can be modeled as** a thin spherical shell…" staged as a claim. It's the module's design decision: discussion list.
- "The in-house simulation reproduces Fig. 2 and **is validated as the engine**" staged as a claim. The reproduction is a result candidate; adopting the engine is a discussion point.
- Mechanism, value and provenance packed into one statement ("inflation **is driven by** ≈ 65 Pa **measured in MDCK**"). Split it: the knob claim `luminal pressure ≈ 65 Pa` with Status 🟡 analogue-only and a measure-it-in-our-system request, and the driving-mechanism hypothesis as its own candidate.
- A hedge written as a prose caveat with no chip. The chip is the machine-readable state; keep the caveat too.
- Follow-up experiments proposed in prose but not tagged as requests. Untagged, they never reach the people who would run them.
- Several evidence references in one `Supported by` child. Each child becomes one Supports edge.
