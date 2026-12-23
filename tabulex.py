#!/usr/bin/env python3
# Copyright (c) 2026 juhyeonglee0409. MIT License: https://github.com/juhyeonglee0409/Tabulex/blob/main/LICENSE
"""Tabulex: check decision records and generate docs/decisions/CURRENT.md.

  python3 tabulex.py init --lang en      set up a repository; needs the template folders next to this file
  python3 tabulex.py build               regenerate CURRENT.md, and keep decisions that are not in force in inactive/
  python3 tabulex.py check               check format, links and CURRENT.md; never edits a file
  python3 tabulex.py check --base main   also compare with main: rules added, dropped or rewritten since
  python3 tabulex.py impact <ID>         list the decisions that rest on this one, to review them if it changes
  python3 tabulex.py init --extended     add studies and releases, also to a repository that is already set up
  python3 tabulex.py done <ID>           with the extended form: list what is still missing before this is finished

Run it from the root of your repository, or pass --root. It needs Git, Python 3.9+ and PyYAML.
Exit code: 1 if something is blocked, 0 if there are only warnings.
The rules are in RULES.md at https://github.com/juhyeonglee0409/Tabulex
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("tabulex: PyYAML is missing. Install it: python3 -m pip install PyYAML")

VERSION = "1.7.3"
HOME = "https://github.com/juhyeonglee0409/Tabulex"
FOLDER = "docs/decisions"
INACTIVE = "docs/decisions/inactive"  # proposals and decisions that lost their force
EVIDENCE = "docs/evidence"  # raw output that a decision rests on, in one folder per decision
ID = re.compile(r"DL_[A-Z0-9_]+?_(\d{8})_\d{3}[A-Z]?(?![A-Za-z0-9])")
SHORT_ID = re.compile(r"(?<![A-Za-z0-9_])DL_\d+[A-Z]?(?![A-Za-z0-9_])")
SUPERSEDED = re.compile(r"superseded by ((?:DL|RS)_\w+(?:, (?:DL|RS)_\w+)*)")
STATUSES = ("proposed", "accepted", "rejected", "deprecated")
REQUIRED = ("id", "status", "date", "decision-makers", "area", "scope", "rule")
LISTS = ("rule", "supersedes", "depends-on", "migrated-from", "pending-updates")
OPTIONAL = ("recorded", "proposed-by", "review-when", "enforced-by") + LISTS[1:]
FROZEN = ("date", "decision-makers", "scope", "rule", "supersedes", "migrated-from")

# The extended form, on with 'extended: true' in config.yml: studies (RS) and releases (RL)
STUDIES = "docs/research"
RELEASES = "docs/releases"
ANY_ID = re.compile(ID.pattern.replace("DL_", "(?:DL|RS|RL)_", 1))
TOPIC = re.compile(r"(?:DL|RS|RL)_[A-Z0-9_]*[A-Z0-9]")
GOAL_FIELDS = ("needs-release", "done-when")  # extra fields for a decision
STUDY_FIELDS = ("id", "status", "date", "by", "holds-for")
STUDY_OPTIONAL = ("expect", "findings", "evidence", "depends-on", "supersedes", "done-when")
RELEASE_FIELDS = ("id", "status", "date", "by", "version", "where", "carries-out", "checks")
RELEASE_OPTIONAL = ("evidence",)
VERDICTS = ("supported", "failed", "unclear", "invalid", "not measured", "observed")
CHECKED = ("passed", "failed", "not run", "not recorded")
OPEN_CHECKS = CHECKED[2:]
LIVE = ("accepted", "proposed", "planned", "done", "released")

CONTEXT = "## Context and Problem Statement"
CARRY_OVER = "(?:carry-over|항목별 처리)"
# The words stand on the same line, or further down after ">" or a quotation mark.
QUOTE = re.compile(r"""(?:owner['’]s words|확정 원문)[^\n:]*:(?:[ \t]*|\s*(?=>|[-*_\d. ]*["'“‘「«]))(\S.*?)(?=\n\s*\n|\Z)""", re.I | re.S)
NO_QUOTE = re.compile(r"no quote on record|원문 없음", re.I)
COMMENT = re.compile(r"<!--.*?-->", re.S)  # a reader does not see it, so it proves nothing
PLACEHOLDER = re.compile(r"(?:tbd|todo|fixme|미정|작성 예정)(?:\s*[:(].*)?", re.I | re.S)
NOT_UTF8 = "not saved as UTF-8. Open it, check that the text is readable and save it as UTF-8"
DROPPED = re.compile(r"^## (?:Why it (?:was (?:dropped|rejected|stopped|rolled back)|is invalid)|(?:폐기|거절|중단|되돌린|무효) 이유)[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)
RULED_OUT = re.compile(r"^## (?:Ruled out|안 쓴 방법)[ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)
NOT_RECORDS = ("CURRENT.md", "README.md", "EXTENDED.md")
SIGNPOSTS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md")
PAGE_LIMIT = 4_000  # characters in the status page and in each generated page
STALE_DAYS = 7
STATE_DAYS = 30  # after this, ask the owner again whether the project is still running
STATES = {"진행 중": "active", "천천히": "slow", "중단": "stopped", "확인 필요": "not confirmed"}
STATE = re.compile(rf"^(?:State|상태): *({'|'.join((*STATES, *STATES.values()))})\b(?: *\(([^)\n]*)\))?", re.M)
OPEN_WORK = re.compile(r"^## (Now|Next|지금 하는 일|다음 (?:할 )?일)[ \t]*$", re.M)

TEXT = {
    "en": {
        "title": "Current rules", "entry": "Status and rules",
        "intro": ("This file is generated. Do not edit it. See [README.md](README.md) for how to change a rule.",
                  "The rules here, and the documents they point to, are in force now. "
                  "Open a decision file only to see the reason or to propose a change."),
        "area-intro": "In force together with the rules in [CURRENT.md](../CURRENT.md).",
        "others": ("Other areas", "Before you start, read the page of every area your task touches."),
        "scope": "Applies to", "source": "Source", "review": "Review when", "owner": "Owner", "settled": "Settled by",
        "enforced": "Checked by a tool, so not repeated here",
        "extended": ("# Studies and releases. See EXTENDED.md",
                     "To record a study or a release, or before you say that something is finished or live, follow `docs/decisions/EXTENDED.md`."),
        "state": ("'State: active (confirmed YYYY-MM-DD)', with slow or stopped in place of active if the owner says so. "
                  "If you cannot ask now, write 'State: not confirmed'"),
    },
    "ko": {
        "title": "현재 규칙", "entry": "현황과 규칙",
        "intro": ("자동 생성 파일이다. 직접 고치지 않는다. 고치는 방법은 [README.md](README.md)에 있다.",
                  "여기 있는 규칙과 여기서 가리키는 문서가 지금 유효하다. "
                  "이유가 필요하거나 규칙을 바꾸자고 할 때만 결정 파일을 연다."),
        "area-intro": "[CURRENT.md](../CURRENT.md)의 규칙과 함께 유효하다.",
        "others": ("다른 분야", "작업과 관련된 분야의 파일을 모두 읽고 시작한다."),
        "scope": "적용 범위", "source": "근거", "review": "다시 볼 때", "owner": "사용자", "settled": "정한 사람",
        "enforced": "도구가 검사하므로 여기에 풀어 적지 않는다",
        "extended": ("# 연구와 배포 기록. EXTENDED.md에 설명이 있다",
                     "연구나 배포를 기록할 때, 또는 무언가가 끝났거나 반영됐다고 말하기 전에 `docs/decisions/EXTENDED.md`를 따른다."),
        "state": ("'상태: 진행 중 (YYYY-MM-DD 확인)', with 천천히 or 중단 in place of 진행 중 if the owner says so. "
                  "If you cannot ask now, write '상태: 확인 필요'"),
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
    folder: str = FOLDER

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
    def home(self):
        return FOLDER if self.status == "accepted" else INACTIVE

    @property
    def topic(self):
        return re.fullmatch(r"(?:DL|RS|RL)_(.+)_\d{8}_\d{3}[A-Z]?", self.id)[1]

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
    """The text of a file, with or without a byte order mark. For any other encoding, see is_utf8."""
    return path.read_text(encoding="utf-8-sig", errors="replace")


def is_utf8(path):
    try:
        path.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return False
    return True


def load_config(root):
    path = root / FOLDER / "config.yml"
    if not path.exists():
        raise SystemExit(f"tabulex: {path} not found. Run from the repository root or pass --root.")
    if not is_utf8(path):
        raise SystemExit(f"tabulex: {path}: {NOT_UTF8}")
    try:
        config = yaml.load(read(path), Loader) or {}
    except yaml.YAMLError as error:
        raise SystemExit(f"tabulex: cannot read {path}: {error}")
    known = {"language": str, "owner": str, "status": str, "archive": str, "areas": list, "always-read": list,
             "guides": list, "history-sections": dict, "history": list, "extended": str}
    problems = [f"unknown setting: {x}" for x in config if x not in known]
    problems += [f"{k} must be a {t.__name__}" for k, t in known.items() if config.get(k) and not isinstance(config[k], t)]
    if not config.get("areas"):
        problems.append("areas is required")
    if (config.get("extended") or "false") not in ("true", "false"):
        problems.append("extended must be true or false")
    if (config.get("language") or "en") not in TEXT:
        problems.append(f"language must be one of: {', '.join(TEXT)}")
    if not problems:
        problems += [f"always-read names an unknown area: {x}" for x in config.get("always-read") or [] if x not in config["areas"]]
        if len({area_file(x).lower() for x in config["areas"]}) < len(config["areas"]):
            problems.append("two areas have the same name")
    if problems:
        raise SystemExit(f"tabulex: {path}: " + "; ".join(problems))
    config["extended"] = config.get("extended") == "true"
    config["owner"] = config.get("owner") or TEXT[config.get("language") or "en"]["owner"]
    return config


def area_file(area):
    return "areas/" + re.sub(r"\W+", "-", unicodedata.normalize("NFC", area)).strip("-") + ".md"


def parse(text):
    """The fields and the body of a decision. Comments are left out of the body."""
    text = text.lstrip("\ufeff")
    if not text.startswith("---\n") or "\n---\n" not in text:
        raise ValueError("no front matter between --- lines at the top")
    head, body = text[4:].split("\n---\n", 1)
    meta = yaml.load(head, Loader)
    if not isinstance(meta, dict):
        raise ValueError("cannot read the front matter")
    return meta, COMMENT.sub("", body)


def is_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def is_future(day):
    """True from the day after tomorrow, because it can be tomorrow for the owner and still today where this runs."""
    return date.fromisoformat(day) > date.today() + timedelta(days=1)


def field_errors(meta, body, stem, areas, owner, extended=False):
    out = [f"missing field: {x}" for x in REQUIRED if not meta.get(x)]
    out += [f"unknown field: {x}" for x in meta if x not in REQUIRED + OPTIONAL + GOAL_FIELDS]
    if not extended:
        out += [f"{x} needs the extended form. Turn it on with init --extended" for x in GOAL_FIELDS if x in meta]
    for name, value in meta.items():
        if name in LISTS + ("done-when",):
            out += list_errors(name, value)
        elif not isinstance(value, str):
            out.append(f"{name} must be text")
    if out:
        return out
    out += goal_errors(meta)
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
    out += [f"{x} is in the future: {meta[x]}" for x in ("date", "recorded") if x in meta and x not in bad_dates and is_future(meta[x])]
    if not bad_dates and meta.get("recorded", meta["date"]) < meta["date"]:
        out.append("recorded is earlier than date")
    if meta["area"] not in areas:
        out.append(f"area is not in config.yml: {meta['area']}")
    if "migrated-from" in meta and "recorded" not in meta:
        out.append("a migrated decision needs recorded")
    if not re.search(r"^# \S", body, re.M):
        out.append("no title")
    context = re.search(rf"^{re.escape(CONTEXT)}\n(.*?)(?=^## |\Z)", body, re.M | re.S)
    if not context or is_blank(context[1]):
        out.append(f"no reason under '{CONTEXT}'")
    if meta["status"] in ("accepted", "rejected") and settled_by(meta, owner) and not quoted(body) and not NO_QUOTE.search(body):
        out.append("no line with the owner's words. Add \"Owner's words: ...\" or \"No quote on record\"")
    if meta["status"] == "deprecated" and not dropped_because(body):
        out.append("dropped without a reason. Add '## Why it was dropped'")
    if meta["status"] == "rejected" and not dropped_because(body):
        out.append("rejected without a reason. Add '## Why it was rejected'")
    for row in ruled_out(body):
        if len(row) < 3 or not all(filled_in(x) for x in row[:3]):
            out.append(f"ruled out without a reason: {row[0].strip()}. Say what it was, why not, and when that holds")
    if re.search(r"^##+ (Exceptions?|예외( ?(사항|조건))?)\s*$", body, re.M | re.I):
        out.append("exceptions belong in rule, not in the body")
    return out


def list_errors(name, value):
    if not isinstance(value, list) or not value or not all(isinstance(x, str) and x.strip() for x in value):
        return [f"{name} must be a non-empty list of text"]
    return [f"{name} lists the same value twice"] if len(set(value)) != len(value) else []


def goal_errors(meta):
    out = [] if meta.get("needs-release", "yes") == "yes" else ["needs-release can only be yes. Otherwise leave it out"]
    return out + [f"done-when names topics without a date, such as RL_ORDER_PAGE: {x}" for x in meta.get("done-when") or []
                  if not TOPIC.fullmatch(x) or ANY_ID.fullmatch(x)]


def settled_by(meta, owner):
    """True if the owner is one of the names, separated by commas, under decision-makers."""
    return owner.casefold() in (x.strip().casefold() for x in meta["decision-makers"].split(","))


def bare(text):
    return text.strip(" \t\n\"'“”‘’«»「」*_>.…?-")


def is_blank(text):
    """True for a text that says nothing, such as "..." or TBD."""
    return not bare(text) or bool(PLACEHOLDER.fullmatch(bare(text)))


def filled_in(text):
    """False for a blank or a placeholder such as <what the owner said>."""
    return not is_blank(text) and not bare(text).startswith(("<", "#"))


def quoted(body):
    return any(filled_in(NO_QUOTE.sub("", x)) for x in QUOTE.findall(body))


def dropped_because(body):
    found = DROPPED.search(body)
    return bool(found) and not is_blank(found[1])


def record_files(root):
    return [x for folder in (FOLDER, INACTIVE) for x in sorted((root / folder).glob("*.md")) if x.name not in NOT_RECORDS]


def load(root, report):
    config, decisions = load_config(root), {}
    for path in record_files(root):
        try:
            if not is_utf8(path):
                raise ValueError(NOT_UTF8)
            meta, body = parse(read(path))
            problems = field_errors(meta, body, path.stem, config["areas"], config["owner"], config["extended"])
            if not problems and meta["id"] in decisions:
                problems = ["there are two files with this id"]
        except (ValueError, yaml.YAMLError) as error:
            problems = [str(error)]
        if problems:
            report.errors += [f"{path.name}: {x}" for x in problems]
        else:
            decisions[meta["id"]] = Decision(meta, body, path.parent.relative_to(root).as_posix())
    return config, decisions


def archived_ids(root, config, report):
    if not config.get("archive"):
        return []
    path = root / config["archive"]
    if not path.exists():
        report.errors.append(f"config.yml: archive not found: {config['archive']}")
        return []
    if not is_utf8(path):
        report.errors.append(f"{config['archive']}: {NOT_UTF8}")
    return re.findall(r"^## (DL_\w+)", read(path), re.M)


def plain(text):
    """Text without the differences in spacing and escaping between a rule and a table cell."""
    return " ".join(text.replace("\\|", "|").split()).rstrip(".").casefold()


def table_rows(section):
    """The cells of each row in a Markdown table, without the heading rows."""
    rows = [re.split(r"(?<!\\)\|", x.strip().strip("|")) for x in section.splitlines() if x.strip().startswith("|")]
    return rows[2:] if len(rows) > 1 and not "".join(rows[1]).strip(" :-") else rows


def ruled_out(body):
    return [row for section in RULED_OUT.findall(body) for row in table_rows(section)]


def without_later_notes(body):
    """The body of a decision without the sections that may be added after it was settled."""
    return RULED_OUT.sub("", DROPPED.sub("", body)).strip()


def carried(new, old):
    """The old rules that have a filled-in row in the new decision's '## <old ID> carry-over' table."""
    section = re.search(rf"^## {re.escape(old.id)} {CARRY_OVER}\s*\n(.*?)(?=^## |\Z)", new.body, re.M | re.S)
    return {plain(x[0]) for x in table_rows(section[1] if section else "") if len(x) > 1 and filled_in(x[1])}


