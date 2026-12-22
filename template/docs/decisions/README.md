# Recording decisions

This repository follows [Tabulex](https://github.com/juhyeonglee0409/Tabulex) version 1.2. The rules in force are in [CURRENT.md](CURRENT.md), and open work is in [STATUS.md](../STATUS.md). Read those two day to day. If `CURRENT.md` links to pages for other areas, read the ones your task touches. Open a decision only for its reason or to propose a change.

## Add a decision

1. Look for the topic in `CURRENT.md`. If it is there, change that decision as described below.
2. Create `docs/decisions/<ID>.md`. The ID is `DL_TOPIC_YYYYMMDD_NUMBER`: the day of the decision, and one more than the last number.
3. Use `accepted` if the owner has settled it, otherwise `proposed`. A proposal has no force.
4. Run `python3 scripts/tabulex.py build`, then `check --base main`.
5. Tell the owner about every rule the check lists as new, replaced or dropped.

```markdown
---
id: DL_EXAMPLE_TOPIC_20260101_001
status: proposed
date: 2026-01-01
decision-makers: Owner
proposed-by: Claude
area: Workflow
scope: "What this applies to"
rule:
  - "What to do now. Exceptions go here too."
---

# Title

## Context and Problem Statement

The reason, in one to three sentences.

Owner's words: "..."
```

If you cannot find the owner's words, write "No quote on record". Never invent a quote or a reason.

## Change a decision

Never rewrite an accepted decision. In one commit:

1. Write a new decision with the old ID under `supersedes`.
2. Set the old status to `superseded by <new ID>`.
3. If the old decision had more than one rule, add a `## <old ID> carry-over` table to the new one that says what happened to each rule.
4. Search the guides for the topic and fix every related sentence, also those without an ID.
5. Run `build` and `check --base main`.

To drop a decision without a replacement, set its status to `deprecated` and add a section `## Why it was dropped` with the reason and who decided it.

## Optional fields

| Field | Use it when |
| --- | --- |
| `review-when` | the rule forbids or limits something |
| `enforced-by` | a script or test checks every rule in it. Give its path |
| `supersedes` | it replaces a decision |
| `depends-on` | it must be reviewed if another decision changes |
| `pending-updates` | another repository or document still has to be updated |
| `recorded`, `migrated-from` | it was moved from an old log |

Add `## Considered Options` and `## Consequences` for decisions that are hard to undo or involve cost, personal data or publishing.
