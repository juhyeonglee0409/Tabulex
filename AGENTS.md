# Working on Tabulex

- `RULES.md` holds the principles. `template/docs/decisions/README.md`, the recording guide, holds how to write a decision. Say a thing in one of them and link to it from the other.
- The English text is the original. When you change it, change `RULES.ko.md` or `template-ko/` in the same commit.
- `tabulex.py` stays a single file whose only dependency is PyYAML, so that people can copy it.
- This repository is public. Use made-up examples. Never add names, decisions, quotes or other details from private projects.
- Run `python3 -m unittest discover -s tests` before you commit.