def missing_paths(root, rules):
    """Files named in backticks, such as `docs/guide.md`, that do not exist in this repository."""
    for path in re.findall(r"`([^`\s]+/[^`\s]*\.\w+)`", "\n".join(rules)):
        elsewhere = path.startswith(("..", "~", "/")) or "://" in path or re.search(r"[*<>{}$]", path)
        if not elsewhere and not (root / path).exists():
            yield path


def extra_files(root):
    return [x for folder, kind in ((STUDIES, "RS"), (RELEASES, "RL")) for x in sorted((root / folder).glob(f"{kind}_*.md"))]


def load_extra(root, config, report):
    """The studies and releases, as {id: record}. Empty without the extended form."""
    extra = {}
    for path in extra_files(root):
        if not config["extended"]:
            if ANY_ID.fullmatch(path.stem):
                report.errors.append(f"{path.name}: needs the extended form. Turn it on with init --extended")
            continue
        try:
            if not is_utf8(path):
                raise ValueError(NOT_UTF8)
            meta, body = parse(read(path))
            problems = (study_errors if path.stem.startswith("RS") else release_errors)(meta, body, path.stem)
        except (ValueError, yaml.YAMLError) as error:
            problems = [str(error)]
        if problems:
            report.errors += [f"{path.name}: {x}" for x in problems]
        else:
            extra[path.stem] = Decision(meta, body, path.parent.relative_to(root).as_posix())
    return extra


