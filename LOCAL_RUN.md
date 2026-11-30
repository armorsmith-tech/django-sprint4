# Blogicum, part 3

Uses the accepted part 2 backend and the unmodified official part 3 templates.
No external account, remote repository or mail server is required locally.

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python blogicum/manage.py migrate
.venv/bin/python blogicum/manage.py loaddata db.json
.venv/bin/python blogicum/manage.py runserver
```

```sh
.venv/bin/python -m pytest -q
.venv/bin/flake8 blogicum/blog blogicum/pages blogicum/blogicum/urls.py
.venv/bin/python blogicum/manage.py check
.venv/bin/python blogicum/manage.py makemigrations --check --dry-run
```

35 tests pass: 26 supplied tests and 9 access and integrity regressions.
The regressions cover hidden posts, owner-only edits, CSRF and POST deletion,
comment parent/author isolation, protection against profile privilege changes
and the public profile for a user named `edit`.
Mail is saved under `blogicum/sent_emails/`; uploads under `blogicum/media/`.
Both directories are ignored by Git and excluded from submission archives.
