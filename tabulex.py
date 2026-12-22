#!/usr/bin/env python3
# Copyright (c) 2026 juhyeonglee0409. MIT License: https://github.com/juhyeonglee0409/Tabulex/blob/main/LICENSE
"""Tabulex: check decision records and generate docs/decisions/CURRENT.md.

  python3 tabulex.py build              regenerate CURRENT.md
  python3 tabulex.py check              check format, links and CURRENT.md; never edits a file
  python3 tabulex.py check --base REF   also check that decisions accepted at REF were not rewritten

Run it from the root of your repository, or pass --root. It needs Python 3.9+ and PyYAML.
Exit code: 1 if something is blocked, 0 if there are only warnings.
The rules are in RULES.md at https://github.com/juhyeonglee0409/Tabulex
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

VERSION = "1.0.0"
FOLDER = "docs/decisions"
ID = re.compile(r"DL_[A-Z0-9_]+?_(\d{8})_\d{3}[A-Z]?(?![A-Za-z0-9])")
SHORT_ID = re.compile(r"(?<![A-Za-z0-9_])DL_\d+[A-Z]?(?![A-Za-z0-9_])")
SUPERSEDED = re.compile(r"superseded by (DL_\w+(?:, DL_\w+)*)")
STATUSES = ("proposed", "accepted", "rejected", "deprecated")
REQUIRED = ("id", "status", "date", "decision-makers", "area", "scope", "rule")
LISTS = ("rule", "supersedes", "depends-on", "migrated-from", "pending-updates")
OPTIONAL = ("recorded", "proposed-by", "review-when") + LISTS[1:]
FROZEN = ("date", "decision-makers", "scope", "rule", "supersedes", "migrated-from")
CONTEXT = "## Context and Problem Statement"
CARRY_OVER = "(?:carry-over|항목별 처리)"
NO_QUOTE = re.compile(r"no quote on record|원문 없음", re.I)
NOT_RECORDS = ("CURRENT.md", "README.md")

TEXT = {
    "en": {
        "title": "Current rules",
        "intro": ("This file is generated. Do not edit it. See [README.md](README.md) for how to change a rule.",
                  "The rules here, and the documents they point to, are in force now. "
                  "Open a decision file only to see the reason or to propose a change."),
        "scope": "Applies to", "source": "Source", "review": "Review when",
    },
    "ko": {
        "title": "현재 규칙",
        "intro": ("자동 생성 파일이다. 직접 고치지 않는다. 고치는 방법은 [README.md](README.md)에 있다.",
                  "여기 있는 규칙과 여기서 가리키는 문서가 지금 유효하다. "
                  "이유가 필요하거나 규칙을 바꾸자고 할 때만 결정 파일을 연다."),
        "scope": "적용 범위", "source": "근거", "review": "다시 볼 때",
    },
}


class Loader(yaml.BaseLoader):
    """Read every value as text (YAML would turn 18:00 into 1080) and reject duplicate keys."""

    def construct_mapping(self, node, deep=False):
        keys = [k.value for k, _ in node.value]
        for key in keys:
            if keys.count(key) > 1:
                raise yaml.YAMLError(f"duplicate field: {key}")
        return super().construct_mapping(node, deep)


@dataclass
class Decision:
    meta: dict
    body: str

    @property
    def id(self):
        return self.meta["id"]

    @property
    def status(self):
        return self.meta["status"]

    @property
    def successors(self):
        found = SUPERSEDED.fullmatch(self.status)
        return found[1].split(", ") if found else []

    @property
    def title(self):
        return re.search(r"^# (\S.*)$", self.body, re.M)[1].strip()

    def get(self, name):
        return self.meta.get(name) or []


@dataclass
class Report:
    errors: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    notes: list = field(default_factory=list)


def read(path):
    return path.read_text(encoding="utf-8")


def load_config(root):
    path = root / FOLDER / "config.yml"
    if not path.exists():
        raise SystemExit(f"tabulex: {path} not found. Run from the repository root or pass --root.")
    try:
        config = yaml.load(read(path), Loader) or {}
    except yaml.YAMLError as error:
        raise SystemExit(f"tabulex: cannot read {path}: {error}")
    known = {"language": str, "archive": str, "areas": list, "guides": list, "history-sections": dict}
    problems = [f"unknown setting: {x}" for x in config if x not in known]
    problems += [f"{k} must be a {t.__name__}" for k, t in known.items() if config.get(k) and not isinstance(config[k], t)]
    if not config.get("areas"):
        problems.append("areas is required")
    if (config.get("language") or "en") not in TEXT:
        problems.append(f"language must be one of: {', '.join(TEXT)}")
    if problems:
        raise SystemExit(f"tabulex: {path}: " + "; ".join(problems))
    return config


def parse(text):
    if not text.startswith("---\n") or "\n---\n" not in text:
        raise ValueError("no front matter between --- lines at the top")
    head, body = text[4:].split("\n---\n", 1)
    meta = yaml.load(head, Loader)
    if not isinstance(meta, dict):
        raise ValueError("cannot read the front matter")
    return meta, body


def is_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def field_errors(meta, body, stem, areas):
    out = [f"missing field: {x}" for x in REQUIRED if not meta.get(x)]
    out += [f"unknown field: {x}" for x in meta if x not in REQUIRED + OPTIONAL]
    for name, value in meta.items():
        if name in LISTS:
            if not isinstance(value, list) or not value or not all(isinstance(x, str) and x.strip() for x in value):
                out.append(f"{name} must be a non-empty list of text")
            elif len(set(value)) != len(value):
                out.append(f"{name} lists the same value twice")
        elif not isinstance(value, str):
            out.append(f"{name} must be text")
    if out:
        return out
    found = ID.fullmatch(meta["id"])
    if not found:
        out.append("id must look like DL_TOPIC_YYYYMMDD_001")
    elif found[1] != meta["date"].replace("-", ""):
        out.append(f"the date in the id is not the decision date {meta['date']}")
    if meta["id"] != stem:
        out.append(f"file name and id differ: {meta['id']}")
    if meta["status"] not in STATUSES and not SUPERSEDED.fullmatch(meta["status"]):
        out.append(f"unknown status: {meta['status']}")
    bad_dates = [x for x in ("date", "recorded") if x in meta and not is_date(meta[x])]
    out += [f"{x} must be YYYY-MM-DD" for x in bad_dates]
    if not bad_dates and meta.get("recorded", meta["date"]) < meta["date"]:
        out.append("recorded is earlier than date")
    if meta["area"] not in areas:
        out.append(f"area is not in config.yml: {meta['area']}")
    if "migrated-from" in meta and "recorded" not in meta:
        out.append("a migrated decision needs recorded")
    if not re.search(r"^# \S", body, re.M):
        out.append("no title")
    context = re.search(rf"^{re.escape(CONTEXT)}\n(.*?)(?=^## |\Z)", body, re.M | re.S)
    if not context or not context[1].strip():
        out.append(f"no reason under '{CONTEXT}'")
    if re.search(r"^##+ (Exceptions?|예외( ?(사항|조건))?)\s*$", body, re.M | re.I):
        out.append("exceptions belong in rule, not in the body")
    return out


def load(root, report):
    config, decisions = load_config(root), {}
    for path in sorted((root / FOLDER).glob("*.md")):
        if path.name in NOT_RECORDS:
            continue
        try:
            meta, body = parse(read(path))
            problems = field_errors(meta, body, path.stem, config["areas"])
        except (ValueError, yaml.YAMLError) as error:
            problems = [str(error)]
        if problems:
            report.errors += [f"{path.name}: {x}" for x in problems]
        else:
            decisions[meta["id"]] = Decision(meta, body)
    return config, decisions


def archived_ids(root, config, report):
    if not config.get("archive"):
        return []
    path = root / config["archive"]
    if not path.exists():
        report.errors.append(f"config.yml: archive not found: {config['archive']}")
        return []
    return re.findall(r"^## (DL_\w+)", read(path), re.M)


def carried(new, old):
    """Number of rows in the new decision's '## <old ID> carry-over' table."""
    section = re.search(rf"^## {re.escape(old.id)} {CARRY_OVER}\s*\n(.*?)(?=^## |\Z)", new.body, re.M | re.S)
    rows = [x for x in section[1].splitlines() if x.startswith("|")] if section else []
    return max(0, len(rows) - 2)