def extra_errors(meta, body, stem, required, optional, special):
    """What a study and a release have in common. The caller checks the fields under special."""
    out = [f"missing field: {x}" for x in required if not meta.get(x)]
    out += [f"unknown field: {x}" for x in meta if x not in required + optional]
    for name, value in meta.items():
        if name in ("expect", "evidence", "depends-on", "supersedes", "done-when", "carries-out"):
            out += list_errors(name, value)
        elif name not in special and not isinstance(value, str):
            out.append(f"{name} must be text")
    if out:
        return out
    found = ANY_ID.fullmatch(meta["id"])
    if not found or meta["id"] != stem:
        out.append(f"the file name and id must be the same and look like {stem[:2]}_TOPIC_YYYYMMDD_001")
    elif found[1] != meta["date"].replace("-", ""):
        out.append(f"the date in the id is not {meta['date']}")
    if not is_date(meta["date"]):
        out.append("date must be YYYY-MM-DD")
    elif is_future(meta["date"]):
        out.append(f"date is in the future: {meta['date']}")
    if not re.search(r"^# \S", body, re.M):
        out.append("no title")
    return out + goal_errors(meta)


def study_errors(meta, body, stem):
    out = extra_errors(meta, body, stem, STUDY_FIELDS, STUDY_OPTIONAL, ("findings",))
    if out:
        return out
    status, expect, findings = meta["status"], meta.get("expect") or [], meta.get("findings")
    if status not in ("planned", "done", "stopped", "invalid") and not SUPERSEDED.fullmatch(status):
        out.append(f"unknown status: {status}")
    if status == "stopped" and not dropped_because(body):
        out.append("stopped without a reason. Add '## Why it was stopped'")
    if status == "invalid" and not dropped_because(body):
        out.append("invalid without a reason. Add '## Why it is invalid'")
    if status == "planned":
        if not expect:
            out.append("a planned study says under expect what would count as an answer")
        if findings:
            out.append("a planned study has no findings yet. Set the status to done")
    if findings is not None and not (isinstance(findings, list) and findings and all(
            isinstance(x, dict) and len(x) == 1 and all(k in VERDICTS and isinstance(v, str) and filled_in(v) for k, v in x.items()) for x in findings)):
        return out + [f"each finding is a line such as '- observed: What came out'. It starts with one of: {', '.join(VERDICTS)}"]
    if status in ("done", "invalid") or SUPERSEDED.fullmatch(status):
        out += [f"a finished study needs {x}" for x in ("findings", "evidence") if not meta.get(x)]
        judged = [plain(v) for x in findings or [] for k, v in x.items() if k != "observed"]
        out += [f"no finding answers this line under expect. Copy it word for word: {x}" for x in expect if plain(x) not in judged]
        out += [f"more than one verdict for the same line under expect. Give it one: {x}" for x in expect if judged.count(plain(x)) > 1]
    for verdict, claim in ((k, v) for x in findings or [] for k, v in x.items()):
        if verdict in ("supported", "failed") and plain(claim) not in {plain(x) for x in expect}:
            out.append(f"'{verdict}' is only for a line under expect. Use observed for what you noticed along the way: {claim}")
    return out


def release_errors(meta, body, stem):
    out = extra_errors(meta, body, stem, RELEASE_FIELDS, RELEASE_OPTIONAL, ("checks",))
    checks = meta.get("checks")
    if checks and not (isinstance(checks, dict) and all(x in CHECKED for x in checks.values())):
        out.append(f"checks must name each check with one of: {', '.join(CHECKED)}")
    if not out and meta["status"] not in ("released", "rolled back"):
        out.append(f"unknown status: {meta['status']}")
    if not out and meta["status"] == "rolled back" and not dropped_because(body):
        out.append("rolled back without a reason. Add '## Why it was rolled back'")
    return out


def carried_out(extra):
    """The decisions that are in a release which was not rolled back."""
    return {x for r in extra.values() if r.status == "released" for x in r.get("carries-out")}


