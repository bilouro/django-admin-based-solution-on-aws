#!/bin/bash
# Backup do RDS pyigreja → S3 app-db-backups
# Usa pg_dump --format=custom (compressed binary) pra restore granular
# Env vars vem de /etc/pyigreja.env (DB_HOST, DB_USER, DB_PASSWORD, DB_NAME)
set -euo pipefail

source /etc/pyigreja.env

TS=$(date -u +%Y-%m-%dT%H%M%SZ)
TMPFILE=$(mktemp /tmp/pyigreja-XXXXXX.dump)
LOGTAG=app-backup

cleanup() { rm -f "$TMPFILE"; }
trap cleanup EXIT

logger -t "$LOGTAG" "starting backup at $TS"

# pg_dump em formato custom (compressed, binary, permite restore seletivo)
PGPASSWORD="$DB_PASSWORD" pg_dump \
  -h "$DB_HOST" \
  -U "$DB_USER" \
  -d "$DB_NAME" \
  --format=custom \
  --compress=6 \
  --no-owner \
  --no-acl \
  --file="$TMPFILE"

SIZE=$(stat -c %s "$TMPFILE")
logger -t "$LOGTAG" "dump ok size=${SIZE} bytes"

# Upload com IAM role (sem creds)
aws s3 cp "$TMPFILE" "s3://app-db-backups/pyigreja-${TS}.dump" \
  --region sa-east-1 \
  --storage-class STANDARD_IA \
  --metadata "generated-by=backup-rds.sh,source-host=$(hostname),db=$DB_NAME"

logger -t "$LOGTAG" "upload ok s3://app-db-backups/pyigreja-${TS}.dump"
