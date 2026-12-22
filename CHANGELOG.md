# Changelog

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