def check_extra(root, decisions, extra, report):
    err, warn, note = report.errors.append, report.warnings.append, report.notes.append
    studies = {k: x for k, x in extra.items() if k.startswith("RS")}
    for key, r in extra.items():
        for ref in r.get("depends-on"):
            if ref not in decisions and ref not in studies:
                err(f"{key}: depends-on names an unknown decision or study: {ref}")
        for ref in r.get("carries-out"):
            if ref not in decisions:
                err(f"{key}: carries-out names an unknown decision: {ref}")
            elif r.status == "released" and decisions[ref].status == "proposed":
                warn(f"{key}: released, but the owner has not settled {ref} yet")
        for ref in r.get("supersedes"):
            if ref not in studies:
                err(f"{key}: supersedes names an unknown study: {ref}")
            elif (r.status == "done" or r.successors) and key not in studies[ref].successors:
                err(f"{key}: the status of {ref} must be 'superseded by {key}'")
        for ref in r.successors:
            if ref not in studies or key not in studies[ref].get("supersedes"):
                err(f"{key}: superseded by {ref}, which does not list this study under supersedes")
            elif studies[ref].status == "planned":
                err(f"{key}: superseded by {ref}, which has no result yet. This study stands until it has one")
        for path in r.get("evidence"):
            if not re.search(r"\s|://", path) and not (root / path).exists():
                err(f"{key}: evidence that is not there: {path}")
    used = {x for d in (*decisions.values(), *extra.values()) if d.status in LIVE for x in d.get("depends-on")}
    unreleased = [d.id for d in decisions.values() if d.status == "accepted" and d.meta.get("needs-release") and d.id not in carried_out(extra)]
    unfinished = {x.id: missing_for(x, decisions, extra)[0] for x in (*decisions.values(), *extra.values())
                  if x.get("done-when") and x.status in ("accepted", "planned", "done")}
    for label, items in (("studies waiting for a result", [k for k, x in studies.items() if x.status == "planned"]),
                         ("studies that nothing rests on yet", [k for k, x in studies.items() if x.status == "done" and k not in used]),
                         ("decided, but in no release yet", unreleased),
                         ("not finished. See done <ID>", [k for k, x in unfinished.items() if x])):
        if items:
            note(f"{label}: {', '.join(items)}")
    note(f"{len(studies)} studies, {len(extra) - len(studies)} releases")


def releases_of(ids, extra):
    """The newest release of each topic that carries one of these decisions and was not rolled back."""
    topics = {}
    for r in extra.values():
        if r.status == "released" and ids & set(r.get("carries-out")):
            topics.setdefault(f"RL_{r.topic}", []).append(r)
    return {topic: newest(x) for topic, x in topics.items()}


def newest(records):
    return max(records, key=lambda x: (x.id.rsplit("_", 2)[1], x.id), default=None)


def missing_for(record, decisions, extra):
    """What is missing before this is finished, and what is worth knowing."""
    missing, notes, everything, seen = [], [], {**decisions, **extra}, set()

    def look(r):
        if r.id in seen:
            return
        seen.add(r.id)
        if r.id.startswith("DL"):
            if r.status != "accepted":
                missing.append(f"{r.id}: not in force ({r.status})")
            elif r.meta.get("needs-release"):
                if r.id not in carried_out(extra):
                    missing.append(f"{r.id}: in no release yet")
                for release in releases_of({r.id}, extra).values():
                    look(release)
        elif r.id.startswith("RS"):
            if r.status != "done":
                missing.append(f"{r.id}: " + ("no result yet" if r.status == "planned" else r.status))
            elif not any(d.status == "accepted" and r.id in d.get("depends-on") for d in decisions.values()):
                missing.append(f"{r.id}: no decision in force rests on it. Record what follows from it, also if nothing changes")
            notes.extend(f"{r.id}: {k}: {v}" for x in r.get("findings") for k, v in x.items() if k in ("unclear", "invalid", "not measured"))
        elif r.status != "released":
            missing.append(f"{r.id}: {r.status}")
        else:
            missing.extend(f"{r.id}: check failed: {k}" for k, v in r.meta["checks"].items() if v == "failed")
            notes.extend(f"{r.id}: check {v}: {k}" for k, v in r.meta["checks"].items() if v in OPEN_CHECKS)

    look(record)
    # Another release on the same topic says nothing about this goal. It has to carry the decision
    mine = {record.id} if record.id.startswith("DL") else {
        d.id for d in decisions.values() if d.status == "accepted" and record.id in d.get("depends-on")}
    for topic in record.get("done-when"):
        if topic.startswith("RL"):
            release = releases_of(mine, extra).get(topic)
            if release:
                look(release)
            else:
                exists = any(f"RL_{x.topic}" == topic for x in extra.values() if x.id.startswith("RL"))
                missing.append(f"{topic}: " + (f"no release that stands carries {' or '.join(sorted(mine)) or 'a decision that rests on this'}"
                                               if exists else "no record"))
            continue
        same = [x for x in everything.values() if f"{x.id[:2]}_{x.topic}" == topic]
        found = newest([x for x in same if x.status in ("accepted", "done")]) or newest(same)
        if not found:
            missing.append(f"{topic}: no record")
        else:
            look(found)
    return missing, notes


def done(root, key):
    report = Report()
    config, decisions = load(root, report)
    if not config["extended"]:
        raise SystemExit("tabulex: done needs the extended form. Turn it on with init --extended")
    extra = load_extra(root, config, report)
    record = decisions.get(key) or extra.get(key)
    if not record:
        raise SystemExit(f"tabulex: no record to read with this id: {key}")
    missing, notes = missing_for(record, decisions, extra)
    report.errors += missing
    report.notes += notes
    if not report.errors:
        report.notes.append(f"{record.title}: nothing is missing from what the records name")
    return report


def left_out(old, new, records):
    """What an earlier version or a replaced record named and none of the new ones does. A link may move on to a newer version."""
    have = {x for d in new for x in (*d.get("depends-on"), *d.get("supersedes"), d.id)}

    def kept(ref):
        d = records.get(ref)
        if ref in have or not d or not d.successors and d.status not in LIVE:
            return True  # also if what it rested on was dropped
        return any(kept(x) for x in d.successors)

    out = [f"depends-on {x}" for x in old.get("depends-on") or [] if not kept(x)]
    out += [f"done-when {x}" for x in old.get("done-when") or [] if not any(x in d.get("done-when") for d in new)]
    if old.get("needs-release") and not any(d.meta.get("needs-release") for d in new):
        out.append("needs-release")
    return out


def compare_links(old, record, records, report):
    """Warn about links and goals that disappeared since base, by an edit or because a new record did not take them over."""
    if record.status in LIVE:
        lost = left_out(old, [record], records)
        if lost:
            report.warnings.append(f"{record.id}: no longer names {', '.join(lost)}. Put it back unless that was on purpose, "
                                   "because impact and done go by it. Tell the owner if a goal got smaller")
    elif record.successors and not SUPERSEDED.fullmatch(str(old.get("status"))):
        news = [records[x] for x in record.successors if x in records]
        lost = left_out(record.meta, news, records) if news else []
        lost += [f"pending-updates '{x}'" for x in record.get("pending-updates") if news and not any(x in d.get("pending-updates") for d in news)]
        if news and record.meta.get("review-when") and not any(d.meta.get("review-when") for d in news):
            lost.append(f"review-when '{record.meta['review-when']}'")
        if lost:
            report.warnings.append(f"{', '.join(x.id for x in news)}: replaces {record.id} without {', '.join(lost)}. "
                                   "Add what still applies, and tell the owner if a goal got smaller")


