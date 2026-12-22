# Tabulex rules, version 1.3

[한국어](RULES.ko.md)

These rules say how to record a decision, change it, and pass it on to the next AI agent. The goal: an agent that has never seen the project reads two short pages and knows which rules are in force and what is going on.

The **owner** is the person who has the final say on the project.

## The short version

1. **One decision, one file.** Files live in `docs/decisions/`.
2. **Day to day, read two pages.** `CURRENT.md` holds the rules in force. It is generated, so never edit it by hand. `STATUS.md` holds the work that is still open.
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
| Current state | Work in progress, blockers, next steps | `docs/STATUS.md` |
| Evidence | Measurements, research | An analysis document that the decision points to |

- Keep a rejected proposal as `rejected` only if it is likely to come up again.
- Do not record guesses or undecided ideas as decisions.
- Leave out secrets, customer data and other people's personal data, also when you quote the owner.

## Files and reading order

```text
AGENTS.md                    signpost: says to read STATUS.md and CURRENT.md first
CLAUDE.md                    loads the signpost and those two pages in Claude Code
docs/STATUS.md               open work, written by hand
docs/decisions/
  CURRENT.md                 rules in force, generated
  areas/                     rules by area, generated once CURRENT.md is split
  inactive/                  decisions that are not in force, moved here by build
  README.md                  how to record a decision here
  config.yml                 areas, guides, status page, archived log
  DL_TOPIC_YYYYMMDD_001.md   one decision in force
docs/archive/                old logs that no longer have force
```

1. Read the signpost.
2. Read `STATUS.md` and `CURRENT.md`, and any document the rules point to.
3. Open a decision file to see the reason or to propose a change.
4. Open `docs/archive/` only to find out why something was done in the past.

### Make sure the pages are read

A sentence that says "read this first" can be skipped. Where the agent can load files by itself at the start, let it. In Claude Code, put these lines in `CLAUDE.md`:

```text
@AGENTS.md
@docs/STATUS.md
@docs/decisions/CURRENT.md
```

Other agents follow the sentence in `AGENTS.md`. The pages of other areas are not loaded this way, so that an agent reads only those its task touches.

### Decisions that are not in force

A search across the repository finds old rules and proposals next to current ones, and the line it shows does not say which is which. That is why everything that is not `accepted` is kept in `docs/decisions/inactive/`. The path tells them apart: a rule found there has no force. `build` moves the files when a status changes.

### When things disagree

| Situation | What to do |
| --- | --- |
| A guide and `CURRENT.md` differ | Follow `CURRENT.md` and fix the guide |
| `STATUS.md` and the actual files or commits differ | Go by what is there and fix `STATUS.md` |
| The owner's new instruction and `CURRENT.md` differ | Follow the instruction. Ask if it is unclear whether it applies once or changes the rule |
| Two decisions in force contradict each other | Do not pick one. Ask the owner |
| A rule and the actual files or behaviour differ | Report what you found. Do not quietly change the rule to match |

### When `CURRENT.md` gets long

A long page of rules scatters attention, and rules do not finish by themselves the way work does. Someone has to take them out. The tool warns when a rules page passes 4,000 characters. Then do this, in order:

1. **Split by area.** List the areas under `always-read` in `config.yml` that every task needs, whatever it is. `CURRENT.md` keeps those in full and links to one page for each other area, with the titles of its decisions.
2. **Move rules to where they are needed.** A rule that matters only for one kind of work belongs in the area of that work, not in `CURRENT.md`. Keep approvals, privacy and safety in an area that is always read.
3. **Leave to a tool what a tool can check.** If a script or test catches every breach of a decision, name that file under `enforced-by`. The pages then show only its title. If the check covers only some of its rules, split the decision first.
4. **Merge or drop.** The agent lists candidates, such as rules that overlap or whose `review-when` has come, and the owner decides.

Never shorten a rule by leaving out a condition just to get under the limit.

To work, read `CURRENT.md` and the page of every area your task touches. If you are not sure whether an area matters, read its page.

## The status page

`CURRENT.md` says what to follow. `docs/STATUS.md` says what is going on. You can use another file, such as an existing `MASTER_CONTEXT.md`: set its path under `status` in `config.yml`.

```markdown
# Status

A website where a photo club publishes its albums.

## Now

- Building the May album page (`docs/publishing.md`, step 2)

## Waiting

- Owner: allow comments or not (`DL_COMMENTS_20260412_004`)

## Next

1. Move last year's originals to the external drive

## See also

- Rules in force: `docs/decisions/CURRENT.md`
```

