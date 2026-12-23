# Tabulex

Records that tell an AI agent which rules are in force and what is going on **now**.

[Rules](RULES.md) · [Recording guide](template/docs/decisions/README.md) · 한국어 [규칙](RULES.ko.md), [기록 안내서](template-ko/docs/decisions/README.md) · [Example](example/) · [Changelog](CHANGELOG.md)

When several AI agents work on a project one after another, decisions go wrong in familiar ways:

- An agent reads an old decision and follows it as if it were current.
- A decision changes, but a guide still states the old rule.
- An agent's suggestion ends up recorded as the owner's decision.
- The status document grows until nobody keeps it up to date.
- An agent finds the to-do list of a project that was given up, and recommends it as urgent work.
- Nobody remembers why something was not used, so an agent tries it again.

Tabulex gives agents two short pages to read:

- **`CURRENT.md`: what to follow.** It is generated from decision files, one per decision, and holds only the rules in force. Reasons and history stay in the decision files until someone needs them. When the page gets long, it splits by area, so that an agent reads only what its task needs.
- **`STATUS.md`: what is going on.** It is written by hand. It says whether the project is still running and holds only open work. Finished items come out.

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

You need Git, Python 3.9 or later and PyYAML.

1. Copy [`tabulex.py`](tabulex.py) to `scripts/` in your repository, and the contents of [`template/`](template/) to its root. To keep records in Korean, copy [`template-ko/`](template-ko/) over it, and set `language: ko` and `owner: 사용자` in `docs/decisions/config.yml`.
2. Edit `docs/decisions/config.yml`: name your areas and list the documents that contain rules.
3. Fill in `docs/STATUS.md`. The owner says which state the project is in, and you write it with today's date:

   ```text
   State: active (confirmed 2026-04-12)
   ```

   Use `slow` if nothing is due. `stopped` also needs a decision. See [Is the project still running?](RULES.md#is-the-project-still-running)

4. Write your first decision. [`docs/decisions/README.md`](template/docs/decisions/README.md) has the format.
5. Build and check:

   ```bash
   pip install PyYAML
   python3 scripts/tabulex.py build
   python3 scripts/tabulex.py check
   ```

6. Add this to `AGENTS.md`:

   ```markdown
   Before you start, read `docs/STATUS.md` (state of the project and open work) and `docs/decisions/CURRENT.md` (rules in force), unless you already see them.
   Go by the state at the top of `docs/STATUS.md`. If it is `slow`, call nothing urgent. If it is `stopped`, start and recommend nothing unless the owner asks for it. If it is not confirmed, or `active` or `slow` and confirmed more than 30 days ago, ask the owner before you recommend work.
   A rule in `docs/decisions/inactive/` has no force.
   Before you try a new approach, or when asked why something was not used, search `docs/decisions/` and `docs/evidence/` for it.
   To add or change a rule, follow `docs/decisions/README.md`.
   When you finish or stop, update `docs/STATUS.md` in the same commit, and say which decisions you recorded, or that there were none.
   ```

7. If you use Claude Code, add this to `CLAUDE.md`. It loads the files at the start of every session, so an agent cannot skip them:

   ```text
   @AGENTS.md
   @docs/STATUS.md
   @docs/decisions/CURRENT.md
   ```

From the second commit on, run `check --base main` to also see which rules were added, dropped or rewritten. The template includes a GitHub Actions workflow that does this on every push. Already have a decision log? See [Moving from an old log](RULES.md#moving-from-an-old-log).

## "Why didn't we use that?"

`CURRENT.md` says only what to do. What was tested and dropped is written in the decision, with the situation in which that holds. The raw output it rests on is saved in `docs/evidence/`. Neither is read day to day, but a plain search leads to both:

```text
$ git grep -in "compress" -- docs
docs/decisions/DL_ORIGINALS_20260302_001.md:31:| Compress videos until GitHub accepts them | The trip video was still 214 MB | For full-length ...
docs/decisions/DL_ORIGINALS_20260302_001.md:33:Output: `docs/evidence/DL_ORIGINALS_20260302_001/compress-and-push.txt`
```

This keeps one failed test from turning into a ban, and lets anyone check the reason later. The [recording guide](template/docs/decisions/README.md#write-down-what-was-not-used) says how to write it down.

## What the checker does

`check` never edits a file. It blocks problems with one right answer, for example:

- a guide that cites a decision no longer in force
- a new decision by the owner without the owner's words
- two decisions in force for the same topic
- a proposal that replaces an accepted decision
- a replaced decision whose rules are not all accounted for
- an accepted decision that was rewritten or deleted
- a decision that was dropped or rejected without a reason
- saved evidence that was changed or deleted
- a `CURRENT.md` that is out of date
- a status page that does not say whether the project is still running

It warns about things the owner should see, such as a new rule that an agent settled, a rule that was dropped, an old decision that is still cited somewhere, a status page that fell behind, or a project whose state the owner has not confirmed for 30 days. A rule that the owner did not settle also carries the name of whoever did on the rules page.

`build` keeps proposals and replaced decisions in `docs/decisions/inactive/`. A plain search then shows in the path which rules have no force:

```text
docs/decisions/inactive/DL_ALBUM_SCHEDULE_20260305_002.md:9:  - "Publish one album every Friday at 19:00."
docs/decisions/DL_ALBUM_SCHEDULE_20260410_003.md:9:  - "Publish one album every Sunday at 18:00."
```

It does not understand sentences. It cannot tell that a guide states an old rule in its own words, that a quote is made up, or that a decision or a failed test was never written down. Someone still has to read the related text when a decision changes, and the owner should look at new rules before they are merged. The [full list](RULES.md#checks) is in the rules.

## Status

Version 1.5.2 ([changes](CHANGELOG.md)). The decision files have been set up in four real projects, and the status page with the state of the project in three. Evidence folders have not been used in real work yet, and nothing here has been used for a long time.

## License

[MIT](LICENSE)
