# Tabulex rules, version 1.7

[한국어](RULES.ko.md)

These rules say how to record a decision, change it, and pass it on to the next AI agent. The goal: an agent that has never seen the project reads two short pages and knows which rules are in force and what is going on.

The **owner** is the person who has the final say on the project.

How to write, change and look up a decision is in the [recording guide](template/docs/decisions/README.md). It is part of these rules. Every project keeps a copy as `docs/decisions/README.md`.

## The short version

1. **One decision, one file.** Files live in `docs/decisions/`.
2. **Day to day, read two pages.** `CURRENT.md` holds the rules in force. It is generated, so never edit it by hand. `STATUS.md` says whether the project is still running and holds the work that is still open.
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
| Current state | Whether the project is still running, work in progress, blockers, next steps | `docs/STATUS.md` |
| Evidence | Test output, logs, measurements | `docs/evidence/<ID>/`, or an existing document that the decision points to |
| Study or release | What was tested and what came out, which decisions are live | `docs/research/` and `docs/releases/`, with the [extended form](template-extended/EXTENDED.md) |

- Write down what was not used, too, if it was tested and dropped or the owner turned it down. The [recording guide](template/docs/decisions/README.md#write-down-what-was-not-used) says how.
- Do not record guesses or undecided ideas as decisions.
- Leave out secrets, customer data and other people's personal data, also when you quote the owner.

## Files and reading order

```text
AGENTS.md                    signpost: says to read STATUS.md and CURRENT.md first
CLAUDE.md                    loads the signpost and those two pages in Claude Code
docs/STATUS.md               state of the project and open work, written by hand
docs/decisions/
  CURRENT.md                 rules in force, generated
  areas/                     rules by area, generated once CURRENT.md is split
  inactive/                  decisions that are not in force, moved here by build
  README.md                  how to record a decision here
  config.yml                 areas, guides, status page, archived log
  DL_TOPIC_YYYYMMDD_001.md   one decision in force
docs/evidence/<ID>/          raw output that a decision rests on
docs/archive/                old logs that no longer have force
```

1. Read the signpost.
2. Read `STATUS.md` and `CURRENT.md`, any document the rules point to, and the page of every area your task touches. If you are not sure whether an area matters, read its page.
3. Open a decision file to see the reason or to propose a change.
4. Open `docs/evidence/` and `docs/archive/` only to find out why something was done, or not done, in the past.

- **Load the pages at the start where you can.** An agent can skip a sentence that says "read this first". Claude Code loads the files that `CLAUDE.md` names with `@` ([setup](README.md#set-it-up)). Other agents follow the sentence in `AGENTS.md`. Do not load the pages of other areas this way, so that an agent reads only those its task touches.
- **A rule found in `inactive/` has no force.** A search finds old rules and proposals next to current ones, and the line it shows does not say which is which. The path does: `build` moves everything that is not `accepted` there.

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

## The status page

`CURRENT.md` says what to follow. `docs/STATUS.md` says what is going on. You can use another file, such as an existing `MASTER_CONTEXT.md`: set its path under `status` in `config.yml`.

It has a short description, the state of the project, and the lists Now, Waiting, Next and See also. Here is an [example](example/docs/STATUS.md).

- **List only what is open, one line each.** An item goes in when it starts and comes out when it is finished, no matter how old it is. The page then grows with the amount of open work and not with the age of the project.
- **Under open work, write what you found out so far,** if the next session would otherwise have to find it out again. One line for each fact, with where to see it. Say so if it is a guess. When the work is finished, it leaves the page together with the item.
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

### Is the project still running?

A list of open work looks the same whether a project is busy or was given up long ago. So the page says which it is, in one line above the first `##` heading:

```text
State: active (confirmed 2026-04-12)
State: slow (confirmed 2026-04-12). No deadlines
State: stopped (confirmed 2026-06-01, `DL_PROJECT_STATE_20260601_005`)
State: not confirmed
```

| State | Meaning | What an agent does |
| --- | --- | --- |
| `active` | The owner is working on it | Recommends the next work |
| `slow` | It goes on, but nothing is due | Recommends work when asked, and calls nothing urgent |
| `stopped` | The owner put it away or gave it up | Starts and recommends nothing. Does only what the owner asks for |
| `not confirmed` | Nobody has asked the owner yet | Asks first |

- **Only the owner sets the state.** Ask, and do not work it out from the commits. A stopped project gets commits too, for example when someone tidies its records.
- **Write the day on which the owner confirmed it.** Projects often stop without anyone saying so. If an `active` or `slow` project was confirmed more than 30 days ago, ask again before you recommend work.
- **Stopping is a decision.** Record why the owner stopped, what may still be done and which rules still apply, and name that decision in the line. When the project resumes, that decision loses its force and the line changes with it.
- **Take a stopped project's work off the lists.** Move what is open under `## If it resumes`. Leave under `## Waiting` only what has to be done anyway, such as deleting customer data.
- **If only a part has stopped,** keep the state of the project and record that part as a decision.

## Checks

The tool blocks only problems that have one right answer.

| The tool blocks | The tool warns about | A reader must check |
| --- | --- | --- |
| Missing fields or reason, or a date in the future | A new decision that the owner did not settle, or recorded later without their words | Old rules left in a guide without an ID |
| A new decision by the owner without their words, or with a placeholder such as `"..."` or `TBD` | A decision dropped without a replacement | Decisions in force that contradict each other |
| A decision dropped, rejected or ruled out without a reason | A dependency that is no longer in force, or a link that was removed or not taken over by a new decision | Readings that became stricter than the original |
| Unknown or reused IDs, missing files, files not saved as UTF-8 | A review date that has come | Whether a moved decision still means the same |
| Guides that cite a short ID or a decision not in force | Updates still pending | Whether each restriction has a reason and exceptions |
| A proposal that replaces an accepted decision | Changes to the body of a settled decision | Whether `STATUS.md` is true and lists all open work |
| One-sided or circular links | Documents that cite decisions but are not listed as guides | Whether a quote is genuine |
| A carry-over table without a row for every old rule | A status page or a rules page over 4,000 characters | Whether a check under `enforced-by` really covers the rule |
| Settled decisions rewritten, deleted, or put back in force after they lost it | A status page more than 7 days behind the latest commit | Whether the evidence shows what the decision says |
| Generated pages out of date | Rules that are not on the pages because a tool checks them | |
| Two decisions in force for one topic | A new decision with the same scope as another | |
| A decision in the wrong folder, or a broken link to one | Any file that still cites a decision that lost its force | |
| A status page without a state, or a stopped project without a decision in force | A state confirmed more than 30 days ago or never, or a stopped project that still lists work under "Now" or "Next" | Whether the owner really confirmed the state |
| Evidence that was changed or deleted, that Git ignores, or that no decision names | | |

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
- When you finish, tell the owner briefly which rules are new or dropped, which conditions you added, and which questions need an answer. If you recorded no decision, say so. The tool cannot see a decision that nobody wrote down, but the owner can notice that it is missing.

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

## Left out on purpose

| What | Why not | When that holds |
| --- | --- | --- |
| Search by meaning | It needs an index that has to be kept up to date. An agent can try several words with `git grep` | While there are few enough files for a word search |
| A separate database or server | Rules, code and records could no longer change in one commit | While the work happens in Git |
| A hook that loads the pages at the start | The `@` lines in `CLAUDE.md` do the same without a script | In Claude Code. An agent without such lines may need a hook |
| Saving every conversation | Secrets and personal data get in, and the useful part is hard to find | While the output that a decision rests on is saved |

## Limits

- The tool does not understand sentences. An old rule without an ID, or a rule moved with a different meaning, has to be found by reading.
- That mentioning the old way pulls an agent towards it comes from the authors' experience and other developers' reports, not from a study.
- The tool cannot tell whether a decision really came from the owner. An agent can invent a quote. So the owner should look at every new rule before it is merged. If agents push with an account of their own, you can also make GitHub require your review for `docs/decisions/`.
- The tool cannot tell that something was tried and never written down. If a search finds nothing, that does not prove nobody tried it.
- `impact` follows only the links that someone wrote under `depends-on`. It lists what to read again and cannot tell which of it is wrong.
- The tool compares topics and scopes as text. It misses two decisions on the same question that use different words.
- Splitting shortens what an agent reads at once. A project with many rules still has many rules.
- The tool warns about an old confirmation only when someone runs it, and nobody runs it in a project that stopped. The agent has to look at the date itself.
- The 4,000 characters, the 7 days and the 30 days are rough choices, not measured values. The rules as a whole have not been used for a long time yet.
- Conversations are not kept in the repository. Claude Code deletes the ones on your computer after 30 days unless you raise [`cleanupPeriodDays`](https://code.claude.com/docs/en/settings-reference).

## Sources

- [Michael Nygard, Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions): short records, old decisions kept
- [MADR](https://adr.github.io/madr/): template and statuses
- [Evolu, Architecture decision records for coding agents](https://www.evolu.dev/blog/architecture-decision-records-for-coding-agents): agents picking the same number, proposals kept apart from approvals
- [OpenAI, Harness engineering](https://openai.com/index/harness-engineering/): short guides and regular clean-up
- [Claude Code, Memory](https://code.claude.com/docs/en/memory): loading files with `@` in `CLAUDE.md`
