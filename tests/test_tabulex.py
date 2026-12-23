"""python3 -m unittest discover -s tests"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tabulex as tool  # noqa: E402

A, B, C = "DL_A_20260101_001", "DL_B_20260102_002", "DL_C_20260103_003"
OLD = "DL_OLD_20250101_001"
CONFIG = "archive: docs/archive/LOG.md\nareas:\n  - Work\nguides:\n  - guide.md\nhistory-sections:\n  guide.md:\n    - \"9.\"\n"


TODAY = date.today().isoformat()
STATE = f"State: active (confirmed {TODAY})\n"
QUOTE = 'Owner\'s words: "Do it."\n'


def record(key, status="accepted", rules=("Rule",), extra="", body="", by="Owner", quote=QUOTE, scope="All"):
    day = "-".join(re.search(r"_(\d{4})(\d\d)(\d\d)_", key).groups())
    lines = "".join(f"  - {json.dumps(x, ensure_ascii=False)}\n" for x in rules)
    return (f"---\nid: {key}\nstatus: {status}\ndate: {day}\ndecision-makers: {by}\narea: Work\n"
            f"scope: {scope}\nrule:\n{lines}{extra}---\n\n# Title of {key}\n\n## Context and Problem Statement\n\nReason\n\n{quote}{body}")


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.write("docs/decisions/config.yml", CONFIG)
        self.write("docs/archive/LOG.md", f"# Old log\n\n## {OLD}\n")
        self.write("guide.md", "# Guide\n\n## 9. History\n")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def add(self, key, **kwargs):
        """Write a decision where build would put it."""
        for path in self.root.glob(f"docs/decisions/**/{key}.md"):
            path.unlink()
        folder = "docs/decisions" if kwargs.get("status", "accepted") == "accepted" else "docs/decisions/inactive"
        self.write(f"{folder}/{key}.md", record(key, **kwargs))

    def current(self):
        return (self.root / "docs/decisions/CURRENT.md").read_text(encoding="utf-8")

    def check(self, base=None, build=True):
        if build:
            config, found = tool.load(self.root, tool.Report())
            for name, text in tool.render(config, found).items():
                self.write(f"docs/decisions/{name}", text)
        return tool.check(self.root, base)

    def blocked(self, words, **kwargs):
        errors = self.check(**kwargs).errors
        self.assertTrue(any(words in x for x in errors), f"{words!r} not in {errors}")

    def clean(self, **kwargs):
        report = self.check(**kwargs)
        self.assertEqual(report.errors, [])
        return report

    def warned(self, words, **kwargs):
        warnings = self.clean(**kwargs).warnings
        self.assertTrue(any(words in x for x in warnings), f"{words!r} not in {warnings}")

    def git(self, *args, day="2026-01-01"):
        when = {"GIT_AUTHOR_DATE": f"{day}T00:00:00Z", "GIT_COMMITTER_DATE": f"{day}T00:00:00Z"}
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, env={**os.environ, **when})

    def commit(self, day="2026-01-01"):
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-qm", "x", day=day)


class Records(Case):
    def test_valid(self):
        self.add(A)
        self.assertEqual(self.clean().warnings, [])

    def test_time_stays_text(self):
        self.write(f"docs/decisions/{A}.md", record(A).replace('  - "Rule"', "  - 18:00"))
        self.clean()
        self.assertIn("- 18:00\n", self.current())

    def test_bad_records(self):
        good = record(A)
        cases = {
            "missing field: scope": good.replace("scope: All\n", ""),
            "unknown field: superseeds": good.replace("scope:", "superseeds: x\nscope:"),
            "duplicate field: scope": good.replace("scope: All", "scope: All\nscope: Some"),
            "file name and id differ": good.replace(f"id: {A}", "id: DL_X_20260101_001"),
            "id must look like": good.replace(f"id: {A}", "id: DL_001"),
            "not the decision date": good.replace("date: 2026-01-01", "date: 2026-01-02"),
            "unknown status": good.replace("accepted", "active"),
            "date must be YYYY-MM-DD": good.replace("2026-01-01", "2026-13-01"),
            "area is not in config.yml": good.replace("area: Work", "area: Other"),
            "rule must be a non-empty list": good.replace('rule:\n  - "Rule"\n', "rule: Rule\n"),
            "no reason under": good.replace("\nReason\n", "\n").replace(QUOTE, ""),
            "no line with the owner's words": good.replace(QUOTE, ""),
            "dropped without a reason": good.replace("accepted", "deprecated"),
            "no title": good.replace("# Title of", "Title of"),
            "exceptions belong in rule": good + "\n### Exceptions\n\nCustomer data\n",
            "no front matter": "# Title\n",
        }
        for words, text in cases.items():
            with self.subTest(words):
                self.write(f"docs/decisions/{A}.md", text)
                self.blocked(words)

    def test_a_title_may_mention_exceptions(self):
        self.write(f"docs/decisions/{A}.md", record(A).replace("# Title of", "# Exception handling in"))
        self.clean()

    def test_owner_words(self):
        for quote in (QUOTE, "No quote on record\n", "확정 원문: \"그렇게 해\"\n", "원문 없음\n", "Owner’s words (two messages): \"Yes\"\n"):
            with self.subTest(quote):
                self.add(A, quote=quote)
                self.clean()
        self.add(A, quote="", status="proposed")
        self.clean()
        self.add(A, quote="", by="Claude")
        self.clean()

    def test_a_placeholder_is_not_a_quote(self):
        for quote in ('Owner\'s words: "..."\n', "Owner's words: “…”\n", "Owner's words: <what they said>\n", "Owner's words:\n",
                      "확정 원문: \"...\"\n", "Owner's words:\n\n## Decision Outcome\n\nText\n"):
            with self.subTest(quote):
                self.add(A, quote=quote)
                self.blocked("no line with the owner's words")
        for quote in ("Owner's words:\n\n> Yes, do it.\n", "확정 원문: \"ㅇㅇ\"\n", 'Owner\'s words: "👍"\n', 'Owner\'s words: "...fine"\n'):
            with self.subTest(quote):
                self.add(A, quote=quote)
                self.clean()

    def test_a_word_that_stands_for_nothing_is_not_a_quote(self):
        for text in ("TBD", "todo", "TODO: ask", "FIXME", "?", "???", "미정", "작성 예정"):
            with self.subTest(text):
                self.add(A, quote=f'Owner\'s words: "{text}"\n')
                self.blocked("no line with the owner's words")
        for text in ("네", "Yes?", "TODO lists go in the status page", "미정인 건 비워 둬"):
            with self.subTest(text):
                self.add(A, quote=f'Owner\'s words: "{text}"\n')
                self.clean()

    def test_a_reader_cannot_see_a_comment(self):
        for quote in ('<!-- Owner\'s words: "Do it." -->\n', "<!--\nNo quote on record\n-->\n", "Owner's words: <!-- copy them here -->\n",
                      "Owner's words: <!-- copy them here -->\nThe site was slow.\n", "Owner's words: <!-- x -->\n\nThe site was slow.\n"):
            with self.subTest(quote):
                self.add(A, quote=quote)
                self.blocked("no line with the owner's words")
        self.write(f"docs/decisions/{A}.md", record(A).replace("\nReason\n", "\n<!-- Reason -->\n").replace(QUOTE, ""))
        self.blocked("no reason under")
        self.add(A, quote=f"<!-- Ask again? -->\n{QUOTE}")
        self.clean()

    def test_a_quote_further_down_is_marked_as_one(self):
        self.add(A, quote="Owner's words:\n\nThe site was slow.\n")
        self.blocked("no line with the owner's words")
        for quote in ("Owner's words:\n> Yes\n", "Owner's words:\n\n> Yes\n", "Owner's words:\n\n“Yes”\n", "Owner's words:\n\n- \"Yes\"\n", "Owner's words (two messages):\n\n1. \"Yes\"\n2. \"Go\"\n", "확정 원문:\n\n「그래」\n"):
            with self.subTest(quote):
                self.add(A, quote=quote)
                self.clean()

    def test_a_reason_is_filled_in(self):
        for text in ("TBD", "...", "<!-- why -->"):
            with self.subTest(text):
                self.add(A, status="deprecated", body=f"\n## Why it was dropped\n\n{text}\n")
                self.blocked("dropped without a reason")
                self.write(f"docs/decisions/{A}.md", record(A).replace("\nReason\n", f"\n{text}\n").replace(QUOTE, ""))
                self.blocked("no reason under")

    def test_a_date_in_the_future(self):
        def key(days):
            return f"DL_F_{date.today() + timedelta(days):%Y%m%d}_001"
        self.add(key(1))  # already tomorrow for the owner, still today for a server on UTC
        self.clean()
        (self.root / f"docs/decisions/{key(1)}.md").unlink()
        self.add(key(2))
        self.blocked("date is in the future")
        (self.root / f"docs/decisions/{key(2)}.md").unlink()
        self.add(A, extra=f"recorded: {date.today() + timedelta(2)}\n")
        self.blocked("recorded is in the future")
        self.add(A, extra="review-when: 2999-01-01\n")
        self.clean()

    def test_a_file_that_is_not_utf_8_is_named(self):
        self.add(A)
        self.add(B, scope="Other")
        for name in (f"docs/decisions/{A}.md", "guide.md", "docs/archive/LOG.md"):
            with self.subTest(name):
                good = (self.root / name).read_bytes()
                (self.root / name).write_bytes(good + "한국어\n".encode("cp949"))
                self.blocked(f"{Path(name).name if A in name else name}: not saved as UTF-8")
                (self.root / name).write_bytes(good)
        self.clean()
        self.write("docs/decisions/config.yml", CONFIG)
        (self.root / "docs/decisions/config.yml").write_bytes(CONFIG.encode() + "# 한국어\n".encode("cp949"))
        with self.assertRaisesRegex(SystemExit, "config.yml: not saved as UTF-8"):
            tool.check(self.root)

    def test_a_byte_order_mark_is_fine(self):
        self.add(A)
        for name in (f"docs/decisions/{A}.md", "docs/decisions/config.yml", "guide.md", "docs/archive/LOG.md"):
            path = self.root / name
            path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        self.assertEqual(self.clean().warnings, [])
        self.commit()
        self.add(A, rules=("Rewritten",))
        self.blocked("rewritten (rule)", base="main")

    def test_only_the_exact_name_is_the_owner(self):
        for by, owner in (("Owner", True), ("owner", True), ("Claude, Owner", True), ("Claude (Owner not asked)", False),
                          ("product-owner bot", False), ("Claude", False)):
            with self.subTest(by):
                self.assertEqual(tool.settled_by({"decision-makers": by}, "Owner"), owner)

    def test_rules_the_owner_did_not_settle_are_marked(self):
        self.add(A)
        self.clean()
        self.assertNotIn("Settled by", self.current())
        self.add(A, by="Claude", quote="")
        self.clean()
        self.assertIn("<br>Settled by: Claude\n", self.current())

    def test_dropping_needs_a_reason(self):
        for heading in ("Why it was dropped", "폐기 이유"):
            with self.subTest(heading):
                self.add(A, status="deprecated", body=f"\n## {heading}\n\n## Other\n\nText\n")
                self.blocked("dropped without a reason")
                self.add(A, status="deprecated", body=f"\n## {heading}\n\nThe owner closed the shop\n")
                self.clean()

    def test_migrated(self):
        self.add(A, extra=f"migrated-from:\n  - {OLD}\n")
        self.blocked("needs recorded")
        self.add(A, extra=f"recorded: 2026-02-01\nmigrated-from:\n  - {OLD}\n")
        self.clean()
        self.add(A, extra=f"recorded: 2026-02-01\nmigrated-from:\n  - {B}\n")
        self.blocked("not in the archive")
        self.add(A, extra="recorded: 2025-01-01\n")
        self.blocked("recorded is earlier than date")

    def test_paths_in_rules(self):
        self.add(A, rules=("Read `docs/none.md`",))
        self.blocked("missing file: docs/none.md")
        self.add(A, rules=("Read `docs/archive/LOG.md`, `../other/x.md`, `https://example.com/a.html` and `src/<name>.py`",))
        self.clean()

    def test_current_is_generated(self):
        self.add(A)
        self.clean()
        self.add(B)
        self.blocked("CURRENT.md does not match", build=False)
        self.assertEqual(tool.build(self.root).errors, [])
        self.clean(build=False)

    def test_build_keeps_the_last_good_page(self):
        self.add(A)
        tool.build(self.root)
        before = self.current()
        self.write(f"docs/decisions/{B}.md", "broken")
        self.assertTrue(tool.build(self.root).errors)
        self.assertEqual(self.current(), before)


class RuledOut(Case):
    """Why something was not used, and the raw output that shows it."""

    TABLE = "\n## {}\n\n| What | Why not | When that holds |\n| --- | --- | --- |\n"
    ROW = "| Embeddings | `git grep` found every file | Up to 40 files |\n"

    def test_rejecting_needs_a_reason(self):
        self.add(A, status="rejected")
        self.blocked("rejected without a reason")
        for heading in ("Why it was rejected", "거절 이유"):
            self.add(A, status="rejected", body=f"\n## {heading}\n\nToo slow\n")
            self.clean()
        self.add(A, status="rejected", body="\n## Why it was rejected\n\nToo slow\n", quote="")
        self.blocked("no line with the owner's words")
        self.add(A, status="rejected", body="\n## Why it was rejected\n\nToo slow\n", quote="", by="Claude")
        self.clean()

    def test_every_row_is_filled_in(self):
        for heading in ("Ruled out", "안 쓴 방법"):
            table = self.TABLE.format(heading)
            for row in ("| Embeddings | | |\n", "| Embeddings | Slow | ... |\n", "| Embeddings | Slow |\n"):
                self.add(A, body=table + self.ROW + row)
                self.blocked("ruled out without a reason: Embeddings")
            self.add(A, body=table + self.ROW)
            self.clean()

    def test_rows_may_be_added_later_but_not_changed(self):
        table = self.TABLE.format("Ruled out")
        self.add(A)
        self.add(B, scope="Other", body=table + self.ROW)
        self.clean()
        self.commit()
        self.add(A, body=table + self.ROW)
        self.add(B, scope="Other", body=table + self.ROW + "| Tags | Nobody kept them up | Small teams |\n")
        self.assertEqual(self.clean(base="main").warnings, [])
        self.add(B, scope="Other", body=table + self.ROW.replace("every", "no"))
        self.warned(f"{B}.md: the body of a settled decision changed", base="main")
        self.add(B, scope="Other")
        self.warned(f"{B}.md: the body of a settled decision changed", base="main")

    def test_a_rejected_proposal_is_reported(self):
        self.commit()
        self.add(A, status="rejected", body="\n## Why it was rejected\n\nToo slow\n")
        self.assertIn(f"turned down since main: {A}", self.clean(base="main").notes)


class Evidence(Case):
    FILE = f"docs/evidence/{A}/run.txt"

    def setUp(self):
        super().setUp()
        self.add(A, body=f"\nTimes: `{self.FILE}`.\n")
        self.write(self.FILE, f"{OLD} 3.2 s\n")

    def test_it_may_hold_old_ids(self):
        self.assertEqual(self.clean().warnings, [])

    def test_the_file_must_exist(self):
        (self.root / self.FILE).unlink()
        self.blocked(f"{A}: names evidence that is not there: {self.FILE}")

    def test_it_belongs_to_a_decision_that_names_it(self):
        self.write("docs/evidence/README.md", "")
        self.write("docs/evidence/.DS_Store", "")
        self.clean()
        self.write("docs/evidence/loose.txt", "")
        self.blocked("docs/evidence/loose.txt: evidence belongs in a folder named after its decision")
        (self.root / "docs/evidence/loose.txt").unlink()
        self.write(f"docs/evidence/{B}/run.txt", "")
        self.blocked(f"docs/evidence/{B}: evidence belongs in a folder")
        self.add(B, scope="Other")
        self.blocked(f"{B}: say in the decision what docs/evidence/{B}/ shows")
        self.add(B, scope="Other", body=f"\nSee `docs/evidence/{B}/`, and `{self.FILE}`\n")
        self.clean()

    def test_ignored_files_would_be_lost(self):
        self.write(".gitignore", "*.log\n.DS_Store\n")
        self.commit()
        self.write(f"docs/evidence/{A}/.DS_Store", "")
        self.clean()
        self.write(f"docs/evidence/{A}/run.log", "")
        self.blocked(f"docs/evidence/{A}/run.log: git ignores this file")

    def test_it_stays_as_it_was(self):
        self.commit()
        self.write(f"docs/evidence/{A}/두 번째.txt", "2.9 s\n")
        self.assertEqual(self.clean(base="main").warnings, [])
        self.git("add", "-A")
        self.git("commit", "-qm", "y")
        self.write(f"docs/evidence/{A}/두 번째.txt", "1.0 s\n")
        self.blocked(f"docs/evidence/{A}/두 번째.txt: evidence was changed or deleted", base="main")
        self.git("checkout", "-q", "--", ".")
        self.git("mv", self.FILE, f"docs/evidence/{A}/renamed.txt")
        self.blocked(f"{self.FILE}: evidence was changed or deleted", base="main")

    def test_it_survives_a_move(self):
        self.commit()
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.write(f"docs/decisions/{A}.md", record(A, status=f"superseded by {B}", body=f"\nTimes: `{self.FILE}`.\n"))
        tool.build(self.root)
        self.assertTrue((self.root / f"docs/decisions/inactive/{A}.md").exists())
        self.assertEqual(self.clean(base="main", build=False).warnings, [])


class Folders(Case):
    """Decisions that are not in force live in inactive/, so that a plain search shows it in the path."""

    def test_build_moves_files(self):
        self.write(f"docs/decisions/{A}.md", record(A, status="proposed"))
        self.blocked(f"{A}: proposed decisions belong in docs/decisions/inactive/")
        report = tool.build(self.root)
        self.assertIn(f"{A}.md moved to docs/decisions/inactive/", report.notes)
        self.assertFalse((self.root / f"docs/decisions/{A}.md").exists())
        self.clean(build=False)
        self.write(f"docs/decisions/inactive/{A}.md", record(A))
        self.blocked("accepted decisions belong in docs/decisions/. Run build")
        tool.build(self.root)
        self.assertEqual([x.name for x in (self.root / "docs/decisions/inactive").iterdir()], [])
        self.clean(build=False)

    def test_the_same_id_twice(self):
        self.add(A)
        self.write(f"docs/decisions/inactive/{A}.md", record(A, status="proposed"))
        self.blocked("two files with this id")
        self.assertTrue(tool.build(self.root).errors)
        self.assertTrue((self.root / f"docs/decisions/inactive/{A}.md").exists())

    def test_links_that_a_move_breaks(self):
        self.add(A, status="proposed")
        self.write("docs/archive/LOG.md", f"# Old log\n\n## {OLD}\n\nNow [here](../decisions/{A}.md)\n")
        self.blocked(f"docs/archive/LOG.md: link to a decision that is not there: ../decisions/{A}.md")
        self.write("docs/archive/LOG.md", f"# Old log\n\n## {OLD}\n\nNow [here](../decisions/inactive/{A}.md)\n")
        self.clean()


class Topics(Case):
    def test_one_decision_in_force_per_topic(self):
        self.add(A)
        self.add("DL_A_20260104_004", status="proposed")
        self.clean()
        self.add("DL_A_20260104_004")
        self.blocked("in force for the same topic")
        self.add(A, status="superseded by DL_A_20260104_004")
        self.add("DL_A_20260104_004", extra=f"supersedes:\n  - {A}\n")
        self.clean()
        self.add("DL_A_MORE_20260105_005")
        self.clean()

    def test_same_scope_is_pointed_out_once(self):
        self.add(A)
        self.clean()
        self.commit()
        self.add(B)
        self.add(C)
        report = self.clean(base="main")
        self.assertEqual([x.split(". ")[0] for x in report.warnings],
                         [f"{B}: applies to the same thing as {A}", f"{C}: applies to the same thing as {A}, {B}"])
        self.git("add", "-A")
        self.git("commit", "-qm", "y")
        self.assertEqual(self.clean(base="main").warnings, [])


class Settings(Case):
    def test_only_areas_are_required(self):
        self.write("docs/decisions/config.yml", "areas:\n  - Work\n")
        self.add(A)
        self.clean()

    def test_korean_labels(self):
        self.write("docs/decisions/config.yml", "language: ko\nareas:\n  - Work\n")
        self.add(A)
        self.clean()
        self.assertIn("적용 범위: All", self.current())

    def test_bad_settings_stop_with_a_message(self):
        for text, words in (("guides:\n  - a.md\n", "areas is required"), ("areas: Work\n", "areas must be a list"),
                            ("areas:\n  - Work\nalways-read:\n  - Play\n", "unknown area: Play"),
                            ("areas:\n  - A B\n  - a-b\n", "same name"), ("language: xx\nareas:\n  - Work\n", "language must be"), ("area:\n  - Work\n", "unknown setting: area")):
            with self.subTest(words):
                self.write("docs/decisions/config.yml", text)
                with self.assertRaisesRegex(SystemExit, words):
                    tool.check(self.root)
        (self.root / "docs/decisions/config.yml").unlink()
        with self.assertRaisesRegex(SystemExit, "not found"):
            tool.check(self.root)


class Areas(Case):
    def split(self, *first):
        lines = "".join(f"  - {x}\n" for x in first)
        self.write("docs/decisions/config.yml", "areas:\n  - Work\n  - 소재와 주장\n  - Empty\n" + (f"always-read:\n{lines}" if first else ""))

    def setUp(self):
        super().setUp()
        self.add(A, rules=("First rule",))
        self.write(f"docs/decisions/{B}.md", record(B, rules=("Second rule",)).replace("area: Work", "area: 소재와 주장"))

    def test_one_page_by_default(self):
        self.split()
        self.clean()
        self.assertIn("Second rule", self.current())
        self.assertFalse((self.root / "docs/decisions/areas").exists())

    def test_split(self):
        self.split("Work")
        self.assertEqual(tool.build(self.root).errors, [])
        self.assertEqual(self.check(build=False).errors, [])
        self.assertIn("First rule", self.current())
        self.assertNotIn("Second rule", self.current())
        self.assertIn(f"- [소재와 주장](areas/소재와-주장.md): Title of {B}\n", self.current())
        self.assertNotIn("Empty", self.current())
        page = (self.root / "docs/decisions/areas/소재와-주장.md").read_text(encoding="utf-8")
        for words in ("Second rule", f"(../{B}.md)", "(../CURRENT.md)", "(../README.md)"):
            self.assertIn(words, page)

    def test_every_rule_is_on_exactly_one_page(self):
        for first in ((), ("Work",), ("소재와 주장",), ("Work", "소재와 주장")):
            self.split(*first)
            text = "".join(tool.render(*tool.load(self.root, tool.Report())).values())
            self.assertEqual((text.count("First rule"), text.count("Second rule")), (1, 1), first)

    def test_pages_are_kept_in_step(self):
        self.split("Work")
        tool.build(self.root)
        page = self.root / "docs/decisions/areas/소재와-주장.md"
        page.write_text(page.read_text(encoding="utf-8") + "edited\n", encoding="utf-8")
        self.blocked("does not match", build=False)
        page.unlink()
        self.blocked("does not match", build=False)

    def test_old_pages_are_removed_but_not_your_own_files(self):
        self.split("Work")
        tool.build(self.root)
        self.write("docs/decisions/areas/notes.md", "# My notes\n")
        self.split()
        self.blocked("no longer belongs to an area")
        tool.build(self.root)
        self.clean(build=False)
        self.assertEqual([x.name for x in (self.root / "docs/decisions/areas").iterdir()], ["notes.md"])

    def test_long_page(self):
        self.split()
        self.add(A, rules=("x" * tool.PAGE_LIMIT,))
        self.warned("Set always-read")
        self.split("Work")
        self.warned("Keep only what every task needs")
        self.split("소재와 주장")
        tool.build(self.root)
        self.warned("ask the owner which rules to merge or drop", build=False)

    def test_rules_checked_by_a_tool(self):
        self.split("Work")
        self.add(A, rules=("First rule",), extra="enforced-by: scripts/lint.py\n")
        self.blocked("enforced-by names a missing file")
        self.write("scripts/lint.py", "")
        self.clean()
        self.assertNotIn("First rule", self.current())
        self.assertIn(f"- [Title of {A}]({A}.md): `scripts/lint.py`\n", self.current())


class Status(Case):
    def setUp(self):
        super().setUp()
        self.write("docs/decisions/config.yml", CONFIG + "status: MASTER_CONTEXT.md\n")
        self.page("## Now\n\n- Work\n")
        self.add(A)

    def page(self, text, state=STATE):
        self.write("MASTER_CONTEXT.md", state + text)

    def test_missing_page(self):
        self.assertEqual(self.clean().warnings, [])
        (self.root / "MASTER_CONTEXT.md").unlink()
        self.blocked("file not found: MASTER_CONTEXT.md")

    def test_it_may_cite_proposals_but_not_old_rules(self):
        self.add(B, status="proposed")
        self.page(f"- Owner: {B}\n- {A}\n")
        self.assertEqual(self.clean().warnings, [])
        self.add(A, status="deprecated", body="\n## Why it was dropped\n\nReason\n")
        self.blocked("MASTER_CONTEXT.md:3: cites a decision that is not in force")

    def test_long_page(self):
        self.page("가" * (tool.PAGE_LIMIT - len(STATE)))
        self.assertEqual(self.clean().warnings, [])
        self.page("가" * (tool.PAGE_LIMIT - len(STATE) + 1))
        self.warned("Take out finished work")

    def test_left_behind(self):
        self.commit(day="2026-01-01")
        self.write("work.txt", "1")
        self.commit(day="2026-01-08")
        self.assertEqual(self.clean().warnings, [])
        self.write("work.txt", "2")
        self.commit(day="2026-01-09")
        self.warned("not updated for 8 days")
        self.page("## Now\n\n- Something else\n")
        self.assertEqual(self.clean().warnings, [])
        self.commit(day="2026-01-09")
        self.assertEqual(self.clean().warnings, [])

    def test_the_state_is_required(self):
        for text in ("# Status\n\n## Now\n", f"# Status\n\n## Now\n\n{STATE}", f"State: running (confirmed {TODAY})\n", f"The {STATE}"):
            with self.subTest(text):
                self.write("MASTER_CONTEXT.md", text)
                self.blocked("does not say above the first ## heading whether the project is still running")
        for state in ("State: active\n", "State: slow (confirmed)\n", "State: active (confirmed 2026-02-31)\n"):
            with self.subTest(state):
                self.page("", state)
                self.blocked("the state needs the day")

    def test_the_state_was_not_confirmed_in_the_future(self):
        for days in (0, 1):
            self.page("", f"State: active (confirmed {date.today() + timedelta(days)})\n")
            self.assertEqual(self.clean().warnings, [])
        for state in ("active", "slow", "stopped"):
            with self.subTest(state):
                self.page("", f"State: {state} (confirmed {date.today() + timedelta(2)}, {A})\n")
                self.blocked("the owner cannot have confirmed the state in the future")

    def test_a_state_in_a_comment_does_not_count(self):
        self.page("", f"<!--\n{STATE}-->\n")
        self.blocked("does not say above the first ## heading whether the project is still running")

    def test_a_state_after_a_byte_order_mark(self):
        (self.root / "MASTER_CONTEXT.md").write_bytes(b"\xef\xbb\xbf" + STATE.encode())
        self.assertEqual(self.clean().warnings, [])

    def test_a_page_that_is_not_utf_8_is_named_once(self):
        self.page("")
        (self.root / "MASTER_CONTEXT.md").write_bytes("상태: 진행 중\n".encode("cp949"))
        errors = self.check().errors
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("MASTER_CONTEXT.md: not saved as UTF-8", errors[0])

    def test_a_page_may_have_text_around_the_state(self):
        for state in (f"# Status\n\nA website.\n\n{STATE}", f"State: slow (confirmed {TODAY}). No deadlines\n",
                      f"상태: 진행 중 ({TODAY} 확인)\n", f"상태: 천천히 ({TODAY} 확인). 마감 없음\n"):
            with self.subTest(state):
                self.page("\n## Now\n", state)
                self.assertEqual(self.clean().warnings, [])

    def test_nobody_asked_the_owner_yet(self):
        for state in ("State: not confirmed\n", "상태: 확인 필요\n"):
            with self.subTest(state):
                self.page("", state)
                self.warned("the owner has not confirmed whether the project is still running")

    def test_an_old_confirmation(self):
        for state in ("active", "slow"):
            for days, warnings in ((tool.STATE_DAYS, 0), (tool.STATE_DAYS + 1, 1)):
                with self.subTest(state=state, days=days):
                    self.page("", f"State: {state} (confirmed {date.today() - timedelta(days)})\n")
                    self.assertEqual(sum("Ask whether it still holds" in x for x in self.clean().warnings), warnings)

    def test_stopping_is_a_decision(self):
        self.page("## If it resumes\n\n- Work\n", "State: stopped (confirmed 2026-01-01)\n")
        self.blocked("no decision in force is named")
        self.add(B, status="proposed")
        self.page("## If it resumes\n\n- Work\n", f"State: stopped (confirmed 2026-01-01, `{B}`)\n")
        self.blocked("no decision in force is named")
        self.add(B, scope="Other")
        self.assertEqual(self.clean().warnings, [])
        self.add(B, status="deprecated", body="\n## Why it was dropped\n\nIt resumed\n")
        self.blocked("no decision in force is named")

    def test_a_stopped_project_has_no_list_of_work(self):
        for title in ("Now", "Next", "지금 하는 일", "다음 할 일", "다음 일"):
            with self.subTest(title):
                self.page(f"\n## {title}\n\n- Work\n", f"상태: 중단 (2026-01-01 확인, [{A}](docs/decisions/{A}.md))\n")
                self.warned(f"'## {title}' still lists work")
        self.page("\n## Waiting\n\n- Owner: delete the customer data\n", f"State: stopped (confirmed 2026-01-01, {A})\n")
        self.assertEqual(self.clean().warnings, [])

    def test_the_message_shows_the_line_in_the_language_of_the_project(self):
        self.page("", "")
        self.blocked("'State: active (confirmed YYYY-MM-DD)'")
        self.write("docs/decisions/config.yml", CONFIG + "status: MASTER_CONTEXT.md\nlanguage: ko\nowner: Owner\n")
        self.blocked("'상태: 진행 중 (YYYY-MM-DD 확인)'")


class Links(Case):
    def test_a_proposal_has_no_effect(self):
        self.add(A, rules=("Old rule",))
        self.add(B, status="proposed", rules=("New rule",), extra=f"supersedes:\n  - {A}\n")
        self.clean()
        self.assertIn("Old rule", self.current())
        self.assertNotIn("New rule", self.current())
        self.add(A, status=f"superseded by {B}")
        self.blocked("stays in force until it is")

    def test_supersession_needs_both_sides(self):
        self.add(A)
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.blocked("must be 'superseded by")
        self.add(A, status=f"superseded by {B}")
        self.clean()
        self.add(B)
        self.blocked("does not list this decision")

    def test_split_and_chain(self):
        self.add(A, status=f"superseded by {B}, {C}")
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.add(C, extra=f"supersedes:\n  - {A}\n")
        self.clean()
        self.add(A, status=f"superseded by {B}")
        self.add(B, status=f"superseded by {C}", extra=f"supersedes:\n  - {A}\n")
        self.add(C, extra=f"supersedes:\n  - {B}\n")
        self.clean()

    def test_every_old_rule_is_accounted_for(self):
        self.add(A, status=f"superseded by {B}", rules=("One", "Two"))
        link = f"supersedes:\n  - {A}\n"
        for heading in ("carry-over", "항목별 처리"):
            with self.subTest(heading):
                table = f"\n## {A} {heading}\n\n| Old rule | Result |\n| --- | --- |\n| One | Kept |\n"
                self.add(B, extra=link)
                self.blocked("carry-over")
                for row in ("", "| x | x |\n", "| Two | |\n", "| Two | ... |\n"):
                    self.add(B, extra=link, body=table + row)
                    self.blocked("say what happened to it: Two")
                self.add(B, extra=link, body=table + "| Two | Dropped, because |\n")
                self.clean()

    def test_carry_over_rows_may_differ_in_spacing(self):
        self.add(A, status=f"superseded by {B}", rules=("Use `a|b`  here.", "Two"))
        table = f"\n## {A} carry-over\n\n| Old rule | Result |\n|---|---|\n| Use `a\\|b` here | Kept |\n| two. | Kept |\n"
        self.add(B, extra=f"supersedes:\n  - {A}\n", body=table)
        self.clean()

    def test_unknown_and_circular(self):
        self.add(A, extra=f"depends-on:\n  - {B}\n")
        self.blocked("unknown decision")
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.blocked("forms a cycle")

    def test_warnings(self):
        self.add(A, status="deprecated", body="\n## Why it was dropped\n\nReason\n")
        self.add(B, extra=f"depends-on:\n  - {A}\npending-updates:\n  - other repository\nreview-when: 2026-01-01\n")
        text = "\n".join(self.clean().warnings)
        for words in ("not in force", "still to update", "review date reached"):
            self.assertIn(words, text)


class Impact(Case):
    def impact(self, key):
        report, lines = tool.impact(self.root, key)
        self.assertEqual(report.errors, [])
        return report.notes, lines

    def test_follows_the_links_to_the_end(self):
        self.add(A)
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.add(C, status="proposed", extra=f"depends-on:\n  - {B}\n")
        notes, lines = self.impact(A)
        self.assertEqual(lines, [f"Title of {A} ({A})", f"  Title of {B} ({B})", f"    Title of {C} ({C}, proposed)"])
        self.assertIn("1 that rest on it directly, 1 through another", notes[0])
        self.assertEqual(len(self.impact(B)[1]), 2)

    def test_lists_each_decision_once_by_the_shortest_way(self):
        self.add(A)
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.add(C, extra=f"depends-on:\n  - {B}\n  - {A}\n")
        self.assertEqual(self.impact(A)[1][1:], [f"  Title of {B} ({B})", f"  Title of {C} ({C})"])

    def test_a_link_to_a_replaced_decision_counts_for_the_new_one(self):
        self.add(A, status=f"superseded by {B}")
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.add(C, extra=f"depends-on:\n  - {A}\n")
        self.assertEqual(self.impact(B)[1][1:], [f"  Title of {C} ({C})"])
        self.assertEqual(self.impact(A)[1], [f"Title of {A} ({A}, not in force)", f"  Title of {C} ({C})"])

    def test_leaves_out_what_is_not_in_force_unless_it_leads_further(self):
        self.add(A)
        self.add(B, status="deprecated", extra=f"depends-on:\n  - {A}\n", body="\n## Why it was dropped\n\nNot needed\n")
        self.assertEqual(self.impact(A)[1][1:], [])
        self.add(C, extra=f"depends-on:\n  - {B}\n")
        notes, lines = self.impact(A)
        self.assertEqual(lines[1:], [f"  Title of {B} ({B}, not in force)", f"    Title of {C} ({C})"])
        self.assertIn("0 that rest on it directly, 1 through another", notes[0])

    def test_says_where_a_link_may_be_missing(self):
        self.add(A)
        self.add(B, body=f"\nSee {A}.\n")
        self.write("docs/how.md", f"See {A}.\n")
        self.write("docs/longer.md", f"See {A}B.\n")
        self.write("docs/archive/LOG.md", f"# Old log\n\n{A}\n")
        notes, _ = self.impact(A)
        self.assertIn("no decision names it", notes[0])
        self.assertIn(f"{B} mentions it", notes[1])
        self.assertEqual(notes[2:], ["also cited in: docs/how.md"])

    def test_a_link_does_not_disappear_unnoticed(self):
        self.add(A)
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.check()
        self.commit()
        self.add(B)
        self.warned(f"{B}: no longer names depends-on {A}", base="HEAD")
        self.add(A, status="deprecated", body="\n## Why it was dropped\n\nNot needed\n")
        self.assertFalse([x for x in self.clean(base="HEAD").warnings if "no longer names" in x])

    def test_a_link_may_move_on_to_the_new_version(self):
        self.add(A)
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.check()
        self.commit()
        self.add(A, status=f"superseded by {C}")
        self.add(C, scope="Other", extra=f"supersedes:\n  - {A}\n")
        self.add(B, extra=f"depends-on:\n  - {C}\n")
        self.assertEqual(self.clean(base="HEAD").warnings, [])

    def test_a_new_decision_takes_the_links_over(self):
        self.add(A)
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.check()
        self.commit()
        self.add(B, status=f"superseded by {C}", extra=f"depends-on:\n  - {A}\n")
        self.add(C, scope="Other", extra=f"supersedes:\n  - {B}\n")
        self.warned(f"{C}: replaces {B} without depends-on {A}", base="HEAD")
        self.add(C, scope="Other", extra=f"supersedes:\n  - {B}\ndepends-on:\n  - {A}\n")
        self.assertEqual(self.clean(base="HEAD").warnings, [])
        self.add(C, scope="Other", extra=f"supersedes:\n  - {B}\n")
        self.commit()
        self.assertEqual(self.clean(base="HEAD").warnings, [])  # said once

    def test_a_new_decision_takes_over_what_is_still_open(self):
        old = "review-when: The lease ends\npending-updates:\n  - The other repository\n"
        self.add(A, extra=old)
        self.check()
        self.commit()
        self.add(A, extra="review-when: The lease ends\n")
        self.assertEqual(self.clean(base="HEAD").warnings, [])  # the update was made
        self.add(A, status=f"superseded by {B}", extra=old)
        self.add(B, scope="Other", extra=f"supersedes:\n  - {A}\n")
        self.warned(f"{B}: replaces {A} without pending-updates 'The other repository', review-when 'The lease ends'", base="HEAD")
        self.add(B, scope="Other", extra=f"supersedes:\n  - {A}\nreview-when: The new lease ends\npending-updates:\n  - The other repository\n")
        self.assertEqual([x for x in self.clean(base="HEAD").warnings if "replaces" in x], [])

    def test_survives_a_cycle_and_refuses_an_unknown_id(self):
        self.add(A, extra=f"depends-on:\n  - {B}\n")
        self.add(B, extra=f"depends-on:\n  - {A}\n")
        self.assertEqual(len(self.impact(A)[1]), 2)
        with self.assertRaisesRegex(SystemExit, "no decision to read"):
            tool.impact(self.root, C)


class Extended(Case):
    STUDY, OTHER, SHIP = "RS_S_20260101_001", "RS_S_20260102_002", "RL_P_20260103_001"

    def setUp(self):
        super().setUp()
        self.write("docs/decisions/config.yml", CONFIG + "extended: true\n")

    def study(self, key=STUDY, status="done", expect=("It works",), findings=(("supported", "It works"),), evidence=("In the binder",), extra="", body=""):
        day = "-".join(re.search(r"_(\d{4})(\d\d)(\d\d)_", key).groups())
        text = f"---\nid: {key}\nstatus: {status}\ndate: {day}\nby: Agent\nholds-for: Here\n"
        text += "expect:\n" + "".join(f"  - {x}\n" for x in expect) if expect else ""
        text += "findings:\n" + "".join(f"  - {k}: {v}\n" for k, v in findings) if findings else ""
        text += "evidence:\n" + "".join(f"  - {x}\n" for x in evidence) if evidence else ""
        self.write(f"docs/research/{key}.md", f"{text}{extra}---\n\n# Title of {key}\n{body}")

    def plan(self, key=STUDY, **kwargs):
        self.study(key, status="planned", findings=(), evidence=(), **kwargs)

    def release(self, key=SHIP, carries=A, status="released", checks="  tests: passed\n", version="abc", body=""):
        day = "-".join(re.search(r"_(\d{4})(\d\d)(\d\d)_", key).groups())
        self.write(f"docs/releases/{key}.md", f"---\nid: {key}\nstatus: {status}\ndate: {day}\nby: Agent\nversion: {version}\nwhere: Site\n"
                   f"carries-out:\n  - {carries}\nchecks:\n{checks}---\n\n# Title of {key}\n{body}")

    def rests(self, key=A, on=STUDY, extra=""):
        self.add(key, extra=f"depends-on:\n  - {on}\n{extra}")

    def test_nothing_shows_without_the_setting(self):
        self.write("docs/decisions/config.yml", CONFIG)
        self.write("docs/research/RS_notes.md", "My own notes\n")
        self.add(A)
        report = self.clean()
        self.assertFalse(re.search("stud|release|RS_", " ".join(report.notes + report.warnings)))
        self.add(A, extra="needs-release: yes\n")
        self.blocked("needs the extended form")
        self.add(A)
        self.study()
        self.blocked("needs the extended form")
        with self.assertRaisesRegex(SystemExit, "extended form"):
            tool.done(self.root, A)

    def test_complete_records_are_clean(self):
        self.study()
        self.rests()
        self.release()
        self.write("docs/research/notes.md", "Free text\n")
        report = self.clean()
        self.assertEqual(report.warnings, [])
        self.assertIn("1 studies, 1 releases", report.notes)

    def test_what_a_study_needs(self):
        for words, kwargs in (
            ("no finding answers this line", {"findings": (("observed", "Something"),)}),
            ("no finding answers this line", {"findings": (("observed", "It works"),)}),
            ("only for a line under expect", {"expect": ()}),
            ("needs findings", {"findings": (), "expect": ()}),
            ("needs evidence", {"evidence": ()}),
            ("starts with one of", {"findings": (("good", "It works"),)}),
            ("evidence that is not there", {"evidence": ("docs/none.txt",)}),
            ("stopped without a reason", {"status": "stopped", "findings": ()}),
            ("unknown status", {"status": "accepted"}),
            ("invalid without a reason", {"status": "invalid"}),
            ("has no findings yet", {"status": "planned"}),
            ("what would count", {"status": "planned", "findings": (), "expect": ()}),
            ("unknown field", {"extra": "rule: x\n"}),
            ("unknown decision or study", {"extra": f"depends-on:\n  - {C}\n"}),
            ("topics without a date", {"extra": f"done-when:\n  - {C}\n"}),
        ):
            with self.subTest(words):
                self.study(**kwargs)
                self.blocked(words)
        for findings in ((("failed", "It works"),), (("unclear", "It works"),), (("invalid", "It works"),), (("not measured", "It works"), ("observed", "Else"))):
            self.study(findings=findings)
            self.clean()
        self.study(status="stopped", findings=(), body="\n## Why it was stopped\n\nToo slow\n")
        self.clean()

    def test_what_a_release_needs(self):
        self.add(A)
        for words, kwargs in (("unknown decision", {"carries": B}), ("checks must name", {"checks": "  tests: ok\n"}),
                              ("rolled back without a reason", {"status": "rolled back"}), ("unknown status", {"status": "live"})):
            with self.subTest(words):
                self.release(**kwargs)
                self.blocked(words)
        self.release()
        self.add(A, status="proposed")
        self.warned("has not settled")

    def test_a_replaced_study_reaches_the_decision(self):
        self.study()
        self.rests()
        self.plan(self.OTHER, extra=f"supersedes:\n  - {self.STUDY}\n")
        self.clean()
        self.study(self.OTHER, extra=f"supersedes:\n  - {self.STUDY}\n")
        self.blocked(f"must be 'superseded by {self.OTHER}'")
        self.study(status=f"superseded by {self.OTHER}")
        self.warned("Review this decision")
        self.write("guide.md", f"# Guide\n\n## 9. History\n\n## Now\n\n{self.STUDY}\n")
        self.blocked("study that no longer holds")

    def test_a_release_may_carry_a_decision_that_was_replaced_later(self):
        self.add(A, status=f"superseded by {B}")
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.release()
        self.assertEqual(self.clean().warnings, [])

    def test_a_decision_on_a_study_without_a_result(self):
        self.plan()
        self.rests()
        self.warned("no result yet")

    def test_the_plan_comes_before_the_result(self):
        self.add(A)
        self.check()
        self.commit()
        subprocess.run(["git", "-C", str(self.root), "branch", "base"], check=True)
        self.study()
        self.warned("no earlier commit has this plan", base="base")
        self.plan()
        self.commit()
        self.study()
        self.assertFalse([x for x in self.clean(base="base").warnings if "plan" in x])
        self.commit()
        self.assertFalse([x for x in self.clean(base="base").warnings if "plan" in x])
        self.study(expect=("It works a bit",), findings=(("supported", "It works a bit"),))
        self.warned("no earlier commit has this plan", base="base")

    def test_finished_records_stay_as_they_are(self):
        self.add(A)
        self.study()
        self.release(checks="  tests: passed\n  phone: not run\n")
        self.check()
        self.commit()
        self.release(checks="  tests: passed\n  phone: failed\n")
        self.clean(base="HEAD")
        self.release(checks="  tests: failed\n  phone: not run\n")
        self.blocked("rewritten (check tests)", base="HEAD")
        self.release(checks="  tests: passed\n  phone: not run\n", version="other")
        self.blocked("rewritten (version)", base="HEAD")
        self.release(checks="  tests: passed\n  phone: not run\n", status="rolled back", body="\n## Why it was rolled back\n\nBroken\n")
        self.clean(base="HEAD")
        self.study(findings=(("failed", "It works"),))
        self.blocked("rewritten (findings)", base="HEAD")
        self.plan()
        self.blocked("went from done to planned", base="HEAD")
        (self.root / f"docs/research/{self.STUDY}.md").unlink()
        self.blocked("was deleted", base="HEAD")

    def test_a_goal_cannot_shrink_unnoticed(self):
        self.add(A, extra="needs-release: yes\ndone-when:\n  - RL_P\n  - RS_S\n")
        self.check()
        self.commit()
        self.add(A, extra="done-when:\n  - RL_P\n")
        self.warned("no longer names done-when RS_S, needs-release", base="HEAD")

    def test_a_failed_check_is_reported_once(self):
        self.add(A)
        self.check()
        self.commit()
        self.release(checks="  tests: failed\n")
        self.warned("a check failed: tests", base="HEAD")
        self.commit()
        self.assertEqual(self.clean(base="HEAD").warnings, [])

    def test_done_lists_what_is_missing(self):
        self.rests(extra="needs-release: yes\ndone-when:\n  - RS_S\n  - RL_P\n  - DL_B\n")
        self.plan()
        missing = tool.done(self.root, A).errors
        self.assertEqual(missing, [f"{A}: in no release yet", f"{self.STUDY}: no result yet", "RL_P: no record", "DL_B: no record"])
        self.assertTrue(any(x.startswith("not finished") and A in x for x in self.check().notes))
        self.study(findings=(("unclear", "It works"),))
        self.add(B, status="proposed")
        self.release(checks="  tests: failed\n  phone: not run\n")
        report = tool.done(self.root, A)
        self.assertEqual(report.errors, [f"{self.SHIP}: check failed: tests", f"{B}: not in force (proposed)"])
        self.assertCountEqual(report.notes, [f"{self.STUDY}: unclear: It works", f"{self.SHIP}: check not run: phone"])
        self.release("RL_P_20260104_002")
        self.add(B)
        report = tool.done(self.root, A)
        self.assertEqual(report.errors, [])
        self.assertIn("nothing is missing", report.notes[-1])

    def test_a_release_without_the_decision_does_not_finish_it(self):
        later = "RL_P_20260104_002"
        for goal in ("needs-release: yes\ndone-when:\n  - RL_P\n", "needs-release: yes\n", "done-when:\n  - RL_P\n"):
            with self.subTest(goal):
                self.add(A, extra=goal)
                self.add(B)
                self.release(checks="  tests: failed\n")
                self.release(later, carries=B)
                self.assertEqual(tool.done(self.root, A).errors, [f"{self.SHIP}: check failed: tests"])
                self.release(later, carries=A)
                self.assertEqual(tool.done(self.root, A).errors, [])
        self.release(carries=B)
        self.release(later, carries=B)
        self.assertEqual(tool.done(self.root, A).errors, [f"RL_P: no release that stands carries {A}"])

    def test_a_study_is_finished_by_a_release_of_what_rests_on_it(self):
        self.study(extra="done-when:\n  - RL_P\n")
        self.rests()
        self.add(B)
        self.release(carries=B)
        self.assertIn(f"carries {A}", tool.done(self.root, self.STUDY).errors[0])
        self.release("RL_P_20260104_002", carries=A)
        self.assertEqual(tool.done(self.root, self.STUDY).errors, [])

    def test_one_verdict_for_each_line(self):
        self.study(findings=(("supported", "It works"), ("failed", "it works.")))
        self.blocked("more than one verdict")
        self.study(findings=(("supported", "It works"), ("unclear", "It works")))
        self.blocked("more than one verdict")

    def test_a_study_cannot_quietly_leave_its_plan(self):
        self.add(A)
        self.plan(expect=("It works", "It lasts"))
        self.check()
        self.commit()
        self.study(expect=(), findings=(("observed", "It works"),))
        self.warned("the plan also expected this. Put it back and give it a verdict: It works; It lasts", base="HEAD")
        self.study(expect=("It works", "It lasts"), findings=(("supported", "It works"), ("failed", "It lasts")))
        self.assertFalse([x for x in self.clean(base="HEAD").warnings if self.STUDY in x])
        path = self.root / f"docs/research/{self.STUDY}.md"
        path.write_text(path.read_text(encoding="utf-8").replace("holds-for: Here", "holds-for: Everywhere"), encoding="utf-8")
        self.warned("holds-for is not what the plan said: Here", base="HEAD")

    def test_a_finished_study_turns_out_to_be_invalid(self):
        why = "\n## Why it is invalid\n\nThe prints were mixed up\n"
        self.study()
        self.rests()
        self.check()
        self.commit()
        self.study(status="invalid", body=why)
        warnings = self.clean(base="HEAD").warnings
        self.assertEqual(warnings, [f"{A}: depends on {self.STUDY}, which is invalid. Review this decision"])
        self.assertEqual(tool.impact(self.root, self.STUDY)[1][0], f"Title of {self.STUDY} ({self.STUDY}, invalid)")
        self.assertIn(f"{self.STUDY}: invalid", tool.done(self.root, self.STUDY).errors)
        self.write("guide.md", f"# Guide\n\n## 9. History\n\n## Now\n\n{self.STUDY}\n")
        self.blocked("study that no longer holds")
        self.write("guide.md", "# Guide\n\n## 9. History\n")
        self.commit()
        self.study()
        self.blocked("went from invalid to done", base="HEAD")
        self.study(self.OTHER, extra=f"supersedes:\n  - {self.STUDY}\n")
        self.study(status=f"superseded by {self.OTHER}", body=why)
        self.rests(on=self.OTHER)
        self.clean(base="HEAD")

    def test_a_study_that_loses_its_link(self):
        third = "RS_T_20260103_003"
        for status in ("done", "planned"):
            with self.subTest(status):
                write = self.study if status == "done" else self.plan
                self.study()
                write(third, extra=f"depends-on:\n  - {self.STUDY}\n")
                self.rests(on=third)
                self.check()
                self.commit()
                self.study(third)
                self.warned(f"{third}: no longer names depends-on {self.STUDY}", base="HEAD")

    def test_done_wants_a_decision_after_a_study(self):
        self.study()
        self.assertIn("no decision in force rests on it", tool.done(self.root, self.STUDY).errors[0])
        self.rests()
        self.assertEqual(tool.done(self.root, self.STUDY).errors, [])

    def test_a_rolled_back_release_does_not_count(self):
        self.add(A, extra="needs-release: yes\n")
        self.release(status="rolled back", body="\n## Why it was rolled back\n\nBroken\n")
        self.assertIn("in no release yet", tool.done(self.root, A).errors[0])

    def test_impact_goes_from_a_study_to_the_newest_release(self):
        self.study()
        self.rests()
        self.release()
        self.release("RL_P_20260104_002")
        _, lines = tool.impact(self.root, self.STUDY)
        self.assertEqual(lines, [f"Title of {self.STUDY} ({self.STUDY})", f"  Title of {A} ({A})", "    Title of RL_P_20260104_002 (RL_P_20260104_002, released)"])
        self.add(A, status=f"superseded by {B}")
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.assertEqual(len(tool.impact(self.root, B)[1]), 1)  # the release carries the old one

    def test_evidence_folder_of_a_study(self):
        self.write(f"docs/evidence/{self.STUDY}/out.txt", "x\n")
        self.study()
        self.blocked("say in the record")
        self.study(evidence=(f"docs/evidence/{self.STUDY}/out.txt",))
        self.clean()


class Guides(Case):
    def test_citations(self):
        self.add(A)
        self.add(B, status="proposed")
        for line, words in ((OLD, "archived"), ("DL_001", "use the full id"), (C, "unknown"), (f"{B}를 따른다", "not in force")):
            with self.subTest(line):
                self.write("guide.md", f"# Guide\n\nSee {line}\n\n## 9. History\n")
                self.blocked(f"guide.md:3: {words}" if words == "use the full id" else words)
        self.write("guide.md", f"# Guide\n\n{A}\n\n## 9. History\n\n{OLD}, DL_001\n\n## 10. Rules\n")
        self.clean()

    def test_a_comment_in_a_code_block_does_not_end_a_history_section(self):
        self.add(A)
        self.write("guide.md", f"# Guide\n\n## 9. History\n\n```bash\n# run it\n```\n\n{OLD}\n")
        self.clean()

    def test_unlisted_guide(self):
        self.add(A)
        self.write("docs/new.md", f"Follow {A}\n")
        self.assertIn("not listed under guides", self.clean().warnings[0])
        (self.root / "docs/new.md").unlink()
        self.write("web/app/AGENTS.md", f"Follow {A}\n")
        self.assertIn("web/app/AGENTS.md: cites a decision but is not listed", self.clean().warnings[0])

    def test_old_ids_anywhere_in_the_repository(self):
        self.add(A, status="deprecated", body="\n## Why it was dropped\n\nReason\n")
        self.add(B, status="proposed")
        self.write("src/post.py", f"# {A}, {B}\n")
        self.write("logs/2025/note.md", f"{OLD}\n")
        self.write("photo.bin", f"\0{A}\n")
        self.warned(f"still cited in logs/2025/note.md ({OLD}), src/post.py ({A}). Update them")
        self.write("docs/decisions/config.yml", CONFIG + "history:\n  - logs/\n")
        self.warned(f"still cited in src/post.py ({A}). Update them")
        self.write(".gitignore", "src/\n")
        self.commit()
        self.assertEqual(self.clean().warnings, [])
        self.write("docs/decisions/config.yml", CONFIG + "history:\n  - lgos\n")
        self.blocked("history names a missing file or folder: lgos")


class History(Case):
    def test_settled_decisions_are_frozen(self):
        self.add(A, rules=("18:30",))
        self.add(B, status="proposed")
        self.clean()
        self.commit()
        self.add(B, rules=("Another idea",))
        self.clean(base="HEAD")
        self.add(A, rules=("18:00",))
        self.blocked("rewritten (rule)", base="HEAD")
        self.add(A, status="proposed", rules=("18:30",))
        self.blocked("turned back into a proposal", base="HEAD")
        self.add(A, rules=("18:30",), body="More\n")
        self.assertIn("only a correction", self.clean(base="HEAD").warnings[0])
        (self.root / f"docs/decisions/{A}.md").unlink()
        self.blocked("was deleted", base="HEAD")

    def test_superseding_is_allowed(self):
        self.add(A)
        self.clean()
        self.commit()
        self.add(A, status=f"superseded by {B}")
        self.add(B, extra=f"supersedes:\n  - {A}\n")
        self.clean(base="HEAD")

    def test_new_rules_are_reported(self):
        self.add(A)
        self.clean()
        self.commit()
        self.assertEqual(self.clean(base="main").warnings, [])
        self.add(B, by="Claude", quote="")
        self.warned(f"{B}: newly in force, settled by Claude and not by the owner", base="main")
        for quote in ("No quote on record\n", 'Owner\'s words: "..." No quote on record\n'):
            self.add(B, quote=quote)
            self.blocked("a new decision needs the owner's own words", base="main")
        self.add(B, quote="No quote on record\n", extra="recorded: 2026-01-02\n")
        self.blocked("a new decision needs the owner's own words", base="main")
        self.add(B, quote="No quote on record\n", extra="recorded: 2026-02-01\n")
        self.warned("without the owner's own words", base="main")
        self.add(B, quote="No quote on record\n", scope="Other", extra=f"recorded: 2026-02-01\nmigrated-from:\n  - {OLD}\n")
        self.assertEqual(self.clean(base="main").warnings, [])
        self.add(B, scope="Other")
        report = self.clean(base="main")
        self.assertEqual(report.warnings, [])
        self.assertIn(f"new in force since main: {B}", report.notes)
        self.add(B, status="proposed", by="Claude", quote="")
        self.assertEqual(self.clean(base="main").warnings, [])

    def test_accepting_a_proposal_counts_as_new(self):
        self.add(A, status="proposed", by="Claude", quote="")
        self.clean()
        self.commit()
        self.add(A, by="Claude", quote="")
        self.warned("not by the owner", base="main")

    def test_dropped_rules_are_reported(self):
        self.add(A)
        self.clean()
        self.commit()
        self.add(A, status="deprecated")
        self.blocked("dropped without a reason", base="main")
        self.add(A, status="deprecated", body="\n## Why it was dropped\n\nReason\n")
        self.assertEqual(self.clean(base="main").warnings,
                         [f"{A}: dropped without a replacement. Make sure the owner decided this"])
        self.add(A, status="rejected", body="\n## Why it was rejected\n\nReason\n")
        self.blocked("cannot become rejected", base="main")

    def test_a_decision_that_lost_its_force_does_not_get_it_back(self):
        dropped, rejected = "\n## Why it was dropped\n\nReason\n", "\n## Why it was rejected\n\nReason\n"
        self.add(A, status="deprecated", body=dropped)
        self.add(B, status="rejected", body=rejected)
        self.add(C, status=f"superseded by {A}")
        self.commit()
        self.add(A, body=dropped)
        self.blocked(f"{A}.md: a decision that was deprecated is in force again", base="main")
        self.add(A, status="deprecated", body=dropped)
        self.add(B, body=rejected)
        self.blocked(f"{B}.md: a decision that was rejected is in force again", base="main")
        self.add(B, status="rejected", body=rejected)
        self.add(C)
        self.blocked(f"{C}.md: a decision that was superseded by {A} is in force again", base="main")

    def test_a_status_that_was_never_valid_may_be_corrected(self):
        self.write(f"docs/decisions/{A}.md", record(A, status="active"))
        self.commit()
        self.add(A)
        self.clean(base="main")

    def test_hidden_and_moved_rules_are_reported(self):
        self.write("docs/decisions/config.yml", CONFIG.replace("  - Work\n", "  - Work\n  - Play\n"))
        self.write("lint.py", "")
        self.add(A)
        self.clean()
        self.commit()
        self.add(A, extra="enforced-by: lint.py\n")
        self.warned(f"{A}: its rules are not on the rules pages because lint.py checks them", base="main")
        self.write(f"docs/decisions/{A}.md", record(A).replace("area: Work", "area: Play"))
        report = self.clean(base="main")
        self.assertIn(f"moved to another area since main: {A} (Work > Play)", report.notes)

    def test_a_new_decision_checked_by_a_tool_is_reported(self):
        self.write("lint.py", "")
        self.commit()
        self.add(A, extra="enforced-by: lint.py\n")
        self.warned(f"{A}: its rules are not on the rules pages because lint.py checks them", base="main")

    def test_a_decision_from_before_inactive_existed(self):
        self.write(f"docs/decisions/{A}.md", record(A, status=f"superseded by {B}"))
        self.write(f"docs/decisions/{B}.md", record(B, extra=f"supersedes:\n  - {A}\n"))
        self.commit()
        tool.build(self.root)
        self.assertEqual(self.clean(base="main", build=False).warnings, [])
        (self.root / f"docs/decisions/inactive/{A}.md").unlink()
        self.blocked(f"{A}.md: a settled decision was deleted", base="main")

    def test_branch_is_compared_with_where_it_started(self):
        self.add(A)
        self.clean()
        self.commit()
        self.git("checkout", "-qb", "topic")
        self.git("checkout", "-q", "main")
        self.add(B)
        self.clean()
        self.commit()
        self.git("checkout", "-q", "topic")
        self.clean(base="main")
        self.add(A, rules=("Rewritten",))
        self.blocked("rewritten (rule)", base="main")

    def test_plain_check_says_what_it_did_not_do(self):
        self.add(A)
        self.assertIn("not compared", " ".join(self.clean().notes))

    def test_unknown_base(self):
        self.commit()
        self.blocked("cannot read the base commit", base="nope")


class ThisRepository(unittest.TestCase):
    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "tabulex.py"), *args], capture_output=True, text=True, encoding="utf-8")

    def test_example_is_clean_and_check_writes_nothing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "example"
            shutil.copytree(ROOT / "example", root)
            before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
            result = self.run_tool("check", "--root", str(root))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("0 blocked, 1 warnings", result.stdout)
            self.assertIn("Ask whether it still holds", result.stdout)  # the dates in the example stay as they are
            self.assertEqual(before, {p: p.read_bytes() for p in root.rglob("*") if p.is_file()})

    def test_impact_as_the_readme_shows(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        key, shown = re.search(r"^\$ python3 scripts/tabulex\.py impact (\S+)\n(.*?)```", text, re.M | re.S).groups()
        result = self.run_tool("impact", key, "--root", str(ROOT / "example"))
        self.assertEqual((result.returncode, result.stdout), (0, shown))
        self.assertEqual(self.run_tool("impact").returncode, 2)
        self.assertEqual(self.run_tool("check", key).returncode, 2)

    def new_repository(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name).resolve() / "my-project"
        root.mkdir()
        subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
        return root

    def files(self, root):
        return {x.relative_to(root).as_posix(): x.read_bytes() for x in root.rglob("*") if x.is_file() and ".git" not in x.relative_to(root).parts}

    def test_init_works_as_the_readme_says(self):
        for lang, unsure, sure, quote in (("en", "State: not confirmed\n", STATE, None),
                                          ("ko", "상태: 확인 필요\n", f"상태: 진행 중 ({TODAY} 확인)\n", '확정 원문: "그렇게 하자"')):
            with self.subTest(lang):
                root = self.new_repository()
                result = self.run_tool("init", "--lang", lang, "--root", str(root))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((root / "AGENTS.md").read_text(encoding="utf-8").startswith("# my-project\n\n"))
                self.assertEqual((root / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n@docs/STATUS.md\n@docs/decisions/CURRENT.md\n")
                self.assertTrue((root / ".github/workflows/decisions.yml").exists())
                copy = [sys.executable, str(root / "scripts/tabulex.py")]
                result = subprocess.run([*copy, "check", "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
                self.assertIn("0 blocked, 1 warnings", result.stdout)  # the owner has not confirmed the state
                page = root / "docs/STATUS.md"
                self.assertIn(f"\n{unsure}", page.read_text(encoding="utf-8"))
                page.write_text(page.read_text(encoding="utf-8").replace(unsure, sure), encoding="utf-8")
                sample = re.search(r"```markdown\n(---\n.*?)```", (root / "docs/decisions/README.md").read_text(encoding="utf-8"), re.S)[1]
                if quote:
                    sample = sample.replace("status: proposed", "status: accepted").replace('확정 원문: "..."', quote)
                    settings = root / "docs/decisions/config.yml"
                    area = re.search(r"^area: (.+)$", sample, re.M)[1]
                    self.assertIn(f"  - {area}\n", settings.read_text(encoding="utf-8"))
                key = re.search(r"^id: (\S+)", sample, re.M)[1]
                (root / f"docs/decisions/{key}.md").write_text(sample, encoding="utf-8")
                for command in ("build", "check"):
                    result = self.run_tool(command, "--root", str(root))
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("1 decisions in force, 0 without" if quote else f"waiting for a decision: {key}", result.stdout)
                self.assertIn("0 warnings", result.stdout)

    def test_init_keeps_what_is_there(self):
        root = self.new_repository()
        (root / "AGENTS.md").write_bytes(b"# Mine\r\n\r\nKeep this")
        (root / "CLAUDE.md").write_text("Mine\n@AGENTS.md\n", encoding="utf-8")
        (root / "README.md").write_text("Mine\n", encoding="utf-8")
        self.assertEqual(self.run_tool("init", "--root", str(root)).returncode, 0)
        after = self.files(root)
        self.assertTrue(after["AGENTS.md"].startswith(b"# Mine\r\n\r\nKeep this\n\n## Status and rules\n\nBefore you start"))
        self.assertEqual(after["CLAUDE.md"], b"Mine\n@AGENTS.md\n\n@docs/STATUS.md\n@docs/decisions/CURRENT.md\n")
        self.assertEqual(after["README.md"], b"Mine\n")
        again = self.run_tool("init", "--root", str(root))
        self.assertEqual(again.returncode, 1)
        self.assertIn("already set up", again.stderr)
        self.assertEqual(self.files(root), after)

    @unittest.skipIf(os.name == "nt", "needs symbolic links")
    def test_init_when_claude_md_is_a_link(self):
        root = self.new_repository()
        (root / "AGENTS.md").write_text("Mine\n", encoding="utf-8")
        (root / "CLAUDE.md").symlink_to("AGENTS.md")
        self.assertEqual(self.run_tool("init", "--root", str(root)).returncode, 0)
        self.assertTrue((root / "CLAUDE.md").is_symlink())
        self.assertNotIn("@AGENTS.md", (root / "AGENTS.md").read_text(encoding="utf-8"))

    def test_init_stops_before_it_writes(self):
        for name, text in (("docs/STATUS.md", "Mine\n"), ("scripts/tabulex.py", "Mine\n"), ("docs/decisions/0001-old.md", "Mine\n")):
            with self.subTest(name):
                root = self.new_repository()
                (root / name).parent.mkdir(parents=True)
                (root / name).write_text(text, encoding="utf-8")
                before = self.files(root)
                result = self.run_tool("init", "--root", str(root))
                self.assertEqual(result.returncode, 1)
                self.assertIn("Nothing was changed", result.stderr)
                self.assertEqual(self.files(root), before)

    def test_init_in_the_wrong_place(self):
        root = self.new_repository()
        (root / "sub").mkdir()
        self.assertIn("top folder", self.run_tool("init", "--root", str(root / "sub")).stderr)
        self.assertIn("copy of Tabulex itself", self.run_tool("init", "--root", str(ROOT)).stderr)
        with tempfile.TemporaryDirectory() as temp:
            self.assertIn("not a Git repository", self.run_tool("init", "--root", temp).stderr)
            alone = Path(temp) / "tabulex.py"
            shutil.copy(ROOT / "tabulex.py", alone)
            result = subprocess.run([sys.executable, str(alone), "init", "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
            self.assertIn("git clone", result.stderr)
        self.assertEqual(self.files(root), {})

    def test_the_example_starts_like_the_template(self):
        title, text = (ROOT / "example/AGENTS.md").read_text(encoding="utf-8").split("\n\n", 1)
        self.assertEqual(text, (ROOT / "template/AGENTS.md").read_text(encoding="utf-8"))
        self.assertEqual((ROOT / "example/CLAUDE.md").read_bytes(), (ROOT / "template/CLAUDE.md").read_bytes())

    def test_samples_in_the_documents_are_valid(self):
        for name in ("README.md", "template/docs/decisions/README.md", "template-ko/docs/decisions/README.md"):
            with self.subTest(name):
                text = (ROOT / name).read_text(encoding="utf-8")
                meta, body = tool.parse(re.search(r"```markdown\n(---\n.*?)```", text, re.S)[1])
                self.assertEqual(tool.field_errors(meta, body, meta["id"], [meta["area"]], meta["decision-makers"]), [])

    def test_the_extended_guide_as_written(self):
        for lang, name in (("en", "EXTENDED.md"), ("ko", "EXTENDED.ko.md")):
            with self.subTest(lang):
                root = self.new_repository()
                (root / "AGENTS.md").write_text("Mine\n", encoding="utf-8")
                if lang == "en":  # both ways: at once, and later
                    self.run_tool("init", "--lang", lang, "--root", str(root))
                    before = self.files(root)
                result = self.run_tool("init", "--extended", "--lang", lang, "--root", str(root))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                after = self.files(root)
                if lang == "en":
                    changed = sorted(x for x in after if after[x] != before.get(x))
                    self.assertEqual(changed, ["AGENTS.md", "docs/decisions/EXTENDED.md", "docs/decisions/config.yml"])
                    self.assertTrue(all(after[x].startswith(before.get(x, b"")) for x in changed))
                self.assertIn("already on", self.run_tool("init", "--extended", "--root", str(root)).stderr)
                self.assertEqual(self.files(root), after)
                self.assertEqual(self.run_tool("check", "--root", str(root)).returncode, 0)
                text = (ROOT / "template-extended" / name).read_text(encoding="utf-8")
                samples = re.findall(r"```markdown\n(---\n.*?)```", text, re.S)
                self.assertEqual(len(samples), 3)
                for sample in samples:
                    key = re.search(r"^id: (\S+)", sample, re.M)[1]
                    folder = {"DL": "docs/decisions", "RS": "docs/research", "RL": "docs/releases"}[key[:2]]
                    (root / folder).mkdir(exist_ok=True)
                    (root / folder / f"{key}.md").write_text(sample, encoding="utf-8")
                self.run_tool("build", "--root", str(root))
                result = self.run_tool("check", "--root", str(root))
                self.assertEqual(result.returncode, 0, result.stdout)
                shown = re.findall(r"^\$ python3 scripts/tabulex\.py (\w+) (\S+)\n(.*?)```", text, re.M | re.S)
                self.assertEqual([x[0] for x in shown], ["done", "impact"])
                for command, key, output in shown:
                    self.assertEqual(self.run_tool(command, key, "--root", str(root)).stdout.lstrip("\n"), output)

    def test_both_languages_have_the_same_shape(self):
        for pair in (("RULES.md", "RULES.ko.md"), ("template-extended/EXTENDED.md", "template-extended/EXTENDED.ko.md"), *((f"template/{x}", f"template-ko/{x}") for x in ("AGENTS.md", "docs/STATUS.md", "docs/decisions/README.md"))):
            with self.subTest(pair):
                shape = [re.findall(r"^ *(#+|\d+\.|\||-|```)(?= |\w|$)", (ROOT / x).read_text(encoding="utf-8"), re.M) for x in pair]
                self.assertEqual(*shape)

    def test_the_state_samples_are_understood(self):
        for name in ("RULES.md", "RULES.ko.md", "README.md", "template/docs/STATUS.md", "template-ko/docs/STATUS.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            samples = re.findall(r"^ *((?:State|상태): .*)$", text, re.M)
            self.assertTrue(samples, name)
            for line in samples:
                self.assertTrue(tool.STATE.match(line), f"{name}: {line}")

    def test_links_between_files(self):
        for path in [*ROOT.glob("*.md"), *ROOT.glob("template-extended/*.md"), *(x for name in ("example", "template", "template-ko") for x in (ROOT / name).rglob("*.md"))]:
            for link, title in re.findall(r"\]\((?!https?:)([^)#]*)#?([^)]*)\)", path.read_text(encoding="utf-8")):
                if link == "README.md" and path.parent.name == "template-extended":
                    link = "../template/docs/decisions/README.md"
                if link == "CURRENT.md" and path.relative_to(ROOT).parts[0].startswith("template"):
                    continue  # generated
                target = path.parent / link if link else path
                self.assertTrue(target.exists(), f"{path.name}: {link}")
                if title:
                    titles = re.findall(r"^#+ (.+)$", target.read_text(encoding="utf-8"), re.M)
                    self.assertIn(title, [re.sub(r"[^\w\- ]", "", x.lower()).replace(" ", "-") for x in titles], f"{path.name}: {link}")


if __name__ == "__main__":
    unittest.main()
