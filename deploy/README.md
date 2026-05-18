# `deploy/` — AWS infrastructure

Everything needed to put this Django app on AWS:

```
deploy/
├── nginx/                # reverse proxy + Let's Encrypt + rate limiting
├── systemd/              # gunicorn (socket-activated) + RDS backup timer
├── scripts/              # pg_dump → S3 backup script
└── lambda-powerpanel/    # one-click HTML UI to start/stop EC2+RDS
```

## High-level architecture

```
                     ┌──────────────┐         ┌───────────────┐
   browser ──TLS───► │   nginx :443 │  ──UDS─►│  gunicorn     │
                     │ (deploy/nginx) │       │ (django app) │
                     └──────┬───────┘         └───────┬───────┘
                            │ Let's Encrypt           │
                            ▼                         │
                     /etc/letsencrypt/                ▼
                                            ┌──────────────────┐
                                            │  RDS Postgres 16 │  +
                                            │  pg_trgm extension│
                                            └──────────────────┘
                                                     │
                                                     ▼
                                            ┌──────────────────┐
                                            │ S3 (media + db   │
                                            │  backups buckets)│
                                            └──────────────────┘

   off-hours auto-shutdown:
   ┌──────────────────────────┐
   │ Lambda power panel       │ ──► EC2 start/stop  +  RDS start/stop
   │ (Function URL, HTML UI)  │
   └──────────────────────────┘
```

## Why this layout

- **One EC2 + one RDS** is plenty for organizations of a few thousand records. We routinely run on `t4g.small` + `db.t3.micro` for **~US$ 15/month** with the power panel scheduling off-hours shutdown.
- **socket activation** (gunicorn behind a systemd-managed UDS) means nginx can start before the app and the first request kicks off the workers.
- **pg_dump → S3 weekly** is defense-in-depth on top of the RDS automated 7-day backups — keeps you covered if you accidentally delete the RDS instance.
- **The power panel** is a 200-line Lambda that exposes a single HTML page protected by a shared password. The whole point is to avoid the AWS console for the most common chore (turning prod off at night).

## Provisioning recipe

See [`../docs/aws-setup.md`](../docs/aws-setup.md) for the CLI-driven step-by-step that creates everything from scratch.

## Deploy a code change

The simplest pattern (no CI required):

```bash
ssh ubuntu@your-host
cd /home/ubuntu/django-app
git pull
.venv/bin/pip install -r requirements.txt   # if deps changed
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart django-app
```

For automation, the same flow fits cleanly into a single bash script invoked over SSH from a developer laptop or from GitHub Actions.

## File reference

### `nginx/`
- `django-app.conf` — server block: TLS termination, `/static/`, `/media/` proxy, gzip, basic security headers, reverse proxy to the UDS.
- `ratelimit.conf` — shared `limit_req_zone` definitions (login throttling).

### `systemd/`
- `django-app.socket` — listens on `/run/django-app.sock`.
- `django-app.service` — starts gunicorn on demand. `EnvironmentFile=/etc/django-app.env`.
- `backup-rds.service` — runs the pg_dump → S3 script.
- `backup-rds.timer` — weekly schedule.

### `scripts/`
- `backup-rds.sh` — wraps `pg_dump -Fc` and `aws s3 cp` with a unique date-stamped key; logs to syslog so monitoring can alert on missing runs.

### `lambda-powerpanel/`
See [`lambda-powerpanel/README.md`](lambda-powerpanel/README.md).
