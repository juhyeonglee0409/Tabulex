# Recording decisions

This repository follows [Tabulex](https://github.com/juhyeonglee0409/Tabulex) version 1.7. This page says how to write, change and look up a decision. The [rules](https://github.com/juhyeonglee0409/Tabulex/blob/main/RULES.md) say the rest, such as what counts as a decision and who settles what.

Day to day, read [CURRENT.md](CURRENT.md) for the rules in force and [STATUS.md](../STATUS.md) for the state of the project and open work. If `CURRENT.md` links to pages for other areas, read the ones your task touches, and also those you are not sure about. Open a decision only for its reason or to propose a change. Only `accepted` decisions are in force. Files in `inactive/` are proposals and old decisions, and have no force.

## Add a decision

1. Look for the topic in `CURRENT.md` and the pages of the areas. If it is there, [change that decision](#change-a-decision) instead.
2. Create `docs/decisions/<ID>.md`. The ID is `DL_TOPIC_YYYYMMDD_NUMBER`: the day of the decision, and one more than the last number. A topic is one question, such as `ALBUM_SCHEDULE`, not a field such as `PUBLISHING`. Only one decision per topic can be in force. Always cite the full ID.
3. Use `accepted` if the owner has settled it, and copy the owner's words. Otherwise use `proposed`. A proposal has no force.
4. Search the guides for the topic and fix every related sentence, also those without an ID. Update `STATUS.md` if the decision finishes or opens something.
5. Run `python3 scripts/tabulex.py build`, then `check --base main`. `build` moves files in and out of `inactive/`.
6. Commit everything together. List what you cannot update yet, such as another repository, under `pending-updates`.
7. Tell the owner about every rule the check lists as new, replaced or dropped, and about conditions you added. If you recorded no decision, say that too.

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

- **`decision-makers` says who settled it,** by name, separated by commas. Use the agent's name if it decided within the scope it was given. Leave out `proposed-by` if the same person proposed it.
- **If it rests on another decision, name that one under `depends-on`.** Ask: if that one changed, would this one have to be reviewed? Name only the nearest one. The tool follows the links from there.
- **Never invent a quote or a reason.** If a decision was settled earlier and you cannot find the owner's words, add `recorded` with today's date and write "No quote on record".

### Write the rule

`CURRENT.md` shows `rule`, not the body. So a reader should be able to act on `rule` alone.

| Avoid | Write | Why |
| --- | --- | --- |
| Change the publishing time from 19:00 to 18:00 | Publish at 18:00 | Mentioning the old way draws an agent's attention to it |
| Do not commit videos | Store videos on the external drive | It says what to do next |
| Keep it short if possible | Use at most three sentences in the first paragraph | You can check it |
| A summary of a long policy | Read `docs/privacy.md` before committing | Summaries lose conditions |
| An exception only in the body | The exception as its own line in `rule` | The body is not read day to day |

- **If the prohibition is the rule, write it as one.** For example: "Never write keys or tokens in documents."
- **Keep rules together only if they would change together.** Otherwise split them into separate files.
- **Give every restriction a reason, its exceptions and a review condition.** If you don't know the reason, ask. Restrictions without a reason tend to grow stricter over time.
- **Mark conditions the agent added.** If `rule` contains something the owner did not say, note it in the body.
- **Do not describe a change of policy as fixing a mistake.** The old decision was valid at the time.

### Optional fields

| Field | Use it when |
| --- | --- |
| `review-when` | the rule forbids or limits something. A condition or a date |
| `enforced-by` | a script or test checks every rule in it. Give its path. The rules pages then show only the title |
| `supersedes` | it replaces a decision |
| `depends-on` | it rests on another decision and must be reviewed if that one changes |
| `pending-updates` | another repository or document still has to be updated |
| `recorded` | it was settled before the day it is written down. Give the day it is written down |
| `migrated-from` | it was moved from an old log. Give the old IDs |

Add `## Considered Options` and `## Consequences` for decisions that are hard to undo, affect another repository, or involve cost, personal data or publishing.

## Change a decision

Before you change a decision, or when the owner asks what a change would touch, run `python3 scripts/tabulex.py impact <ID>`. It lists the decisions that rest on it, the direct ones first and the rest under them. Read each one and tell the owner which would have to change too.

Never rewrite a settled decision or delete its file. In one commit:

1. Write a new decision on the same topic, with the old ID under `supersedes`. Take over what the old one says under `depends-on`, `review-when` and `pending-updates`, if it still applies.
2. Once the new one is accepted, set the old status to `superseded by <new ID>`.
3. If the old decision had more than one rule, add this table to the new one, so that no rule disappears unnoticed. Copy each old rule word for word.

   ```markdown
   ## <old ID> carry-over

   | Old rule | Result |
   | --- | --- |
   | The first rule, as it was written | Kept here |
   | The second rule, as it was written | Dropped, and why |
   ```

4. Go on from step 4 of [Add a decision](#add-a-decision).

| Situation | What to do |
| --- | --- |
| Only part of it changes | Replace the whole decision and restate the rules that stay. Otherwise decisions that are half in force pile up |
| Several decisions become one | List all old IDs under `supersedes` |
| One decision becomes several | List all new IDs in the old status, and put the full carry-over table in one of the new files |
| It is dropped without a replacement | Set `deprecated` and add `## Why it was dropped` with the reason and who decided it |
| Something dropped, rejected or replaced is wanted again | Write a new decision. The old one keeps its status |
| A decision it depends on changes | Check whether this one still holds. If it does, name the new decision under `depends-on`. If not, change this one too |
| The owner is not ready to decide | Leave the new one `proposed` with `review-when`. The old decision stays in force |

You may still update the status, `area`, `review-when`, `enforced-by`, `depends-on`, `pending-updates` and typos in the body, add the reason when you drop a decision, and add rows under `## Ruled out`. Leave `rule`, `scope`, the dates, the decision-makers and the `supersedes` links as they were.

## Write down what was not used

Do this if something was tested and dropped, or the owner turned it down with a reason. Skip ideas that nobody tried.

- If something else was chosen, add a row to this table in that decision. You may add rows later, too.
- If nothing was chosen, write a decision with the status `rejected`. `rule` says what was proposed, and a section `## Why it was rejected` says why not and when that holds.

```markdown
## Ruled out

| What | Why not | When that holds |
| --- | --- | --- |
| Compress videos until GitHub accepts them | The trip video was still 214 MB | For full-length videos. A one-minute clip was small enough |
```

"When that holds" keeps one failed test from turning into a ban. If the situation is different now, the option is open again.

If the reason is a test result or a log, keep the output itself. A summary can be wrong, and nobody can check it later.

- Save it as it came out in `docs/evidence/<ID>/`, and name the path in the decision. Do not shorten or tidy it. If a log is far too long, keep the part you rely on and say in the decision what you left out.
- Keep only what the decision rests on or what is hard to produce again. If the file is already in the repository, give its path instead.
- Never change saved evidence. Add a new result as a new file.
- Read it before you save it. If it contains a secret, customer data or someone's personal data, leave it out and say where the original is. If one got in anyway, remove it, tell the owner and replace the key, because Git history still holds it. The check blocks the removal until it is on your main branch.

## Find out why something was not used

1. Search the decisions, the evidence and the old logs: `git grep -in "word" -- docs`. Try other words for the same thing, and the other language if the project uses two.
2. Search the commit messages: `git log -i --grep="word"`. Some commits link to the conversation they came from.
3. Quote what you find, name the file, and say whether its condition still holds.
4. If there is nothing, say that there is no record. Do not guess a reason.

Do the first step also before you try a new approach.