- **List only what is open, one line each.** An item goes in when it starts and comes out when it is finished, no matter how old it is. The page then grows with the amount of open work and not with the age of the project.
- **If you are not sure that something is finished, leave it in.**
- **Point to rules and details. Do not copy them.** A copy goes out of date.
- **Update the page when you finish or stop,** in the same commit as the work.
- **When it passes one page, take things out.** Remove finished items and move details to other documents. Do not squeeze the sentences.

When an item is finished, move what is worth keeping:

| What is left | Where it goes |
| --- | --- |
| A rule to follow from now on | A decision |
| Something you learned | The document on that topic |
| Nothing else | The commit message |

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

A topic is one question, such as `ALBUM_SCHEDULE`, not a field such as `PUBLISHING`. Only one decision per topic can be in force. When the answer changes, use the same topic again.

### Fields

| Field | When | Content |
| --- | --- | --- |
| `id`, `status`, `date` | Always | `date` is the day of the decision |
| `decision-makers` | Always | Who settled it, by name, separated by commas. The agent's name if it decided within the scope it was given |
| `area`, `scope` | Always | Topic area, and what the rule applies to |
| `rule` | Always | What to do now, including exceptions. Several lines are fine |
| Reason, in the body | Always | One to three sentences |
| The owner's words, in the body | When the owner settled it | `Owner's words: "..."`. "No quote on record" only for a decision recorded later |
| `## Why it was dropped` section | When the status is `deprecated` | The reason, and who decided it |
| `proposed-by` | When someone else settled it | Who proposed it |
| `review-when` | When the rule forbids or limits something | A condition or a date |
| `enforced-by` | When a script or test checks every rule in it | Path of that file |
| `supersedes` | When it replaces a decision | IDs of the old decisions |
| `depends-on` | When it must be reviewed if another decision changes | IDs of those decisions |
| `pending-updates` | When something could not be updated yet | Other repositories or documents |
| `recorded`, `migrated-from` | When it was settled earlier than it is written down, or moved from an old log | The day it was written here, and the old IDs |
| `Considered Options`, `Consequences` sections | For major decisions | As in MADR |

A decision is major if it is hard to undo, affects another repository, or involves cost, personal data or publishing.

### Status

| Status | Meaning | In force |
| --- | --- | --- |
| `proposed` | Suggested, waiting for the owner | No |
| `accepted` | Settled | Yes |
| `rejected` | Turned down | No |
| `deprecated` | Dropped without a replacement | No |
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
5. Update `STATUS.md` if the change finishes or opens something.
6. Run `build`, then `check --base main`.
7. Commit everything together. List what you cannot update yet, such as another repository, under `pending-updates`.
8. Tell the owner which decisions you recorded, or that there were none.

| Situation | What to do |
| --- | --- |
| Everything changes | Supersede the decision |
| Part of it changes | Supersede the whole decision and restate the rules that stay |
| Several decisions become one | List all old IDs under `supersedes` |
| One decision becomes several | List all new IDs in the old status |
| It is dropped without a replacement | Set `deprecated` and add `## Why it was dropped` |
| A decision it depends on changes | Check whether this one still holds |
| The owner is not ready to decide | Leave it `proposed` with `review-when`. The old decision stays in force |

### Carry-over table

When you replace a decision that had more than one rule, add this table to the new decision so that no rule disappears unnoticed. Copy each old rule word for word. If you split a decision, put the full table in one of the new files.

```markdown
## <old ID> carry-over

| Old rule | Result |
| --- | --- |
| The first rule, as it was written | Kept here |
| The second rule, as it was written | Dropped, and why |
```

### What you may still edit

You may update the status, `area`, `review-when`, `enforced-by`, `depends-on`, `pending-updates` and typos in the body, and add the reason when you drop a decision. Leave `rule`, `scope`, the dates, the decision-makers and the `supersedes` links as they were. Never delete a decision file.

## Checks

The tool blocks only problems that have one right answer.

