# Contributing

A lesson is an instruction first, then one line of why, then what it was tested on. Say it the way you would to a colleague: "Design to 40 degrees, not 45." Add a confidence tag. If you re-run a lesson and it holds, say so in the pull request. That is how a tentative lesson becomes confirmed. If you find the opposite, add it to the appendix as contested instead of deleting the original.

Never include anyone else's work without permission, the names of private individuals or organisations, credentials, private addresses or logos you do not own. Do not include a character or franchise model. Say what was and was not printed.

Before you open a pull request, run the code checks (`python -m pip install -r code/requirements.txt pytest`, then `python site/check_sync.py --code-only` and `python -m pytest -q tests`) and the site checks (`python -m pip install -r site/requirements.txt`, `python -m playwright install --with-deps chromium`, then `python site/check_sync.py`, `python site/build_site.py`, and `python site/test_shortcuts.py`). If you change a script in `code/`, copy it into the docs that show it. The check tells you which.

Licence: by contributing you agree your code is MIT and your text is CC BY 4.0, as in LICENSE and LICENSE-content.