def missing_paths(root, rules):
    """Files named in backticks, such as `docs/guide.md`, that do not exist in this repository."""
    for path in re.findall(r"`([^`\s]+/[^`\s]*\.\w+)`", "\n".join(rules)):
        elsewhere = path.startswith(("..", "~", "/")) or "://" in path or re.search(r"[*<>{}$]", path)
        if not elsewhere and not (root / path).exists():
            yield path


def check_links(root, decisions, archive, report):
    err, warn = report.errors.append, report.warnings.append
    for key, d in decisions.items():
        if key in archive:
            err(f"{key}: this id is already used in the archive")
        for name in ("supersedes", "depends-on"):
            for ref in d.get(name):
                if ref not in decisions:
                    err(f"{key}: {name} names an unknown decision: {ref}")
        for ref in d.get("migrated-from"):
            if ref not in archive:
                err(f"{key}: migrated-from names a decision that is not in the archive: {ref}")
        for ref in d.successors:
            new = decisions.get(ref)
            if not new:
                err(f"{key}: superseded by an unknown decision: {ref}")
            elif new.status in ("proposed", "rejected"):
                err(f"{key}: superseded by {ref}, which is not accepted. The old decision stays in force until it is")
            elif key not in new.get("supersedes"):
                err(f"{key}: {ref} does not list this decision under supersedes")
        if d.status == "accepted" or d.successors:
            for ref in d.get("supersedes"):
                if ref in decisions and key not in decisions[ref].successors:
                    err(f"{key}: the status of {ref} must be 'superseded by {key}'")
        rules = len(d.get("rule"))
        news = [decisions[x] for x in d.successors if x in decisions]
        if news and rules > 1 and max(carried(x, d) for x in news) < rules:
            err(f"{key}: had {rules} rules, but no successor has a '## {key} carry-over' table that covers them all")
        if d.status == "accepted":
            for path in missing_paths(root, d.get("rule")):
                err(f"{key}: rule points to a missing file: {path}")
            for ref in d.get("depends-on"):
                if ref in decisions and decisions[ref].status != "accepted":
                    warn(f"{key}: depends on {ref}, which is not in force. Review this decision")
            for item in d.get("pending-updates"):
                warn(f"{key}: still to update: {item}")
            when = d.meta.get("review-when", "")
            if is_date(when) and when <= date.today().isoformat():
                warn(f"{key}: review date reached: {when}")
    for name in ("supersedes", "depends-on"):
        check_cycle(name, decisions, report)


