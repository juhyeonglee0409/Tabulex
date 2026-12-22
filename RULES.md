# Tabulex rules, version 1

[한국어](RULES.ko.md)

These rules say how to record a decision, change it, and pass it on to the next AI agent. The goal: an agent that has never seen the project reads one file and knows which rules are in force now.

The **owner** is the person who has the final say on the project.

## The short version

1. **One decision, one file.** Files live in `docs/decisions/`.
2. **Day to day, read only `CURRENT.md`.** It is generated and holds only the rules in force. Never edit it by hand.
3. **`rule` says only what to do now.** Exceptions and prohibitions go there too. The old way and the reasons go in the body.
4. **The owner settles policy.** An agent's idea is `proposed` and has no force until it is accepted.
5. **Never rewrite an accepted decision.** If the content changes, replace the whole decision with a new one.
6. **Change everything at once.** The new decision, the old decision's status, the guides and `CURRENT.md` go in one commit.
7. **If you don't know, say so.** Write "not recorded" or "no quote on record" instead of guessing.
8. **Passing the checker is not enough.** It checks form and links. Someone still has to read whether the meaning is right.

## What counts as a decision

Record something as a decision only if it keeps applying and the next agent would act differently without knowing it.

| Kind | Examples | Where it goes |
| --- | --- | --- |
| Decision | Standing rules, a choice between options, permissions and approvals | `docs/decisions/` |
| Guide | Steps, commands, folder descriptions | Your existing docs |
| Work record | Files changed, tasks finished, a choice that applied once | Commit message |
| Current state | Work in progress, blockers, next steps | Your status document |
| Evidence | Measurements, research | An analysis document that the decision points to |

- Keep a rejected proposal as `rejected` only if it is likely to come up again.
- Do not record guesses or undecided ideas as decisions.
- Leave out secrets, customer data and other people's personal data, also when you quote the owner.

## Files and reading order

```text
AGENTS.md or CLAUDE.md       signpost: says to read CURRENT.md first
docs/decisions/
  CURRENT.md                 rules in force, generated
  README.md                  how to record a decision here
  config.yml                 areas, guides, archived log
  DL_TOPIC_YYYYMMDD_001.md   one decision
docs/archive/                old logs that no longer have force
```

1. Read the signpost.
2. Read `CURRENT.md`, and any document its rules point to.
3. Open a decision file to see the reason or to propose a change.
4. Open `docs/archive/` only to find out why something was done in the past.

### When things disagree

| Situation | What to do |
| --- | --- |
| A guide and `CURRENT.md` differ | Follow `CURRENT.md` and fix the guide |
| The owner's new instruction and `CURRENT.md` differ | Follow the instruction. Ask if it is unclear whether it applies once or changes the rule |
| Two decisions in force contradict each other | Do not pick one. Ask the owner |
| A rule and the actual files or behaviour differ | Report what you found. Do not quietly change the rule to match |

## Decision file format

