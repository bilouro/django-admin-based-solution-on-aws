# django-admin-based-solution-on-aws

A production-grade **Django admin** application that runs entirely on **AWS** — with a one-button cost-saving panel, S3-backed file storage, full audit trail, and an admin UI rich enough to be the only frontend you need.

The use case shipped in this repo is a **church management system** (member roll, council minutes, attendance, family groups, ordinations, transfers, etc.), but the patterns generalize to any small-to-medium back-office app where Django Admin is the product.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Django](https://img.shields.io/badge/django-5.2_LTS-green)
![PostgreSQL](https://img.shields.io/badge/postgres-16-blue)
![AWS](https://img.shields.io/badge/aws-EC2_RDS_S3_Lambda-orange)
![License](https://img.shields.io/badge/license-BSD--3--Clause-blue)

---

## Why this exists

Django Admin is one of the most under-rated admin UIs in the world. With a thin layer of plugins (`import-export`, `simple-history`, `rangefilter`, `listfilter-dropdown`) and a sensible AWS deployment, you can run a real organization on it for **less than US$ 20/month** — and never write a line of frontend code.

This repo is a complete reference:

- A real, non-trivial Django Admin codebase (27 models, ~25 ModelAdmins, custom filters, inlines, reports).
- The exact **AWS infrastructure recipe** to run it (EC2 + RDS Postgres + S3 + Lambda power panel + Let's Encrypt + automated backups).
- A **smoke test suite** (`pytest-django`, ~100 parametrized tests covering every admin URL).
- Operational runbooks (logs, backups, DB index analysis, off-hours auto-shutdown).

---

## Features

### Admin UX
- **Full audit trail** via [`django-simple-history`](https://django-simple-history.readthedocs.io/) on every business model — who changed what, when, with full row snapshots and a side-by-side diff in the change form.
- **CSV / Excel export** on every visible ModelAdmin (`django-import-export`).
- **Date range filters** (`django-admin-rangefilter`) and **searchable dropdown filters** (`django-admin-list-filter-dropdown`) replace Django's cramped sidebar filters.
- **Facet counts** next to each filter option (Django 5 `show_facets = ALWAYS`).
- **Open file fields in a new tab** via custom `format_html` in `list_display`.
- **Auditoria inline aggregator** — a single "Audit history" panel on the parent record that merges changes from inlines (children) into the same timeline.

### Infrastructure on AWS
- **EC2** running gunicorn behind nginx with Let's Encrypt TLS.
- **RDS Postgres 16** with automated daily backups, plus a weekly `pg_dump` to S3 as a defense-in-depth.
- **S3** for media (private bucket, signed URLs via `django-storages`).
- **Lambda "power panel"** — a one-page HTML UI that starts and stops the EC2 and RDS instances on demand, exposed via a Function URL with simple password auth. Lets you run the whole stack for ~9 hours a day and cut bills in half.
- **systemd units** for the app, the socket activation, and the backup timer.
- **Sample backup script** with safe failure modes (alerts when stale).

### Testing & quality
- `pytest-django` smoke suite that auto-discovers every registered ModelAdmin and asserts:
  - changelist loads (`200`)
  - add form loads (`200`)
  - search / sort / list filters don't 500
- ~100 tests run in ~3 minutes against the real Postgres schema (so trigram index quirks surface in CI, not in prod).

---

## Repository layout

```
django-admin-based-solution-on-aws/
├── pyigreja/          # Django project (settings, urls, wsgi)
├── cadastro/          # Main app (models, admin, views, reports)
├── templates/         # Custom admin templates (audit panel)
├── tests/             # pytest-django smoke suite
├── deploy/            # ⬅ everything to put this on AWS
│   ├── nginx/         #     reverse proxy + rate limiting
│   ├── systemd/       #     gunicorn socket + backup timer
│   ├── scripts/       #     pg_dump → S3 weekly backup
│   └── lambda-powerpanel/  # one-click EC2/RDS start/stop UI
├── docs/              # operational runbooks
│   ├── aws-setup.md   #     creating the AWS resources from zero
│   ├── operations.md  #     logs, backups, restores, gotchas
│   └── db-indexes.md  #     index analysis & rationale
├── requirements.txt
├── manage.py
└── pytest.ini
```

Each subdirectory with non-trivial setup has its own `README.md`.

---

## Quick start (local development)

Requires Python 3.11+. Postgres is optional locally (SQLite fallback included).

```bash
git clone https://github.com/YOUR-USERNAME/django-admin-based-solution-on-aws.git
cd django-admin-based-solution-on-aws

python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Apply migrations against local SQLite
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open <http://localhost:8000/admin/>.

To run against Postgres (recommended — production parity), set:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=app
export DB_USER=appuser
export DB_PASSWORD=...
```

### Run the tests

```bash
pytest -q                                     # full suite
pytest tests/test_admin_smoke.py -k changelist  # one slice
```

---

## Deploy on AWS

See [`deploy/README.md`](deploy/README.md) for the full walkthrough. Short version:

1. **Provision** an EC2 (t3/t4g micro is fine), an RDS Postgres instance, and two S3 buckets (media + DB backups). See [`docs/aws-setup.md`](docs/aws-setup.md).
2. **Copy** the code to the EC2 (rsync / git clone with a deploy key).
3. **Install** Python 3.11, create a venv, `pip install -r requirements.txt`.
4. **Drop in** `deploy/nginx/django-app.conf` and `deploy/systemd/django-app.{service,socket}`.
5. **Issue** a Let's Encrypt certificate (`certbot --nginx`).
6. **Set** the environment variables in `/etc/django-app.env` (see below).
7. **Migrate** the DB, `collectstatic`, restart the service.
8. (Optional) Deploy the **Lambda power panel** from [`deploy/lambda-powerpanel/`](deploy/lambda-powerpanel/) to start/stop your stack from a browser.

---

## Environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | **prod** | dev fallback | Django session signing. Generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. |
| `DJANGO_DEBUG` | no | `0` | Set `1` to enable debug mode. **Never in production.** |
| `ALLOWED_HOSTS` | **prod** | empty (`*` when `DEBUG=1`) | Comma-separated list of valid `Host:` values. |
| `CSRF_TRUSTED_ORIGINS` | when behind TLS | empty | Full origins (e.g. `https://app.example.com`). Django 4+ requires this. |
| `DB_HOST` | for Postgres | unset → SQLite | RDS endpoint or `localhost` (via tunnel). |
| `DB_PORT` | no | `5432` | |
| `DB_NAME` | when `DB_HOST` set | `app` | |
| `DB_USER`, `DB_PASSWORD` | when `DB_HOST` set | — | |
| `USE_S3_MEDIA` | no | unset → local fs | Set `1` to store media on S3 via signed URLs. |
| `AWS_STORAGE_BUCKET_NAME` | when `USE_S3_MEDIA=1` | — | |
| `AWS_DEFAULT_REGION` | when `USE_S3_MEDIA=1` | `us-east-1` | |
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | local dev with S3 | — | In production, use the EC2 instance IAM role — do not set these. |
| `ENVIRONMENT_LABEL` | no | empty | Shown next to the admin title (e.g. `(staging)`). |
| `SITE_TITLE` | no | `Your Church Name` | Big title in the admin header. |
| `SITE_SHORT_TITLE` | no | `Admin` | Browser tab title prefix. |
| `LANGUAGE_CODE` | no | `pt-BR` | |
| `TIME_ZONE` | no | `America/Sao_Paulo` | |

---

## Domain model

The shipped app models the membership and operations of a Presbyterian-style church. Model class and field names are kept in Portuguese to preserve historical migrations and field-level domain semantics, but every Meta `verbose_name` is in English so the admin UI reads as English out of the box.

Headline entities (full diagram in [`cadastro/README.md`](cadastro/README.md)):

- **Person** — the central entity; full demographic and ecclesiastic state.
- **Family / Family Group** — household structure plus EBD/small-group affiliation.
- **Council Minute / Assembly Minute** — official documents with PDF attachments.
- **Baptism / Profession of Faith / Ordination** — life-cycle events on Person.
- **Entry / Removal** — eight subtypes covering every way a Person enters or leaves the roll (transfer, jurisdiction, request, age of majority, death, absence, discipline).
- **Class Diary / Attendance** — weekly attendance per class, supporting visitors.

---

## License

[BSD 3-Clause](LICENSE).

## Contributing

PRs welcome. Run `pytest` before opening one — all smoke tests must pass.

Issues and discussion: <https://github.com/YOUR-USERNAME/django-admin-based-solution-on-aws/issues>.