def check_cycle(name, decisions, report):
    done, trail = set(), []

    def walk(key):
        if key in trail:
            report.errors.append(f"{name} forms a cycle: {' > '.join(trail[trail.index(key):] + [key])}")
            return
        if key in done or key not in decisions:
            return
        trail.append(key)
        for ref in decisions[key].get(name):
            walk(ref)
        trail.pop()
        done.add(key)

    for key in decisions:
        walk(key)


def rule_lines(text, history):
    """Yield (number, line), leaving out sections whose '#' or '##' heading starts with a history title."""
    skip = fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and re.match(r"##? ", line):
            skip = any(line.lstrip("# ").startswith(x) for x in history)
        if not skip:
            yield number, line


def check_guides(root, config, decisions, archive, report):
    guides, history = config.get("guides") or [], config.get("history-sections") or {}
    for name in guides:
        path = root / name
        if not path.exists():
            report.errors.append(f"config.yml: guide not found: {name}")
            continue
        text = read(path)
        for title in history.get(name, []):
            if not re.search(rf"^##? {re.escape(title)}", text, re.M):
                report.errors.append(f"config.yml: {name} has no history section '{title}'")
        for number, line in rule_lines(text, history.get(name, [])):
            for ref in (x[0] for x in ID.finditer(line)):
                where = f"{name}:{number}"
                if ref in archive:
                    report.errors.append(f"{where}: cites an archived decision: {ref}")
                elif ref not in decisions:
                    report.errors.append(f"{where}: cites an unknown decision: {ref}")
                elif decisions[ref].status != "accepted":
                    report.errors.append(f"{where}: cites a decision that is not in force: {ref} ({decisions[ref].status})")
            for ref in SHORT_ID.findall(line):
                report.errors.append(f"{name}:{number}: use the full id instead of {ref}")
    for path in sorted(root.glob("docs/*.md")) + sorted(root.glob("*.md")):
        name = path.relative_to(root).as_posix()
        if name not in guides and any(x[0] in decisions for x in ID.finditer(read(path))):
            report.warnings.append(f"{name}: cites a decision but is not listed under guides in config.yml")


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8")


