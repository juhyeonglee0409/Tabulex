# Design: the extended form

Status: proposal. Nothing on this page is built.

The basic form records decisions, the rules in force, the status and the evidence. That is enough for most projects. Some projects also run studies and release versions, and two questions then stay open: what does this decision rest on, and is it live yet? The extended form answers them. It is the same tool with one more line in `config.yml`:

```yaml
extended: true
```

Without that line nothing changes, and no page mentions the extra parts.

## What it adds

| Part | Answers | Where |
| --- | --- | --- |
| Study | What did we test, and what came out? | `docs/research/RS_TOPIC_YYYYMMDD_NNN.md` |
| Release | What went out, and which decisions does it carry out? | `docs/releases/RL_TOPIC_YYYYMMDD_NNN.md` |
| Completion check | Is everything there that this goal needs? | A `done-when` list in the decision that set the goal |

### Study

| Field | Holds |
| --- | --- |
| `question` | One question |
| `result` | `yes`, `no`, `unclear` or `not measured` |
| `finding` | What came out, in one or two sentences |
| `holds-for` | The situation in which it was tested |
| `evidence` | Where the output is |

- A study says what is true. A decision says what to do. A result of `no` forbids nothing until the owner decides so.
- A decision names the study under `depends-on`, as it names another decision today.
- If a study turns out to be wrong, a new one replaces it. The old one stays, as with decisions.

### Release

| Field | Holds |
| --- | --- |
| `version` | The commit or build, copied from where it runs |
| `status` | `live`, `replaced` or `rolled back` |
| `carries-out` | The decisions that are in it |
| `checks` | Each check with `passed`, `failed` or `not run` |

- "Accepted" means that something was decided. Only a release shows that it is live.
- A decision that needs a release says `needs-release: yes`. `check` lists those that are in no live release.

### Completion check

The decision that sets a goal lists the topics it needs:

```yaml
done-when:
  - RS_PRINT_SIZE
  - RL_ORDER_PAGE
```

`tabulex.py done <ID>` lists what is missing: no record on that topic, a study without a result, a release that is not live or has a failed check. It says "not run" when a check was not run, and does not count it as passed.

## How the parts work together

`impact` already follows links between decisions. In the extended form it starts at a study and ends at what is live:

```text
Is A4 sharp enough for phone photos? (RS_PRINT_SIZE_20260501_001)
  Prints are A4 (DL_PRINT_SIZE_20260502_007)
    Order page, live (RL_ORDER_PAGE_20260510_001)
```

If the test was wrong, this shows that the print size and the order page have to be looked at again.

## What keeps it small

- `CURRENT.md` and `STATUS.md` stay the only pages an agent reads at the start. Studies and releases are opened when a task needs them.
- Write a study only if a decision rests on it. A quick look needs no record.
- One line of `question` and `finding` is enough. There is no second format, no index to maintain and no code per project.
- A project that has a working record system of its own keeps it.

## When to build it

One part at a time, once a real project needs it:

1. **Study**, when a decision rests on a test whose result may still change.
2. **Release**, when it was unclear whether a decision is live.
3. **Completion check**, when something was called finished and a part was missing.

Try each part in one project before the next one.
