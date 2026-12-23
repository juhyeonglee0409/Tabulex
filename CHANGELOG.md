# Changelog

## 1.7.3

What a session finds out in the middle of its work now has a place.

**Added**

- Under an item of open work, the status page holds the facts that the next session would otherwise have to find out again. Until now only finished work said where such facts go, so they were lost when a session stopped halfway.

**To update a copy**

1. In `AGENTS.md`, change the line about finishing or stopping to the one in the [template](template/AGENTS.md). If some readers must not see results early, such as an independent reviewer, name another place for them.
2. The tool is the same except for its version number.

## 1.7.2

**Changed for every project**

- `check --base` also warns when a new decision replaces an old one and leaves out its `pending-updates` or its condition under `review-when`.

**Added to the extended form**

- The verdict `invalid`, for a line that the test could not answer because something in the test was wrong. `failed` means that the test worked and the answer was no.
- The status `invalid`, for a finished study that turns out to be wrong before there is a new one. The findings stay as they were. `check` lists every decision that rests on it.

**To update a copy**

As for 1.7.1.

## 1.7.1

A review found cases in which the tool said that all was well when it was not.

**Fixed for every project**

- `check --base` warns when a link under `depends-on` was removed. Until now `impact` simply got shorter. A link that moved on to the new version of a decision is fine, and so is one to something that was dropped.
- It also warns when a new decision replaces an old one and leaves out what the old one rested on.

**Fixed in the extended form**

- `done` counts a release only if it carries the decision. A later release on the same topic with other decisions in it no longer hides a check that failed. With `needs-release` alone, `done` now also looks at the checks.
- Each line under `expect` gets exactly one verdict.
- `check --base` warns when `holds-for` differs from the plan, or when a line of the plan is gone from the finished study.
- Studies and decisions that replace others, or lose something under `done-when` or `needs-release`, are treated like the links above.

**To update a copy**

Replace `tabulex.py`. If you use the extended form, also replace `docs/decisions/EXTENDED.md`.

## 1.7.0

Projects that run studies or release versions can turn on an extended form. Without it, nothing changes.

**Added**

- `tabulex.py init --extended` turns it on, also in a repository that is already set up.
- Studies in `docs/research/`. What is expected is committed before the result is known, and every line of it gets a verdict, also when it failed or was not measured.
- Releases in `docs/releases/`, with the decisions they carry out and the checks that were not made.
- `needs-release` and `done-when` for decisions, and `tabulex.py done <ID>`, which lists what is still missing.
- `impact` also starts at a study and also shows the newest release that carries a decision.

**Why**

These are the parts that a larger project with a record system of its own uses most, above all the plan before the result and the checks marked as not run. Results that failed and checks that nobody made are the first to go missing without a place for them. What it hardly uses is left out: withdrawn records, required notes on visuals and feedback, an index and code for replaying each study.

**To update a copy**

Do what 1.6.0 says. The extended form is optional.

## 1.6.0

The tool shows what a change would touch.

**Added**

- `tabulex.py impact <ID>` lists the decisions that rest on this one, the direct ones first and the rest under them. It follows `depends-on` to the end, also through a decision that was replaced. It names decisions that mention the ID without a link, and other files that cite it.
- The [recording guide](template/docs/decisions/README.md) says when to write `depends-on`, and to run `impact` before changing a decision. Until now `check` warned only afterwards, and only about direct links.

**To update a copy**

1. Replace `tabulex.py`.
2. Replace `docs/decisions/README.md` with the new guide and add back what you wrote for your own project.
3. In `AGENTS.md`, change the line about rules to the one in the [template](template/AGENTS.md).
4. Links for old decisions can wait. Add them when you next work on one.

## 1.5.3

The rules are the same. One command sets up a repository.

**Added**

