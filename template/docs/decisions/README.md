# Recording decisions

This repository follows [Tabulex](https://github.com/juhyeonglee0409/Tabulex) version 1.5. The rules in force are in [CURRENT.md](CURRENT.md), and the state of the project and open work are in [STATUS.md](../STATUS.md). Read those two day to day. If `CURRENT.md` links to pages for other areas, read the ones your task touches. Open a decision only for its reason or to propose a change. Files in `inactive/` are proposals and old decisions. They have no force.

## Add a decision

1. Look for the topic in `CURRENT.md`. If it is there, change that decision as described below.
2. Create `docs/decisions/<ID>.md`. The ID is `DL_TOPIC_YYYYMMDD_NUMBER`: the day of the decision, and one more than the last number. A topic is one question, such as `ALBUM_SCHEDULE`. Only one decision per topic can be in force.
3. Use `accepted` if the owner has settled it, and copy the owner's words. Otherwise use `proposed`. A proposal has no force.
4. Run `python3 scripts/tabulex.py build`, then `check --base main`. `build` moves files in and out of `inactive/`.
5. Tell the owner about every rule the check lists as new, replaced or dropped. If you recorded no decision, say that too.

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

Never invent a quote or a reason. If a decision was settled earlier and you cannot find the owner's words, add `recorded` with today's date and write "No quote on record".

## Change a decision

Never rewrite an accepted decision. In one commit:

1. Write a new decision with the old ID under `supersedes`.
2. Set the old status to `superseded by <new ID>`.
3. If the old decision had more than one rule, add a `## <old ID> carry-over` table to the new one. Copy each old rule word for word and say what happened to it.
4. Search the guides for the topic and fix every related sentence, also those without an ID.
5. Run `build` and `check --base main`.

To drop a decision without a replacement, set its status to `deprecated` and add a section `## Why it was dropped` with the reason and who decided it.

If something that was dropped, rejected or replaced is wanted again, write a new decision. The old one keeps its status.

## Write down what was not used

Do this if something was tested and dropped, or the owner turned it down with a reason. Skip ideas that nobody tried.

- If something else was chosen, add a row to this table in that decision. You may add rows later, too.
- If nothing was chosen, write a decision with the status `rejected`. `rule` says what was proposed, and a section `## Why it was rejected` says why not and when that holds.

```markdown
## Ruled out

| What | Why not | When that holds |
| --- | --- | --- |
```

If the reason is a test result or a log, save the output as it came out in `docs/evidence/<ID>/` and name the path in the decision. Keep only what the decision rests on. If the file is already in the repository, give its path instead. Never change saved evidence; add a new file. Leave out anything with secrets, customer data or personal data.

## Find out why something was not used

1. Search the decisions, the evidence and the old logs: `git grep -in "word" -- docs`. Try other words for the same thing.
2. Search the commit messages: `git log -i --grep="word"`.
3. Quote what you find, name the file, and say whether its condition still holds.
4. If there is nothing, say that there is no record. Do not guess.

Do the first step also before you try a new approach.

## Optional fields

| Field | Use it when |
| --- | --- |
| `review-when` | the rule forbids or limits something |
| `enforced-by` | a script or test checks every rule in it. Give its path |
| `supersedes` | it replaces a decision |
| `depends-on` | it must be reviewed if another decision changes |
| `pending-updates` | another repository or document still has to be updated |
| `recorded` | it was settled before the day it is written down |
| `migrated-from` | it was moved from an old log |

Add `## Considered Options` and `## Consequences` for decisions that are hard to undo or involve cost, personal data or publishing.
