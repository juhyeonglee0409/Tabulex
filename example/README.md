# Example: a photo club website

A made-up project with four decisions: one that limits something, one that was replaced, the one that replaced it, and a proposal that is still waiting.

Start where an agent would: [AGENTS.md](AGENTS.md), then [STATUS.md](docs/STATUS.md) and [CURRENT.md](docs/decisions/CURRENT.md). The replaced decision and the proposal are in `docs/decisions/inactive/` and not in `CURRENT.md`, because neither is in force. [CLAUDE.md](CLAUDE.md) loads the same pages without being asked.

To see how a question such as "why don't we just compress the videos?" is answered, open [DL_ORIGINALS_20260302_001](docs/decisions/DL_ORIGINALS_20260302_001.md). It says what was ruled out and when that holds, and points to the [raw output](docs/evidence/DL_ORIGINALS_20260302_001/compress-and-push.txt).

Check it from the root of this repository:

```bash
python3 tabulex.py check --root example
```

It warns that the owner last confirmed the state of the project long ago, because the dates here stay as they are. In a real project, that is the moment to ask.
