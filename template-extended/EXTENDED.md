# Recording studies and releases

This repository uses the extended form of [Tabulex](https://github.com/juhyeonglee0409/Tabulex). It answers two questions that decisions alone leave open: what does this rest on, and is it live yet? [README.md](README.md) still says how to write a decision.

Day to day, nothing changes. `CURRENT.md` and `STATUS.md` stay the only pages to read at the start. Open a study or a release only when a task needs it.

| Record | Says | Where |
| --- | --- | --- |
| Decision | What to do | `docs/decisions/DL_...` |
| Study | What was tested and what came out | `docs/research/RS_...` |
| Release | What went out, and which decisions are in it | `docs/releases/RL_...` |

IDs look like those of decisions: `RS_TOPIC_YYYYMMDD_NUMBER`. Other files in these folders are left alone.

## Study

Write one if a decision will rest on the result. A quick look needs no record.

1. **Before you see any result, commit the plan.** Set the status to `planned` and write under `expect` what would count as an answer, so that anyone could judge it.
2. Do the test. Set the status to `done`, copy each line of `expect` into `findings` and put one verdict in front of it. Leave `holds-for` as it was planned, unless the test covered less.
3. Record what follows from it as a decision that names the study under `depends-on`, also if everything stays as it is.

```markdown
---
id: RS_PRINT_SIZE_20260501_001
status: done
date: 2026-05-01
by: Claude
holds-for: "Photos from phones of the last five years"
expect:
  - "At least 8 of 10 members call the A4 print sharp."
  - "Cropped photos stay sharp at A4."
findings:
  - supported: "At least 8 of 10 members call the A4 print sharp."
  - not measured: "Cropped photos stay sharp at A4."
  - observed: "Night photos look grainy at any size."
evidence:
  - "The ten answer sheets, in the club's binder"
---

# Are phone photos sharp enough at A4?

Ten members looked at the same twelve prints. Nine called them sharp. Nobody had brought a cropped photo.
```

| Verdict | Use it when |
| --- | --- |
| `supported` | the line under `expect` came true |
| `failed` | it did not |
| `unclear` | the result does not settle it |
| `invalid` | something in the test was wrong, so it cannot answer the question |
| `not measured` | you did not get to it. Never leave the line out |
| `observed` | you noticed it along the way. Also use this for everything if there was no plan |

- **A study states facts. It is not a rule.** `failed` forbids nothing until the owner decides so.
- **`expect` is not written afterwards.** If you looked first, leave it out and use `observed`.
- **`evidence` says where the output is:** a path in this repository, or in words where it is kept. Never put secrets or personal data in the repository.
- If a finished study turns out to be wrong, set `invalid`, add `## Why it is invalid` and leave the findings as they are. `check` then lists the decisions to look at again. Once there is a new study, put the old ID under its `supersedes` and set the old status to `superseded by <new ID>`.
- If you give up on a study before it is done, set `stopped` and add `## Why it was stopped`.

## Release

Write one after something went out and you have seen it run there.

```markdown
---
id: RL_ORDER_PAGE_20260510_001
status: released
date: 2026-05-10
by: Claude
version: "4f1c2ab"
where: "The club's website"
carries-out:
  - DL_PRINT_SIZE_20260502_007
checks:
  tests: passed
  order on a phone: not run
---

# Order page

The version was read from the live page.
```

- **Take `version` from the place where it runs,** not from what you meant to send.
- **Write down checks that were not made.** Use `passed`, `failed`, `not run`, or `not recorded` if you cannot find out. Never write `passed` for a check that you did not see pass. A check that was `not run` may be filled in later.
- **"Accepted" means decided, not live.** If a decision needs a release to have any effect, add `needs-release: yes` to it. `check` then lists it until it is in one.
- If it is taken back, set `rolled back` and add `## Why it was rolled back`. For the next version, write a new release.

## Is it finished?

If a goal needs several things, list their topics in the decision that set it, or in the study:

```markdown
---
id: DL_PRINT_SIZE_20260502_007
status: accepted
date: 2026-05-02
decision-makers: Owner
area: Product
scope: "Prints that members order"
rule:
  - "Print at A4."
depends-on:
  - RS_PRINT_SIZE_20260501_001
needs-release: yes
done-when:
  - RL_ORDER_PAGE
---

# Size of prints

## Context and Problem Statement

A4 was sharp enough in the test.

Owner's words: "A4 it is. Put it on the order page."
```

A release counts only if it names the decision under `carries-out`. For a goal in a study, that is a decision that rests on the study.

Before you tell the owner that it is finished, run `done`. It lists what is missing, and what was never checked:

```text
$ python3 scripts/tabulex.py done DL_PRINT_SIZE_20260502_007
NOTE   RL_ORDER_PAGE_20260510_001: check not run: order on a phone
NOTE   Size of prints: nothing is missing from what the records name
done: 0 blocked, 0 warnings
```

Tell the owner both. The tool cannot see a part that nobody listed.

## If a study was wrong

`impact` starts at the study and ends at what is live:

```text
$ python3 scripts/tabulex.py impact RS_PRINT_SIZE_20260501_001
Are phone photos sharp enough at A4? (RS_PRINT_SIZE_20260501_001)
  Size of prints (DL_PRINT_SIZE_20260502_007)
    Order page (RL_ORDER_PAGE_20260510_001, released)
NOTE   to review if it changes: 1 that rest on it directly, 1 through another
impact: 0 blocked, 0 warnings
```

## What `check` looks at

| Blocks | Warns or notes |
| --- | --- |
| A finished study without findings or evidence, or with a line of `expect` that has no verdict or two | A result whose plan is in no earlier commit, or that departs from it |
| `supported` or `failed` for something that was not under `expect` | A decision that rests on a study without a result, or on one that is invalid or was replaced |
| A finished study or a release that was rewritten or deleted | A release that went out although a check failed, or with a decision that the owner has not settled |
| Something stopped, invalid or rolled back without a reason | Studies waiting for a result, and studies that no record rests on |
| | Links and goals that were removed, or not taken over by a new record |
| Links to records that do not exist | Decisions that are in no release yet, and goals that are not finished |

- Merge without squashing if you want the earlier commit with the plan to stay visible.
- Git shows which file came first. It cannot show whether someone had already seen the result.
- The tool does not know what is really running. It repeats what the release says.