def check_frozen(root, base, decisions, report):
    """Check that decisions already settled at base were not rewritten or deleted."""
    listing = git(root, "ls-tree", "--name-only", base, f"{FOLDER}/")
    if listing.returncode:
        report.errors.append(f"cannot read the base commit: {base}")
        return
    for name in listing.stdout.split():
        path = Path(name)
        if path.suffix != ".md" or path.name in NOT_RECORDS:
            continue
        try:
            old, body = parse(git(root, "show", f"{base}:./{name}").stdout)
        except (ValueError, yaml.YAMLError):
            continue
        if old.get("status") == "proposed":
            continue
        if not (root / name).exists():
            report.errors.append(f"{path.name}: a settled decision was deleted")
        elif path.stem in decisions:
            new = decisions[path.stem]
            changed = [x for x in FROZEN if old.get(x) != new.meta.get(x)]
            if changed:
                report.errors.append(f"{path.name}: a settled decision was rewritten ({', '.join(changed)}). Supersede it instead")
            if new.status == "proposed":
                report.errors.append(f"{path.name}: a settled decision was turned back into a proposal")
            if body.strip() != new.body.strip():
                report.warnings.append(f"{path.name}: the body of a settled decision changed. Make sure it is only a correction")


def render(config, decisions):
    text = TEXT[config.get("language") or "en"]
    out = [f"# {text['title']}", "", *(f"> {x}" for x in text["intro"]), ""]
    for area in config["areas"]:
        rows = [d for d in decisions.values() if d.meta["area"] == area and d.status == "accepted"]
        if not rows:
            continue
        out += [f"## {area}", ""]
        for d in sorted(rows, key=lambda x: (x.id.rsplit("_", 1)[1], x.id)):
            out += [f"### {d.title}", "", f"{text['scope']}: {d.meta['scope']}", ""]
            out += [f"- {' '.join(x.split())}" for x in d.get("rule")]
            tail = f"{text['source']}: [{d.id}]({d.id}.md)"
            if d.meta.get("review-when"):
                tail += f"<br>{text['review']}: {d.meta['review-when']}"
            out += ["", tail, ""]
    return "\n".join(out).rstrip() + "\n"


def build(root):
    report = Report()
    config, decisions = load(root, report)
    if not report.errors:
        (root / FOLDER / "CURRENT.md").write_text(render(config, decisions), encoding="utf-8")
        report.notes.append(f"CURRENT.md written from {len(decisions)} decisions")
    return report


def check(root, base=None):
    report = Report()
    config, decisions = load(root, report)
    archive = archived_ids(root, config, report)
    check_links(root, decisions, archive, report)
    check_guides(root, config, decisions, archive, report)
    if base:
        check_frozen(root, base, decisions, report)
    current = root / FOLDER / "CURRENT.md"
    if not current.exists() or read(current) != render(config, decisions):
        report.errors.append("CURRENT.md does not match the decision files. Run build")
    waiting = [d.id for d in decisions.values() if d.status == "proposed"]
    if waiting:
        report.notes.append("waiting for a decision: " + ", ".join(waiting))
    active = [d for d in decisions.values() if d.status == "accepted"]
    unquoted = sum(bool(NO_QUOTE.search(d.body)) for d in active)
    report.notes.append(f"{len(active)} decisions in force, {unquoted} without the owner's own words")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("build", "check"))
    parser.add_argument("--base", help="commit to compare with")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root (default: current folder)")
    parser.add_argument("--version", action="version", version=f"tabulex {VERSION}")
    args = parser.parse_args()
    report = build(args.root) if args.command == "build" else check(args.root, args.base)
    for label, items in (("BLOCK", report.errors), ("WARN", report.warnings), ("NOTE", report.notes)):
        for item in items:
            print(f"{label:5}  {item}")
    print(f"{args.command}: {len(report.errors)} blocked, {len(report.warnings)} warnings")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
