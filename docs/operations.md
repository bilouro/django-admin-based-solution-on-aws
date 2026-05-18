# Operations runbook

## Logs

The app runs as a systemd unit, so all logs go to the journal.

```bash
# tail live
sudo journalctl -u django-app -f

# last 100 lines
sudo journalctl -u django-app -n 100

# only errors since today
sudo journalctl -u django-app -p err --since today

# nginx access / error
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

Common signals:

| Symptom | First thing to check |
|---|---|
| 502 from nginx | `sudo systemctl status django-app` — is gunicorn running? |
| 504 timeout on a large export | gunicorn `--timeout` (default 60s); bump to 300 in `django-app.service` |
| 500 with `OperationalError: server closed the connection` | RDS is stopped (power panel) or restarting |
| Slow first request after idle | gunicorn workers cold-started by socket activation — expected |
| `must be owner of table` during migrate | run `migrate` as the RDS master user, not the runtime user |

## Backups

Two layers of defense:

1. **RDS automated daily snapshots** with 7-day retention (set during `create-db-instance`). Restore via the AWS Console or `aws rds restore-db-instance-to-point-in-time`.
2. **Weekly `pg_dump -Fc` to S3** via the bundled systemd timer. Lives in `your-db-backups` bucket. Keeps you covered if you accidentally drop the RDS instance entirely (snapshots get deleted with their parent).

Both layers are independent — losing one does not affect the other.

### Trigger the weekly backup manually

```bash
sudo systemctl start backup-rds.service
sudo journalctl -u backup-rds -n 50
```

### Restore from a pg_dump

```bash
aws s3 cp s3://your-db-backups/app-2026-05-16.dump /tmp/
pg_restore -h $RDS_HOST -U dbadmin -d app /tmp/app-2026-05-16.dump
```

## Database

### Connect via SSH tunnel (RDS is private)

```bash
ssh -i deploy-key.pem -fN -L 15432:$RDS_HOST:5432 ubuntu@your-host
psql -h localhost -p 15432 -U dbadmin -d app
```

### Index analysis

See [`db-indexes.md`](db-indexes.md) for the rationale behind each non-default
index and how to refresh `ANALYZE` after large data changes.

## Off-hours auto-shutdown

The Lambda power panel ([`deploy/lambda-powerpanel/`](../deploy/lambda-powerpanel/))
has a companion EventBridge rule that invokes it with `action=stop_all` at a
fixed time each weekday. Start is manual.

To check the current state:

```bash
aws ec2 describe-instances --instance-ids i-... \
    --query 'Reservations[0].Instances[0].State.Name' --output text

aws rds describe-db-instances --db-instance-identifier app-db \
    --query 'DBInstances[0].DBInstanceStatus' --output text
```

## Static files / `collectstatic`

After every deploy that adds an admin plugin or upgrades Django:

```bash
sudo bash -c "set -a; source /etc/django-app.env; \
    cd /home/ubuntu/django-app && \
    .venv/bin/python manage.py collectstatic --noinput --clear"
sudo systemctl restart django-app
```

Easy to forget. Symptom of skipping it: theme toggle renders three buttons
instead of a dropdown, broken SVG icons (`☐` squares) in the admin, mobile
layout overflow.

## SSL renewal

`certbot.timer` ships enabled by default on Ubuntu. Verify:

```bash
sudo systemctl list-timers certbot
sudo certbot renew --dry-run
```

## Common one-liners

```bash
# Drop into a Django shell against prod data (read-only by convention)
sudo bash -c "set -a; source /etc/django-app.env; cd /home/ubuntu/django-app && \
    .venv/bin/python manage.py shell"

# Apply a single new migration without touching others
sudo bash -c "set -a; source /etc/django-app.env; cd /home/ubuntu/django-app && \
    export DB_USER=dbadmin DB_PASSWORD=... && \
    .venv/bin/python manage.py migrate cadastro 0008"

# Run pytest against a real (test_app) DB on the EC2
sudo bash -c "set -a; source /etc/django-app.env; cd /home/ubuntu/django-app && \
    .venv/bin/pytest tests/ -q"
```
