# Tabulex

Records that tell an AI agent which rules are in force and what is going on **now**.

[Rules](RULES.md) · [한국어 규칙](RULES.ko.md) · [Example](example/) · [Changelog](CHANGELOG.md)

When several AI agents work on a project one after another, decisions go wrong in familiar ways:

- An agent reads an old decision and follows it as if it were current.
- A decision changes, but a guide still states the old rule.
- An agent's suggestion ends up recorded as the owner's decision.
- The status document grows until nobody keeps it up to date.

Tabulex gives agents two short pages to read:

- **`CURRENT.md`: what to follow.** It is generated from decision files, one per decision, and holds only the rules in force. Reasons and history stay in the decision files until someone needs them. When the page gets long, it splits by area, so that an agent reads only what its task needs.
- **`STATUS.md`: what is going on.** It is written by hand and holds only open work. Finished items come out.

## What it looks like

You write a decision in `docs/decisions/`. The format is [MADR](https://adr.github.io/madr/) with a few extra fields:

```markdown
---
id: DL_ORIGINALS_20260302_001
status: accepted
date: 2026-03-02
decision-makers: Owner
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
```

`tabulex.py build` turns it into this part of `CURRENT.md`:

> ### Where originals are stored
>
> Applies to: Original photos and videos
>
> - Store videos and files over 50 MB on the external drive.
> - Remove location data from photos before committing them.
>
> Source: DL_ORIGINALS_20260302_001<br>Review when: Another way to store large files becomes available

The [example](example/) shows a status page next to it.

## Set it up

You need Python 3.9 or later and PyYAML.

1. Copy [`tabulex.py`](tabulex.py) to `scripts/` in your repository, and the contents of [`template/`](template/) to its root.
2. Edit `docs/decisions/config.yml`: name your areas and list the documents that contain rules.
3. Fill in `docs/STATUS.md`.
4. Write your first decision. [`docs/decisions/README.md`](template/docs/decisions/README.md) has the format.
5. Build and check:

   ```bash
   pip install PyYAML
   python3 scripts/tabulex.py build
   python3 scripts/tabulex.py check
   ```

6. Add this to `AGENTS.md` or `CLAUDE.md`:

   ```markdown
   Before you start, read `docs/STATUS.md` (open work) and `docs/decisions/CURRENT.md` (rules in force).
   To add or change a rule, follow `docs/decisions/README.md`.
   When you finish or stop, update `docs/STATUS.md` in the same commit.
   ```

From the second commit on, run `check --base main` to also see which rules were added, dropped or rewritten. The template includes a GitHub Actions workflow that does this on every push. Already have a decision log? See [Moving from an old log](RULES.md#moving-from-an-old-log).

## What the checker does

`check` never edits a file. It blocks problems with one right answer, for example:

- a guide that cites a decision no longer in force
- a proposal that replaces an accepted decision
- a replaced decision whose rules are not all accounted for
- an accepted decision that was rewritten or deleted
- a decision that was dropped without a reason
- a `CURRENT.md` that is out of date

It warns about things the owner should see, such as a new rule that an agent settled, a rule that was dropped, or a status page that fell behind.

It does not understand sentences. It cannot tell that a guide states an old rule in its own words, so someone still has to read the related text when a decision changes. The [full list](RULES.md#checks) is in the rules.

## Status

Version 1.2 ([changes](CHANGELOG.md)). The decision files have been tried on one real project. The status page is new and has not been tried yet.

## License

[MIT](LICENSE)
