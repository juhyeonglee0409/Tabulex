# Changelog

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
