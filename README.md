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

You need Git, Python 3.9 or later and PyYAML. In the top folder of your repository, run:

```bash
dir=$(mktemp -d)
git clone --depth 1 https://github.com/juhyeonglee0409/Tabulex "$dir"
python3 -m pip install PyYAML
python3 "$dir/tabulex.py" init
```

For records in Korean, use `init --lang ko`.
If pip refuses because the environment is externally managed, as with Python from Homebrew, add `--user --break-system-packages` to its command.

`init` copies the tool, the [template](template/) and a GitHub Actions workflow. It adds the entry text to `AGENTS.md` and `CLAUDE.md`, and leaves what is already in them as it is. If any other file is already there, it stops and changes nothing. Then:

1. Fill in `docs/STATUS.md`. The owner says which state the project is in, and you write it with today's date:

   ```text
   State: active (confirmed 2026-04-12)
   ```

   Use `slow` if nothing is due. `stopped` also needs a decision. See [Is the project still running?](RULES.md#is-the-project-still-running)

2. Edit `docs/decisions/config.yml`: name your areas and list the documents that contain rules.
3. Record what the owner has already decided. [`docs/decisions/README.md`](template/docs/decisions/README.md) has the format. If there is nothing yet, record nothing.
4. Build and check, then commit everything together:

   ```bash
   python3 scripts/tabulex.py build
   python3 scripts/tabulex.py check
   ```

From the second commit on, run `check --base main` to also see which rules were added, dropped or rewritten. The template includes a GitHub Actions workflow that does this on every push. Already have a decision log? See [Moving from an old log](RULES.md#moving-from-an-old-log).

### In every new repository

If AI agents create your repositories, tell them once. Put this where your agent keeps instructions for all projects, such as your personal preferences in Claude or `~/.codex/AGENTS.md` for Codex on your computer:

```text
When you create a repository for me, or start work in one that is still empty, set up Tabulex first.
Skip it in forks, copies of other people's repositories and throwaway experiments, and if docs/decisions/ exists. In a repository that already has content, ask me first.
How: follow "Set it up" at https://github.com/juhyeonglee0409/Tabulex. Then ask me what the project is and whether it is active.
```

In Korean:

```text
내 저장소를 새로 만들거나 아직 비어 있는 저장소에서 작업을 시작할 때는 먼저 Tabulex를 설치한다.
포크, 남의 저장소를 복사한 것, 금방 버릴 실험, 이미 docs/decisions/가 있는 저장소에는 설치하지 않는다. 이미 내용이 있는 저장소라면 먼저 나에게 묻는다.
방법: https://github.com/juhyeonglee0409/Tabulex 의 "Set it up"을 따르고, init에 --lang ko를 붙인다. 설치한 뒤 어떤 프로젝트인지, 지금 진행 중인지 나에게 묻는다.
```

## "Why didn't we use that?"

`CURRENT.md` says only what to do. What was tested and dropped is written in the decision, with the situation in which that holds. The raw output it rests on is saved in `docs/evidence/`. Neither is read day to day, but a plain search leads to both:

```text
$ git grep -in "compress" -- docs
docs/decisions/DL_ORIGINALS_20260302_001.md:31:| Compress videos until GitHub accepts them | The trip video was still 214 MB | For full-length ...
docs/decisions/DL_ORIGINALS_20260302_001.md:33:Output: `docs/evidence/DL_ORIGINALS_20260302_001/compress-and-push.txt`
```

This keeps one failed test from turning into a ban, and lets anyone check the reason later. The [recording guide](template/docs/decisions/README.md#write-down-what-was-not-used) says how to write it down.

## "What else would that change?"

Decisions rest on each other. If the album came out on another day, the deadline for photos would be wrong, and so would the day on which they are chosen. `impact` lists them before anyone changes anything:

```text
$ python3 scripts/tabulex.py impact DL_ALBUM_SCHEDULE_20260410_003
When albums are published (DL_ALBUM_SCHEDULE_20260410_003)
  When photos are due (DL_PHOTO_DEADLINE_20260412_005)
    How photos are chosen (DL_PHOTO_CHOICE_20260412_006)
NOTE   to review if it changes: 1 that rest on it directly, 1 through another
NOTE   also cited in: docs/publishing.md
impact: 0 blocked, 0 warnings
```

It follows the links that a decision names under `depends-on`, so it finds only what someone wrote down. The list says what to read again, not what is wrong.

## Studies and releases

Most projects need only the basic form above. If yours also runs tests that decisions rest on, or releases versions, turn on the extended form. From a clone of this repository, run this in your own:

```bash
python3 "$dir/tabulex.py" init --extended
```

It works for a new repository and for one that is already set up. It adds one guide, one setting and one line in `AGENTS.md`, and changes nothing else. You get three things:

- **Studies** say what was tested, what was expected before the result was known, and what came out. A decision names the study it rests on.
- **Releases** say which decisions are live, in which version, and which checks were not made.
- **`done`** lists what is missing before a goal is finished.

`impact` then goes from a study that was wrong to the decisions that rest on it and the release that carries them. The [guide](template-extended/EXTENDED.md) (in [Korean](template-extended/EXTENDED.ko.md)) shows an example. The pages to read at the start stay the same two.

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

Version 1.7.3 ([changes](CHANGELOG.md)). The decision files have been set up in four real projects, and the status page with the state of the project in three. Evidence folders have not been used in real work yet, and nothing here has been used for a long time.

The [extended form](#studies-and-releases) follows the record system of a larger project. About 400 of its records fit into this form in a trial, but nobody has worked with it yet.

## License

[MIT](LICENSE)