| The tool blocks | The tool warns about | A reader must check |
| --- | --- | --- |
| Missing fields or reason | A new decision that the owner did not settle, or recorded later without their words | Old rules left in a guide without an ID |
| A new decision by the owner without their words, or with an unfilled `"..."` | A decision dropped without a replacement | Decisions in force that contradict each other |
| A decision dropped without a reason | A dependency that is no longer in force | Readings that became stricter than the original |
| Unknown or reused IDs, missing files | A review date that has come | Whether a moved decision still means the same |
| Guides that cite a short ID or a decision not in force | Updates still pending | Whether each restriction has a reason and exceptions |
| A proposal that replaces an accepted decision | Changes to the body of a settled decision | Whether `STATUS.md` is true and lists all open work |
| One-sided or circular links | Documents that cite decisions but are not listed as guides | Whether a quote is genuine |
| A carry-over table without a row for every old rule | A status page or a rules page over 4,000 characters | Whether a check under `enforced-by` really covers the rule |
| Settled decisions rewritten or deleted | A status page more than 7 days behind the latest commit | |
| Generated pages out of date | Rules that are not on the pages because a tool checks them | |
| Two decisions in force for one topic | A new decision with the same scope as another | |
| A decision in the wrong folder, or a broken link to one | Any file that still cites a decision that lost its force | |

- Compare with your main branch: `check --base main`. Only then can the tool see which rules were added, dropped, moved or rewritten. It lists them so that the owner can confirm them.
- A warning goes away once the branch is merged. So a rule that the owner did not settle also says "Settled by" and the name on the rules page.
- The tool searches every file that Git does not ignore for old IDs. List files and folders that only record the past under `history` in `config.yml`.
- Run the checker before you commit, and again in CI. Make it a separate job so that other failing tests cannot hide it.
- Read the related sentences whenever a decision changes. Compare all guides with `CURRENT.md` when the owner asks.
- Add a new check only for a problem that has really happened.

## Who does what

| Task | Who |
| --- | --- |
| Settle, drop, tighten or loosen a policy | The owner |
| Choose how to implement work within a given scope | The agent doing the work, named under `decision-makers` |
| Write the decision, update the guides and `STATUS.md`, run the checker | The agent doing the work |
| Independent review | Another agent, when the owner asks |

- Approval of a task is not approval of a policy. "Go ahead" approves that task.
- When the owner changes a rule in conversation, record it as part of the same work.
- When you finish, tell the owner which decisions you recorded, or that there were none. The tool cannot see a decision that nobody wrote down, but the owner can notice that it is missing.
- Tell the owner briefly about new and dropped rules, conditions the agent added, and questions that need an answer.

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

Write the change and its reason in [CHANGELOG.md](CHANGELOG.md), raise the version, and note the version in each repository that uses a copy. A copy can wait until the next time you work in that repository.

## How this differs from standard ADRs

| Addition | Problem it addresses |
| --- | --- |
| `rule` and a generated `CURRENT.md` | Old and current decisions get mixed up |
| Who proposed, who settled, and the owner's words | An agent's suggestion turns into the owner's decision |
| Reason, exceptions and review condition for restrictions | A restriction grows stricter once its reason is forgotten |
| Replacing whole decisions, with a carry-over table | Decisions that are half in force pile up |
| Checking citations in guides | A decision changes but a guide keeps the old rule |
| A folder for decisions that are not in force | A search shows an old rule as if it were current |
| Pages that load at the start | An agent starts work without having read the rules |
| A status page that holds only open work | Status documents grow until nobody keeps them up to date |

## Limits

- The tool does not understand sentences. An old rule without an ID, or a rule moved with a different meaning, has to be found by reading.
- That mentioning the old way pulls an agent towards it comes from the authors' experience and other developers' reports, not from a study.
- The tool cannot tell whether a decision really came from the owner. An agent can invent a quote. So the owner should look at every new rule before it is merged. If agents push with an account of their own, you can also make GitHub require your review for `docs/decisions/`.
- The tool compares topics and scopes as text. It misses two decisions on the same question that use different words.
- Splitting shortens what an agent reads at once. A project with many rules still has many rules.
- The 4,000 characters and the 7 days are rough choices, not measured values.
- The decision files have been tried on two real projects, and the status page on one. None of this has been used for a long time.

## Sources

- [Michael Nygard, Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): short records, old decisions kept
- [MADR](https://adr.github.io/madr/): template and statuses
- [Evolu, Architecture decision records for coding agents](https://www.evolu.dev/blog/architecture-decision-records-for-coding-agents): agents picking the same number, proposals kept apart from approvals
- [OpenAI, Harness engineering](https://openai.com/index/harness-engineering/): short guides and regular clean-up
- [Claude Code, Memory](https://code.claude.com/docs/en/memory): loading files with `@` in `CLAUDE.md`