- `tabulex.py init` copies the tool, the template and the workflow, and adds the entry text to `AGENTS.md` and `CLAUDE.md`. `--lang ko` sets up Korean records. It never overwrites a file. Run it from a clone, because it needs the template folders.
- The [README](README.md#in-every-new-repository) has a text that tells an agent to set up every new repository.
- `AGENTS.md` and `CLAUDE.md` are now in the template, and `AGENTS.md` and `config.yml` also in Korean.

**Changed**

- The template lists `AGENTS.md` under `guides` instead of `README.md`, because a new repository may not have a README.

A copy that is already set up needs no update.

## 1.5.2

The rules are the same, in half the length. `RULES.md` went from 434 lines to 213, because it no longer repeats what other documents say.

**Changed**

- How to write, change and look up a decision is now only in the [recording guide](template/docs/decisions/README.md), the file that every project copies. The guide now also has what used to be only in `RULES.md`: how to phrase a rule, what to do when a decision is split, merged or changed in part, and what may still be edited. An agent that writes a decision reads the guide, not the rules.
- The status page sample is only in the [example](example/docs/STATUS.md).
- The comparison with standard ADRs is gone. The [README](README.md) names the same problems.

**Added**

- The recording guide and the status page in Korean, in [`template-ko/`](template-ko/).

**To update a copy**

1. Replace `docs/decisions/README.md` with the new guide and add back what you wrote for your own project.
2. Replace `tabulex.py`. Only its version number is different.

## 1.5.1

The rules are the same. The tool closes ways around them.

**Stricter**

- `check --base` blocks a decision that was dropped, rejected or replaced and is then set back to `accepted`. Write a new decision instead.
- Dates in the future are blocked: `date`, `recorded` and the day on which the owner confirmed the state. A state with such a date was never asked about again. One day ahead is allowed, because it can be tomorrow for the owner and still today on a server.
- Text inside `<!-- -->` no longer counts, since a reader does not see it. This applies to the owner's words, reasons, tables and the state.
- `TBD`, `TODO`, `?` and the like are not the owner's words, a reason or a table entry. A reason of only `...` is not one either.
- The owner's words are on the same line as `Owner's words:`, or below it after `>` or a quotation mark. An ordinary paragraph below an empty `Owner's words:` used to count.

**Fixed**

- A guide, status page or archive that was not saved as UTF-8 stopped the tool without a file name. The tool now names every such file.
- Files with a byte order mark, which some Windows programs add, are read like any other.

**To update a copy**

1. Replace `tabulex.py`.
2. Run `check` and fill in what it reports. If you cannot find the owner's words, write "No quote on record". Do not make them up.

## 1.5

A status page listed the open work of a project that had been given up. An agent that read only that page recommended the work as urgent.

**Stricter**

- The status page says above its first `##` heading whether the project is `active`, `slow` or `stopped`, and on which day the owner confirmed it. Write `not confirmed` until the owner has answered. The tool blocks a page without this line.
- A stopped project names the decision that stopped it.

**Added**

- What an agent does in each state, and a line for `AGENTS.md`.
- The tool warns when the state was never confirmed or was last confirmed more than 30 days ago. The warning about a page that falls behind the commits cannot see a project that stopped, because such a project has no new commits.
- It also warns when a stopped project still lists work under "Now" or "Next".

**To update a copy**

1. Replace `tabulex.py`.
2. Ask the owner which state the project is in, and add the [state line](RULES.md#is-the-project-still-running) to the status page. If you cannot ask now, write `State: not confirmed`.
3. Add the line that starts with "Go by the state" from the [README](README.md#set-it-up) to `AGENTS.md`.

## 1.4

Tabulex could say what is in force, but not why something was not used.

**Added**

- `## Ruled out` in a decision: what was tested or turned down, why not, and when that holds. Rows may be added after the decision is settled. The tool blocks a row that is not filled in.
- `docs/evidence/<ID>/` for the raw output that a decision rests on. The tool blocks evidence that was changed or deleted, that Git ignores (many projects ignore `*.log`), or that no decision names.
- Steps for answering "why didn't we use that?", and a line in `AGENTS.md` that sends agents there before they try a new approach.
- [What Tabulex itself leaves out](RULES.md#left-out-on-purpose), and why.

**Stricter**

- A `rejected` decision needs a section `## Why it was rejected`, and the owner's words if the owner turned it down.

**To update a copy**

1. Replace `tabulex.py` and run `check`. Rejected decisions may need a reason, or a line "No quote on record".
2. Copy the sections "Write down what was not used" and "Find out why something was not used" from the [template](template/docs/decisions/README.md) to your `docs/decisions/README.md`.
3. Add the line that starts with "Before you try a new approach" from the [README](README.md#set-it-up) to `AGENTS.md`.

## 1.3

An outside review found ways around the checker. Each one below was reproduced first.

**Stricter**

- `decision-makers` is compared by exact name, separated by commas. Before, "Claude (owner not asked)" counted as the owner.
- An unfilled `Owner's words: "..."` no longer counts as a quote. A new decision by the owner needs their words. "No quote on record" is only for a decision with `recorded`, because it was settled before it was written down.
- Only one decision per topic can be in force. The topic is the part of the ID before the date.
- A carry-over table must repeat every old rule word for word and say what happened to it. Before, only the number of rows was counted.

**Changed**

- Decisions that are not in force, proposals included, move to `docs/decisions/inactive/`. `build` moves them. Before, a search showed old rules and proposals next to current ones with nothing to tell them apart.
- A rule that the owner did not settle shows who did on the rules page. Before, this was only a warning that went away with the merge.
- The setup now loads the pages through `CLAUDE.md` in Claude Code instead of only asking the agent to read them.
- The agent ends its work by saying which decisions it recorded, or that there were none.

**Added**

- The tool searches the whole repository for decisions that lost their force, not only the listed guides, and finds `AGENTS.md` files in subfolders. List files that record the past under `history` in `config.yml`.
- It warns when a new decision has the same scope as another, and when a new decision stays off the rules pages because of `enforced-by`.
- It blocks broken links to decision files, since files now move.

**To update a copy**

1. Replace `tabulex.py`.
2. Run `build`. It moves the decisions that are not in force and updates the pages.
3. Run `check --base main` and fix what it reports. Links to moved files need `inactive/` in the path, and old carry-over tables need the exact text of each old rule.
4. Add files and folders that only record the past to `history` in `config.yml`.
5. If you use Claude Code, add the `@` lines from the [README](README.md#set-it-up) to `CLAUDE.md`.

## 1.2

**Changed**

- The tool warns when a rules page passes 4,000 characters instead of 10,000, the same limit as the status page. A long page of rules scatters attention just as a long status page does.
- The rules now say how to shorten a rules page: split by area, move rules to where they are needed, leave checks to tools, then merge or drop.

**Added**

- `enforced-by` names the script or test that checks a decision. The pages then show only the title. The tool warns whenever a rule is taken off the pages this way.
- `check --base` lists decisions that moved to another area.

**To update a copy**

1. Replace `tabulex.py`.
2. Run `build` and `check --base main`. If a page is now too long, follow [When `CURRENT.md` gets long](RULES.md#when-currentmd-gets-long).

## 1.1

**Added**

- A status page, `docs/STATUS.md`, that lists only open work. Version 1 said nothing about where the current state goes, so an agent knew the rules but not what was going on. The tool warns when the page gets long or falls behind the commits.
- One rules page per area, once `CURRENT.md` gets long. Set `always-read` in `config.yml`.
- `check --base` now lists rules that are new or replaced. It warns when the owner did not settle a new decision, when their words are missing, and when a decision was dropped. Before, an agent could settle or drop a rule without anyone noticing.

**Stricter**

- A decision settled by the owner needs a line `Owner's words: "..."` or "No quote on record".
- A `deprecated` decision needs a section `## Why it was dropped`.
- An accepted decision can no longer become `rejected`.

**To update a copy**

1. Replace `tabulex.py`.
2. Add a status page and its path under `status` in `config.yml`. This is optional.
3. If you do not call the owner "Owner" in `decision-makers`, set `owner` in `config.yml`. With `language: ko` the default is "사용자".
4. Run `build` and `check --base main`, and fix what it reports.

## 1.0

First version.