def compare_extra(root, base, fork, decisions, extra, report):
    """Compare studies and releases with base: rewritten or deleted ones, new results and new releases."""
    err, warn, before = report.errors.append, report.warnings.append, {}

    def version(commit, name):
        try:
            return parse(git(root, "show", f"{commit}:./{name}").stdout)
        except (ValueError, yaml.YAMLError):
            return {}, ""

    for name in git(root, "ls-tree", "-r", "--name-only", fork, f"{STUDIES}/", f"{RELEASES}/").stdout.splitlines():
        key, (old, body) = Path(name).stem, version(fork, name)
        if not ANY_ID.fullmatch(key) or not old:
            continue
        before[key] = old.get("status")
        if key in extra:
            compare_links(old, extra[key], {**decisions, **extra}, report)
        if old.get("status") == "planned":
            continue
        if not (root / name).exists():
            err(f"{key}: a finished study or a release was deleted")
        elif key in extra:
            new = extra[key]
            fixed = ("date", "by", "holds-for", "expect", "findings", "supersedes", "version", "where", "carries-out")
            changed = [x for x in fixed if old.get(x) != new.meta.get(x)]
            changed += [f"check {k}" for k, v in (old.get("checks") or {}).items() if v not in OPEN_CHECKS and new.meta["checks"].get(k) != v]
            changed += [f"evidence {x}" for x in old.get("evidence") or [] if x not in new.get("evidence")]
            if changed:
                err(f"{key}: was rewritten ({', '.join(changed)}). Put it back and write a new one")
            if new.status == "planned" or old["status"] != new.status and (new.status == "released" or new.status in ("done", "stopped")):
                err(f"{key}: went from {old['status']} to {new.status}. Put it back and write a new one")
            if without_later_notes(body) != without_later_notes(new.body):
                warn(f"{key}: the body changed. Make sure it is only a correction")
    fresh = [x for k, x in extra.items() if x.status in ("done", "released") and before.get(k) not in ("done", "released")]
    for r in fresh:
        name = f"{r.folder}/{r.id}.md"
        if r.id.startswith("RS"):
            commits = [*git(root, "log", "--format=%H", f"{fork}..HEAD", "--", name).stdout.split(), fork]
            plans = [x for x, _ in (version(c, name) for c in commits) if x.get("status") == "planned"]  # newest first
            same = [x for x in plans if x.get("expect") == r.meta.get("expect")]
            if r.get("expect") and not same:
                warn(f"{r.id}: no earlier commit has this plan. If expect was written or changed after the result was known, "
                     "remove it and list the findings as observed")
            dropped = [x for x in (plans[0].get("expect") or [] if plans else []) if x not in r.get("expect")]
            if dropped:
                warn(f"{r.id}: the plan also expected this. Put it back and give it a verdict: {'; '.join(dropped)}")
            if plans and not any(x.get("holds-for") == r.meta["holds-for"] for x in same or plans):
                warn(f"{r.id}: holds-for is not what the plan said: {(same or plans)[0].get('holds-for')}. "
                     "Put the plan's words back, unless the test covered less. A wider claim needs a test of its own")
        failed = [k for k, v in (r.meta.get("checks") or {}).items() if v == "failed"]
        if failed:
            warn(f"{r.id}: released although a check failed: {', '.join(failed)}. Tell the owner")
    for label, kind in (("new results", "RS"), ("new releases", "RL")):
        items = [x.id for x in fresh if x.id.startswith(kind)]
        if items:
            report.notes.append(f"{label} since {base}: {', '.join(items)}")


def check_links(root, decisions, archive, report, extra):
    err, warn = report.errors.append, report.warnings.append
    for key, d in decisions.items():
        if key in archive:
            err(f"{key}: this id is already used in the archive")
        for name in ("supersedes", "depends-on"):
            for ref in d.get(name):
                if ref not in decisions and not (name == "depends-on" and ref in extra and ref.startswith("RS")):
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
        news = [decisions[x] for x in d.successors if x in decisions]
        if news and len(d.get("rule")) > 1:
            kept = set().union(*(carried(x, d) for x in news))
            for rule in (x for x in d.get("rule") if plain(x) not in kept):
                err(f"{key}: copy this rule into a '## {key} carry-over' table in the new decision and say what happened to it: {rule}")
        if d.folder != d.home:
            err(f"{key}: {d.status.split()[0]} decisions belong in {d.home}/. Run build")
        if d.status == "accepted":
            for path in missing_paths(root, d.get("rule")):
                err(f"{key}: rule points to a missing file: {path}")
            if d.meta.get("enforced-by") and not (root / d.meta["enforced-by"]).is_file():
                err(f"{key}: enforced-by names a missing file: {d.meta['enforced-by']}")
            for ref in d.get("depends-on"):
                if ref in decisions and decisions[ref].status != "accepted":
                    warn(f"{key}: depends on {ref}, which is not in force. Review this decision")
                elif ref in extra and extra[ref].status != "done":
                    state = "has no result yet" if extra[ref].status == "planned" else f"is {extra[ref].status}"
                    warn(f"{key}: depends on {ref}, which {state}. Review this decision")
            for item in d.get("pending-updates"):
                warn(f"{key}: still to update: {item}")
            when = d.meta.get("review-when", "")
            if is_date(when) and when <= date.today().isoformat():
                warn(f"{key}: review date reached: {when}")
    for name in ("supersedes", "depends-on"):
        check_cycle(name, {**decisions, **extra}, report)
    topics = {}
    for d in (x for x in decisions.values() if x.status == "accepted"):
        topics.setdefault(d.topic, []).append(d.id)
    for ids in (x for x in topics.values() if len(x) > 1):
        err(f"{' and '.join(ids)} are in force for the same topic. Let one replace the other, or give the new one a topic of its own")