The base is the minimal [MADR](https://adr.github.io/madr/) template with a few extra fields.

```markdown
---
id: DL_ORIGINALS_20260302_001
status: accepted
date: 2026-03-02
decision-makers: Owner
proposed-by: Claude
area: Storage
scope: "Original photos and videos"
rule:
  - "Store videos and files over 50 MB on the external drive."
  - "Remove location data from photos before committing them."
review-when: "Another way to store large files becomes available"
---

# Where originals are stored

## Context and Problem Statement

GitHub rejects files over 100 MB.

Owner's words: "Keep the videos on the drive, just commit the photos."

## Decision Outcome

Claude suggested the 50 MB limit and the owner confirmed it.
```

The ID is `DL_TOPIC_DATE_NUMBER`, where the date is the day of the decision and the number is one more than the last one used. The file name is the same. Always cite the full ID.

### Fields

| Field | When | Content |
| --- | --- | --- |
| `id`, `status`, `date` | Always | `date` is the day of the decision |
| `decision-makers` | Always | Who settled it. The agent's name if it decided within the scope it was given |
| `area`, `scope` | Always | Topic area, and what the rule applies to |
| `rule` | Always | What to do now, including exceptions. Several lines are fine |
| Reason, in the body | Always | One to three sentences |
| The owner's words, in the body | When the owner settled it | A quote, or "no quote on record" |
| `proposed-by` | When someone else settled it | Who proposed it |
| `review-when` | When the rule forbids or limits something | A condition or a date |
| `supersedes` | When it replaces a decision | IDs of the old decisions |
| `depends-on` | When it must be reviewed if another decision changes | IDs of those decisions |
| `pending-updates` | When something could not be updated yet | Other repositories or documents |
| `recorded`, `migrated-from` | When it was moved from an old log | The day it was written here, and the old IDs |
| `Considered Options`, `Consequences` sections | For major decisions | As in MADR |

A decision is major if it is hard to undo, affects another repository, or involves cost, personal data or publishing.

### Status

| Status | Meaning | In force |
| --- | --- | --- |
| `proposed` | Suggested, waiting for the owner | No |
| `accepted` | Settled | Yes |
| `rejected` | Turned down | No |
| `deprecated` | Dropped without a replacement. Say why in the body | No |
| `superseded by <new ID>` | Replaced | No |

## Writing a rule

A reader should be able to act on `rule` alone. `CURRENT.md` shows `rule`, not the body.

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
- **Mark conditions the agent added.** If `rule` contains something the owner did not say, note it in the body and tell the owner.
- **Do not describe a change of policy as fixing a mistake.** The old decision was valid at the time.

## Adding and changing decisions

1. Look for the topic in `CURRENT.md`. If a decision exists, you are changing it, not adding one.
2. Write the new file. Use `accepted` if the owner has already settled it, otherwise `proposed`.
3. For a change, list the old ID under `supersedes`. Once the new decision is accepted, set the old status to `superseded by <new ID>`.
4. Search the guides for the topic and fix every related sentence, including those that cite no ID.
5. Run `build`, then `check`.
6. Commit everything together. List what you cannot update yet, such as another repository, under `pending-updates`.

| Situation | What to do |
| --- | --- |
| Everything changes | Supersede the decision |
| Part of it changes | Supersede the whole decision and restate the rules that stay |
| Several decisions become one | List all old IDs under `supersedes` |
| One decision becomes several | List all new IDs in the old status |
| It is dropped without a replacement | Set `deprecated` and give the reason |
| A decision it depends on changes | Check whether this one still holds |
| The owner is not ready to decide | Leave it `proposed` with `review-when`. The old decision stays in force |

### Carry-over table

When you replace a decision that had more than one rule, add this table to the new decision so that no rule disappears unnoticed. If you split a decision, put the full table in one of the new files.

```markdown
## <old ID> carry-over

| Old rule | Result |
| --- | --- |
| First rule | Kept here |
| Second rule | Dropped, because ... |
```

### What you may still edit

You may update the status, `review-when`, `depends-on`, `pending-updates` and typos in the body. Leave `rule`, `scope`, the dates, the decision-makers and the `supersedes` links as they were. Never delete a decision file.

## Checks

The tool blocks only problems that have one right answer.

| The tool blocks | The tool warns about | A reader must check |
| --- | --- | --- |
| Missing fields or reason | A dependency that is no longer in force | Old rules left in a guide without an ID |
| Unknown or reused IDs, missing files | A review date that has come | Decisions in force that contradict each other |
| Guides that cite a short ID or a decision not in force | Updates still pending | Readings that became stricter than the original |
| A proposal that replaces an accepted decision | Changes to the body of a settled decision | Whether a moved decision still means the same |
| One-sided or circular links | Documents that cite decisions but are not listed as guides | Whether each restriction has a reason and exceptions |
| A missing or short carry-over table | | |
| Settled decisions rewritten or deleted | | |
| `CURRENT.md` out of date | | |

- Run the checker before you commit, and again in CI. Make it a separate job so that other failing tests cannot hide it.
- Read the related sentences whenever a decision changes. Compare all guides with `CURRENT.md` when the owner asks.
- Add a new check only for a problem that has really happened.

## Who does what

| Task | Who |
| --- | --- |
| Settle, drop, tighten or loosen a policy | The owner |
| Choose how to implement work within a given scope | The agent doing the work, named under `decision-makers` |
| Write the decision, update the guides, run the checker | The agent doing the work |
| Independent review | Another agent, when the owner asks |

- Approval of a task is not approval of a policy. "Go ahead" approves that task.
- When the owner changes a rule in conversation, record it as part of the same work.
- Tell the owner briefly about new rules, conditions the agent added, and questions that need an answer.

## Moving from an old log

Archive the old log and carry over only what is still in force. Work on a separate branch, one repository at a time.

1. Read every old entry. If an entry holds several decisions, treat each one separately.
2. Mark each as moved, replaced, finished, guide or left out, and keep that list in the archive.
3. Move the decisions still in force into new files. Keep the content, the decision date and the old ID.
4. If you are not sure something is still in force, move it unchanged and put the open question in `review-when`.
5. Compare each new rule with the original text. The tool cannot find a changed meaning.
6. Read all guides and fix what differs from the new decisions.
7. Move the old log to `docs/archive/`, and write "No longer in force" at the top. Leave the rest as it was.
8. Ask the owner to check only `CURRENT.md`, the unclear items, and items that looked valid but were left out.

## Changing these rules

Record the change as a decision, raise the version, and note the version in each repository that uses a copy. A copy can wait until the next time you work in that repository.

## How this differs from standard ADRs

| Addition | Problem it addresses |
| --- | --- |
| `rule` and a generated `CURRENT.md` | Old and current decisions get mixed up |
| Who proposed, who settled, and the owner's words | An agent's suggestion turns into the owner's decision |
| Reason, exceptions and review condition for restrictions | A restriction grows stricter once its reason is forgotten |
| Replacing whole decisions, with a carry-over table | Decisions that are half in force pile up |
| Checking citations in guides | A decision changes but a guide keeps the old rule |

## Limits

- The tool does not understand sentences. An old rule without an ID, or a rule moved with a different meaning, has to be found by reading.
- That mentioning the old way pulls an agent towards it comes from the authors' experience and other developers' reports, not from a study.
- Version 1 has been tried on one real project. It has not been reviewed independently or used for a long time.

## Sources

- [Michael Nygard, Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): short records, old decisions kept
- [MADR](https://adr.github.io/madr/): template and statuses
- [Evolu, Architecture decision records for coding agents](https://www.evolu.dev/blog/architecture-decision-records-for-coding-agents): agents picking the same number, proposals kept apart from approvals
- [OpenAI, Harness engineering](https://openai.com/index/harness-engineering/): short guides and regular clean-up
