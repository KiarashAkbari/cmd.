# Contributing

Thanks for helping. Issues with a request cmd. got wrong are the most useful thing you can send: include exactly what you typed, what you got and what you expected.

cmd. is under the [PolyForm Noncommercial License](../LICENSE). By sending a pull request you agree your contribution is licensed under the same terms, and that the author may also license it commercially.

## Set up

```bash
git clone https://github.com/KiarashAkbari/cmd..git && cd cmd.
python3 -m unittest discover -s tests -t . -v     # all tests, no network needed
bash install.sh && exec $SHELL                    # try your changes in a real shell
```

Runtime code must stay **pure standard-library Python 3.8+**. numpy is allowed only in `train.py`.

## Add a built-in task

1. In `nlcmd/intents.py` (or `everyday.py` for beginner tasks), add an entry:
   ```python
   "show_calendar": (lambda t: "cal -3", [
       "show a calendar", "what day is it", "calendar for this month", ...  # 15+ varied phrasings
   ]),
   ```
   The builder gets the raw sentence and returns a command string (use `slots.py` helpers for names, files, paths, numbers).
2. Retrain: `python3 train.py` (needs numpy). Check the printed held-out accuracy doesn't drop.
3. Add a few real phrasings to `tests/test_eval.py` or `tests/test_everyday.py`.
4. If the command can change or destroy anything, make sure `safety.py` rates it correctly and add a test.

## Change safety rules

Add the pattern to the right table in `nlcmd/safety.py` and a test with both a command that should match and a near miss that shouldn't. Never lower an existing rule's level without discussion in an issue.

## Style

Short functions, plain names, comments that say *why*. User-facing text is plain English for beginners: say what happens, no jargon.

## Release

Bump `nlcmd/__init__.py`, add a `CHANGELOG.md` entry, commit as `vX.Y.Z: summary`.