def check_evidence(root, decisions, report, extra):
    """Every folder in docs/evidence belongs to a decision that names it, and everything in it can be committed."""
    err, known = report.errors.append, {x.stem for x in (*record_files(root), *(extra_files(root) if extra else []))}
    texts = {k: "\n".join((x.body, *x.get("evidence"))) for k, x in {**decisions, **extra}.items()}
    for key, text in texts.items():
        for path in sorted(set(re.findall(rf"{EVIDENCE}/(?:DL|RS|RL)_\w+/[^\s`)|]*", text)) - set(extra[key].get("evidence") if key in extra else [])):
            if not (root / path.rstrip(".,")).exists():
                err(f"{key}: names evidence that is not there: {path}")
    for path in sorted((root / EVIDENCE).glob("[!.]*")):
        if path.is_file() and path.name != "README.md" or path.is_dir() and path.name not in known:
            err(f"{EVIDENCE}/{path.name}: evidence belongs in a folder named after its decision")
        elif path.name in texts and f"{EVIDENCE}/{path.name}/" not in texts[path.name]:
            err(f"{path.name}: say in the {'record' if path.name in extra else 'decision'} what {EVIDENCE}/{path.name}/ shows")
    ignored = git(root, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--", EVIDENCE).stdout
    for name in filter(None, ignored.split("\0")):
        if not Path(name).name.startswith("."):
            err(f"{name}: git ignores this file, so it would be lost. Rename it, for example to .txt")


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


def check_guides(root, config, decisions, archive, report, extra):
    guides, history = list(config.get("guides") or []), config.get("history-sections") or {}
    if config.get("status") and config["status"] not in guides:
        guides.append(config["status"])
    for name in guides:
        path = root / name
        if not path.exists():
            report.errors.append(f"config.yml: file not found: {name}")
            continue
        if not is_utf8(path):
            report.errors.append(f"{name}: {NOT_UTF8}")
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
                elif decisions[ref].status == "proposed" and name == config.get("status"):
                    continue  # the status page may list what is waiting for the owner
                elif decisions[ref].status != "accepted":
                    report.errors.append(f"{where}: cites a decision that is not in force: {ref} ({decisions[ref].status})")
            for ref in (x[0] for x in ANY_ID.finditer(line) if config["extended"] and not x[0].startswith("DL")):
                if ref not in extra:
                    report.errors.append(f"{name}:{number}: cites an unknown study or release: {ref}")
                elif extra[ref].successors or extra[ref].status == "invalid":
                    report.errors.append(f"{name}:{number}: cites a study that no longer holds: {ref} ({extra[ref].status})")
            for ref in SHORT_ID.findall(line):
                report.errors.append(f"{name}:{number}: use the full id instead of {ref}")
    check_other_files(root, config, guides, decisions, archive, report)


def check_other_files(root, config, guides, decisions, archive, report):
    """Look through every file that git does not ignore for guides nobody listed, old decisions and broken links."""
    past = [x.rstrip("/") for x in config.get("history") or []]
    report.errors += [f"config.yml: history names a missing file or folder: {x}" for x in past if not (root / x).exists()]
    retired = {*archive, *(d.id for d in decisions.values() if d.status not in ("accepted", "proposed"))}
    found = git(root, "grep", "--no-index", "--exclude-standard", "-lIzE", "DL_[A-Z0-9_]+_[0-9]{8}_[0-9]{3}").stdout
    outdated = []
    for name in sorted(filter(None, found.split("\0"))):
        if any(name == x or name.startswith(f"{x}/") for x in (*past, EVIDENCE)):
            continue
        text = (root / name).read_text(encoding="utf-8", errors="replace")
        for link in re.findall(r"\]\((?![a-z]+:)([^)#\s]*DL_\w+\.md)", text) if name.endswith(".md") else []:
            if not (root / name).parent.joinpath(link).exists():
                report.errors.append(f"{name}: link to a decision that is not there: {link}")
        if name in guides or name == config.get("archive") or name.startswith((f"{FOLDER}/", "docs/archive/")):
            continue
        if name.startswith((f"{STUDIES}/RS_", f"{RELEASES}/RL_")):
            continue  # they say what was true on their day
        cited = {x[0] for x in ID.finditer(text)}
        signpost = Path(name).name in SIGNPOSTS or re.fullmatch(r"(docs/)?[^/]+\.md", name)
        if signpost and cited & decisions.keys():
            report.warnings.append(f"{name}: cites a decision but is not listed under guides in config.yml")
        if cited & retired:
            outdated.append(f"{name} ({', '.join(sorted(cited & retired))})")
    if outdated:
        more = f" and {len(outdated) - 10} more" if len(outdated) > 10 else ""
        report.warnings.append(f"decisions no longer in force are still cited in {', '.join(outdated[:10])}{more}. "
                               "Update them, or list files that only record the past under history in config.yml")


def git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        raise SystemExit("tabulex: git is not installed")


def check_status(root, config, report):
    """Warn when the status page has grown long or was left behind while work went on."""
    name = config.get("status")
    if not name or not (root / name).exists():
        return
    size = len(read(root / name))
    if size > PAGE_LIMIT:
        report.warnings.append(f"{name}: {size:,} characters, over {PAGE_LIMIT:,}. Take out finished work and move details to other documents")
    if git(root, "status", "--porcelain", "--", name).stdout.strip():
        return
    updated, latest = (git(root, "log", "-1", "--format=%ct", "--", x).stdout.strip() for x in (name, "."))
    days = (int(latest) - int(updated)) // 86400 if updated and latest else 0
    if days > STALE_DAYS:
        report.warnings.append(f"{name}: not updated for {days} days while other work was committed. Check that it is still true")


def check_state(root, config, decisions, report):
    """Block a status page that does not say whether the project is still running. Warn when it is time to ask again."""
    name = config.get("status")
    if not name or not (root / name).exists() or not is_utf8(root / name):
        return
    text = COMMENT.sub("", read(root / name))
    found = STATE.search(re.split(r"^## ", text, maxsplit=1, flags=re.M)[0])
    if not found:
        report.errors.append(f"{name}: does not say above the first ## heading whether the project is still running. "
                             f"Ask the owner and write {TEXT[config.get('language') or 'en']['state']}")
        return
    state, detail = STATES.get(found[1], found[1]), found[2] or ""
    if state == "not confirmed":
        report.warnings.append(f"{name}: the owner has not confirmed whether the project is still running. Ask before you recommend work")
        return
    day = re.search(r"\d{4}-\d\d-\d\d", detail)
    if not day or not is_date(day[0]):
        report.errors.append(f"{name}: the state needs the day on which the owner confirmed it, as YYYY-MM-DD in parentheses")
        return
    if is_future(day[0]):
        report.errors.append(f"{name}: the owner cannot have confirmed the state in the future: {day[0]}")
    if state == "stopped":
        if not any(x[0] in decisions and decisions[x[0]].status == "accepted" for x in ID.finditer(detail)):
            report.errors.append(f"{name}: the project is stopped, but no decision in force is named next to the date. Record who stopped it and why")
        for title in OPEN_WORK.findall(text):
            report.warnings.append(f"{name}: the project is stopped, but '## {title}' still lists work. Move what is open under a heading such as '## If it resumes'")
        return
    days = (date.today() - date.fromisoformat(day[0])).days
    if days > STATE_DAYS:
        report.warnings.append(f"{name}: the owner last confirmed the state of the project {days} days ago. Ask whether it still holds")


def compare(root, base, config, decisions, report, extra):
    """Compare with the decisions at base: which are new, replaced, dropped, rewritten or deleted."""
    fork = git(root, "merge-base", base, "HEAD").stdout.strip() or base
    listing = git(root, "ls-tree", "-r", "--name-only", fork, f"{FOLDER}/")
    if listing.returncode:
        report.errors.append(f"cannot read the base commit: {base}")
        return
    before, moved, hidden, files = {}, [], [], {x.name for x in record_files(root)}
    for name in listing.stdout.splitlines():
        path = Path(name)
        if path.suffix != ".md" or path.name in NOT_RECORDS or path.parent.as_posix() not in (FOLDER, INACTIVE):
            continue
        try:
            old, body = parse(git(root, "show", f"{fork}:./{name}").stdout)
        except (ValueError, yaml.YAMLError):
            continue
        before[path.stem] = old.get("status")
        if old.get("status") == "proposed":
            continue
        if path.name not in files:
            report.errors.append(f"{path.name}: a settled decision was deleted")
        elif path.stem in decisions:
            new = decisions[path.stem]
            changed = [x for x in FROZEN if old.get(x) != new.meta.get(x)]
            if changed:
                report.errors.append(f"{path.name}: a settled decision was rewritten ({', '.join(changed)}). Supersede it instead")
            was = str(old.get("status"))
            if new.status == "accepted" and (was in ("rejected", "deprecated") or SUPERSEDED.fullmatch(was)):
                report.errors.append(f"{path.name}: a decision that was {was} is in force again. Put it back and write a new decision")
            if new.status == "proposed":
                report.errors.append(f"{path.name}: a settled decision was turned back into a proposal")
            if old.get("status") == "accepted" and new.status == "rejected":
                report.errors.append(f"{path.name}: an accepted decision cannot become rejected. Use deprecated and give the reason")
            compare_links(old, new, {**decisions, **extra}, report)
            if old.get("status") == new.status == "accepted":
                if new.meta.get("enforced-by") and not old.get("enforced-by"):
                    hidden.append(new)
                if old.get("area") != new.meta["area"]:
                    moved.append(f"{path.stem} ({old.get('area')} > {new.meta['area']})")
            lost = [x for x in ruled_out(body) if x not in ruled_out(new.body)]
            if lost or without_later_notes(body) != without_later_notes(new.body):
                report.warnings.append(f"{path.name}: the body of a settled decision changed. Make sure it is only a correction")
    if config["extended"]:
        compare_extra(root, base, fork, decisions, extra, report)
    raw = git(root, "diff", "-z", "--name-only", "--no-renames", "--relative", "--diff-filter=MDT", fork, "--", f"{EVIDENCE}/").stdout
    for name in filter(None, raw.split("\0")):
        report.errors.append(f"{name}: evidence was changed or deleted. Put it back, and add new results as a new file. "
                             "If it held a secret or personal data, leave it out and tell the owner")
    new = [d for d in decisions.values() if d.status == "accepted" and before.get(d.id) != "accepted"]
    gone = [d for d in decisions.values() if d.status != "accepted" and before.get(d.id) == "accepted"]
    for d in hidden + [x for x in new if x.meta.get("enforced-by")]:
        report.warnings.append(f"{d.id}: its rules are not on the rules pages because {d.meta['enforced-by']} checks them. "
                               "Make sure the check covers every one")
    for d in new:
        same = [x.id for x in decisions.values() if x.status == "accepted" and plain(x.meta["scope"]) == plain(d.meta["scope"])
                and (x not in new or new.index(x) < new.index(d))]
        if same:
            report.warnings.append(f"{d.id}: applies to the same thing as {', '.join(same)}. Make sure they do not contradict each other")
        if not settled_by(d.meta, config["owner"]):
            report.warnings.append(f"{d.id}: newly in force, settled by {d.meta['decision-makers']} and not by the owner. "
                                   "Tell the owner, and make sure it was within the scope given")
        elif quoted(d.body) or "migrated-from" in d.meta:
            continue
        elif d.meta.get("recorded", "") > d.meta["date"]:
            report.warnings.append(f"{d.id}: newly in force without the owner's own words. Ask the owner to confirm it")
        else:
            report.errors.append(f"{d.id}: a new decision needs the owner's own words. Copy them, or leave it proposed until the owner confirms it")
    for d in gone:
        if d.status == "deprecated":
            report.warnings.append(f"{d.id}: dropped without a replacement. Make sure the owner decided this")
    turned_down = [d for d in decisions.values() if d.status == "rejected" and before.get(d.id) != "rejected"]
    for label, items in (("new in force", new), ("replaced", [d for d in gone if d.successors]), ("turned down", turned_down)):
        if items:
            report.notes.append(f"{label} since {base}: " + ", ".join(d.id for d in items))
    if moved:
        report.notes.append(f"moved to another area since {base}: " + ", ".join(moved))


def render_area(config, decisions, area, up=""):
    text, out = TEXT[config.get("language") or "en"], []
    rows = in_force(decisions, area)
    for d in (x for x in rows if not x.meta.get("enforced-by")):
        out += [f"### {d.title}", "", f"{text['scope']}: {d.meta['scope']}", ""]
        out += [f"- {' '.join(x.split())}" for x in d.get("rule")]
        tail = f"{text['source']}: [{d.id}]({up}{d.id}.md)"
        if not settled_by(d.meta, config["owner"]):
            tail += f"<br>{text['settled']}: {d.meta['decision-makers']}"
        if d.meta.get("review-when"):
            tail += f"<br>{text['review']}: {d.meta['review-when']}"
        out += ["", tail, ""]
    checked = [f"- [{d.title}]({up}{d.id}.md): `{d.meta['enforced-by']}`" for d in rows if d.meta.get("enforced-by")]
    return out + ([f"{text['enforced']}:", "", *checked, ""] if checked else [])


def in_force(decisions, area):
    rows = [d for d in decisions.values() if d.meta["area"] == area and d.status == "accepted"]
    return sorted(rows, key=lambda x: (x.id.rsplit("_", 1)[1], x.id))


def render(config, decisions):
    """Return the generated pages as {path in docs/decisions: text}."""
    text = TEXT[config.get("language") or "en"]
    used = [x for x in config["areas"] if in_force(decisions, x)]
    first = config.get("always-read") or config["areas"]
    main = [f"# {text['title']}", "", *(f"> {x}" for x in text["intro"]), ""]
    for area in (x for x in used if x in first):
        main += [f"## {area}", "", *render_area(config, decisions, area)]
    pages, others = {}, [x for x in used if x not in first]
    if others:
        main += [f"## {text['others'][0]}", "", text["others"][1], ""]
    for area in others:
        main.append(f"- [{area}]({area_file(area)}): " + " · ".join(d.title for d in in_force(decisions, area)))
        pages[area_file(area)] = [f"# {area}", "", f"> {text['intro'][0].replace('README.md)', '../README.md)')}",
                                  f"> {text['area-intro']}", "", *render_area(config, decisions, area, "../")]
    return {name: "\n".join(lines).rstrip() + "\n" for name, lines in {"CURRENT.md": main, **pages}.items()}


def leftovers(root, pages):
    """Generated area pages that no longer belong to an area."""
    generated = tuple(TEXT[x]["intro"][0].split(".")[0] for x in TEXT)
    for path in sorted((root / FOLDER / "areas").glob("*.md")):
        if unicodedata.normalize("NFC", f"areas/{path.name}") not in pages and any(x in read(path) for x in generated):
            yield path


def build(root):
    report = Report()
    config, decisions = load(root, report)
    if not report.errors:
        pages = render(config, decisions)
        for path in leftovers(root, pages):
            path.unlink()
        for d in (x for x in decisions.values() if x.folder != x.home):
            (root / d.home).mkdir(exist_ok=True)
            (root / d.folder / f"{d.id}.md").rename(root / d.home / f"{d.id}.md")
            report.notes.append(f"{d.id}.md moved to {d.home}/")
        for name, text in pages.items():
            path = root / FOLDER / name
            path.parent.mkdir(exist_ok=True)
            path.write_text(text, encoding="utf-8")
        report.notes.append(f"{', '.join(pages)} written from {len(decisions)} decisions")
    return report


def check(root, base=None):
    report = Report()
    config, decisions = load(root, report)
    archive = archived_ids(root, config, report)
    extra = load_extra(root, config, report)
    check_links(root, decisions, archive, report, extra)
    check_evidence(root, decisions, report, extra)
    check_guides(root, config, decisions, archive, report, extra)
    if config["extended"]:
        check_extra(root, decisions, extra, report)
    check_status(root, config, report)
    check_state(root, config, decisions, report)
    if base:
        compare(root, base, config, decisions, report, extra)
    else:
        report.notes.append("not compared with an earlier commit. Add --base main to see rules added, dropped or rewritten")
    pages = render(config, decisions)
    for name, text in pages.items():
        path = root / FOLDER / name
        if not path.exists() or read(path) != text:
            report.errors.append(f"{name} does not match the decision files. Run build")
        if len(text) > PAGE_LIMIT:
            advice = ("Set always-read in config.yml to split it by area" if not config.get("always-read") else
                      "Keep only what every task needs under always-read" if name == "CURRENT.md" else
                      "Split the area, or ask the owner which rules to merge or drop")
            report.warnings.append(f"{name}: {len(text):,} characters, over {PAGE_LIMIT:,}. {advice}")
    report.errors += [f"areas/{x.name} no longer belongs to an area. Run build" for x in leftovers(root, pages)]
    waiting = [d.id for d in decisions.values() if d.status == "proposed"]
    if waiting:
        report.notes.append("waiting for a decision: " + ", ".join(waiting))
    active = [d for d in decisions.values() if d.status == "accepted"]
    unquoted = sum(not quoted(d.body) for d in active)
    report.notes.append(f"{len(active)} decisions in force, {unquoted} without the owner's own words")
    return report


def impact(root, key):
    """The records that rest on this one, as indented lines, and what else to look at."""
    report = Report()
    config, decisions = load(root, report)
    decisions = {**decisions, **load_extra(root, config, report)}
    if key not in decisions:
        raise SystemExit(f"tabulex: no decision to read with this id: {key}")
    resting, below, queue = {}, {}, [key]
    for d in sorted(decisions.values(), key=lambda x: (x.status not in LIVE, x.id)):
        for ref in d.get("depends-on"):
            resting.setdefault(ref, []).append(d.id)

    def release_of(name):
        """The newest release that carries this decision, if both still stand."""
        found = newest([x for x in decisions.values() if x.status == "released" and name in x.get("carries-out")])
        return [found.id] if found and decisions[name].status == "accepted" else []

    def versions(name):
        """A decision and those it replaced. A link to an old version still counts."""
        found = [name]
        for x in found:
            found += [y for y in (decisions[x].get("supersedes") if x in decisions else []) if y not in found]
        return found

    seen = set(versions(key))
    for name in queue:
        for d in [*(d for x in versions(name) for d in resting.get(x, [])), *release_of(name)]:
            if d not in seen:
                seen.add(d)
                below.setdefault(name, []).append(d)
                queue.append(d)

    def lines(name, depth):
        under = [x for d in below.get(name, []) for x in lines(d, depth + 1)]
        d = decisions[name]
        if d.status not in LIVE and depth and not under:
            return []
        mark = "" if d.status in ("accepted", "done") else f", {d.status}" if d.status in (*LIVE, "stopped", "invalid") else ", not in force"
        return [(depth, d.status, f"{'  ' * depth}{d.title} ({name}{mark})"), *under]

    found = lines(key, 0)
    steps = [depth for depth, status, _ in found[1:] if status in LIVE]
    if steps:
        near = steps.count(1)
        report.notes.append(f"to review if it changes: {near} that rest on it directly, {len(steps) - near} through another")
    else:
        report.notes.append("no decision names it under depends-on. A link that nobody wrote down does not show here")
    for d in decisions.values():
        cited = {x[0] for x in ANY_ID.finditer(f"{d.meta} {d.body}")}
        if d.status in LIVE and d.status != "released" and key in cited and d.id not in seen and key not in d.get("supersedes"):
            report.notes.append(f"{d.id} mentions it but does not name it under depends-on. Add it there if it rests on it")
    past = (FOLDER, EVIDENCE, "docs/archive", config.get("archive") or FOLDER, *(x.rstrip("/") for x in config.get("history") or []))
    files = git(root, "grep", "--no-index", "--exclude-standard", "-lIzwF", key).stdout.split("\0")
    files = sorted(x for x in files if x and Path(x).stem not in decisions and not any(x == y or x.startswith(f"{y}/") for y in past))
    if files:
        report.notes.append(f"also cited in: {', '.join(files)}")
    return report, [text for _, _, text in found]


def extend(root):
    """Turn on the extended form in a repository that is set up. Stops before it writes anything if that is not possible."""
    config, source = load_config(root), Path(__file__).resolve().parent
    language, guide, settings = config.get("language") or "en", root / FOLDER / "EXTENDED.md", root / FOLDER / "config.yml"
    text = source / "template-extended" / ("EXTENDED.ko.md" if language == "ko" else "EXTENDED.md")
    if config["extended"]:
        raise SystemExit("tabulex: the extended form is already on. Nothing was changed")
    if not text.exists():
        raise SystemExit(f"tabulex: init needs the template folders next to tabulex.py. Get them: git clone --depth 1 {HOME}")
    if guide.exists() or re.search(r"^extended *:", read(settings), re.M):
        raise SystemExit("tabulex: EXTENDED.md or the setting 'extended' is already there. Nothing was changed. Set 'extended: true' by hand")
    comment, line = TEXT[language]["extended"]
    guide.write_bytes(text.read_bytes())
    add_to(settings, f"{comment}\nextended: true\n")
    add_to(root / "AGENTS.md", f"{line}\n")
    report = Report(notes=["the extended form is on. Read docs/decisions/EXTENDED.md. There is nothing to record until a study or a release comes up"])
    copy = root / "scripts/tabulex.py"
    if not copy.exists() or f'\nVERSION = "{VERSION}"\n' not in read(copy):
        report.notes.append(f"next: replace this repository's copy of tabulex.py with version {VERSION}. An older one does not know the extended form")
    return report


def init(root, language, extended=False):
    """Set up a repository. Never overwrites a file: on a conflict it stops before it writes anything."""
    source, root = Path(__file__).resolve().parent, root.resolve()
    templates = [source / x for x in ("template", "template-ko")[:2 if language == "ko" else 1]]
    if not all(x.is_dir() for x in templates):
        raise SystemExit(f"tabulex: init needs the template folders next to tabulex.py. Get them: git clone --depth 1 {HOME}")
    top = git(root, "rev-parse", "--show-toplevel")
    if top.returncode:
        raise SystemExit(f"tabulex: {root} is not a Git repository. Run git init first")
    if Path(top.stdout.strip()).resolve() != root:
        raise SystemExit(f"tabulex: run init from the top folder of the repository: {top.stdout.strip()}")
    if root == source:
        raise SystemExit("tabulex: this is the copy of Tabulex itself. Run init from your own repository, or pass --root")
    if (root / FOLDER / "config.yml").exists():
        if extended:
            return extend(root)
        raise SystemExit("tabulex: Tabulex is already set up here. Nothing was changed")
    files = {str(x.relative_to(folder).as_posix()): x for folder in templates for x in sorted(folder.rglob("*")) if x.is_file()}
    entry = {x: read(files.pop(x)) for x in ("AGENTS.md", "CLAUDE.md")}
    files["scripts/tabulex.py"] = Path(__file__).resolve()
    taken = [x for x in files if (root / x).exists()]
    if (root / FOLDER).exists() and not taken:
        taken = [FOLDER]
    if taken:
        raise SystemExit(f"tabulex: already there: {', '.join(taken)}. Nothing was changed. "
                         f"Move them or set up by hand. For an old decision log, see {HOME}/blob/main/RULES.md#moving-from-an-old-log")
    for name in entry:
        if (root / name).exists() and not is_utf8(root / name):
            raise SystemExit(f"tabulex: {name}: {NOT_UTF8}. Nothing was changed")
    for name, path in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(path.read_bytes())
    agents, claude = root / "AGENTS.md", root / "CLAUDE.md"
    if agents.exists():
        add_to(agents, f"## {TEXT[language]['entry']}\n\n{entry['AGENTS.md']}")
    else:
        agents.write_text(f"# {root.name}\n\n{entry['AGENTS.md']}", encoding="utf-8")
    present = read(claude).splitlines() if claude.exists() else []
    same = claude.exists() and claude.samefile(agents)  # one is a link to the other
    lines = [x for x in entry["CLAUDE.md"].splitlines() if x not in present and not (same and x == "@AGENTS.md")]
    if lines:
        add_to(claude, "\n".join(lines) + "\n")
    report = build(root)
    report.notes += [
        f"set up: {', '.join(sorted((*files, *entry)))}",
        "next: fill in docs/STATUS.md. Ask the owner whether the project is active, slow or stopped",
        "next: name the areas in docs/decisions/config.yml, and list the documents that state rules under guides",
        "next: record what the owner has already decided, as docs/decisions/README.md says. If there is nothing yet, record nothing",
        "next: run python3 scripts/tabulex.py build, then check, and commit everything together",
    ]
    if extended:
        report.notes += extend(root).notes
    return report


def add_to(path, text):
    """Append to a file and leave what is there as it is."""
    before = path.read_bytes() if path.exists() else b""
    gap = "" if not before else "\n" if before.endswith(b"\n") else "\n\n"
    path.write_bytes(before + (gap + text).encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("init", "build", "check", "impact", "done"))
    parser.add_argument("id", nargs="?", help="the record to look at, for impact and done")
    parser.add_argument("--extended", action="store_true", help="for init: also record studies and releases")
    parser.add_argument("--base", help="branch or commit to compare with, such as main")
    parser.add_argument("--lang", choices=tuple(TEXT), default="en", help="language of the records that init sets up (default: en)")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root (default: current folder)")
    parser.add_argument("--version", action="version", version=f"tabulex {VERSION}")
    args = parser.parse_args()
    if (args.command in ("impact", "done")) != bool(args.id):
        parser.error(f"{args.command} " + ("takes no id" if args.id else "needs the id of a decision"))
    if args.command == "init":
        report = init(args.root, args.lang, args.extended)
    elif args.command == "done":
        report = done(args.root, args.id)
    elif args.command == "impact":
        report, found = impact(args.root, args.id)
        print("\n".join(found))
    else:
        report = build(args.root) if args.command == "build" else check(args.root, args.base)
    for label, items in (("BLOCK", report.errors), ("WARN", report.warnings), ("NOTE", report.notes)):
        for item in items:
            print(f"{label:5}  {item}")
    print(f"{args.command}: {len(report.errors)} blocked, {len(report.warnings)} warnings")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
