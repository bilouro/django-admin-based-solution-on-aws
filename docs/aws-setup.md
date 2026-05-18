# AWS setup — from zero

Step-by-step to provision the AWS resources this app expects. CLI-driven (you
can equivalently use the Console). Pick a region close to your users —
examples use `us-east-1` but every command is region-agnostic.

> **Cost expectation**: with the power panel (off-hours auto-shutdown), the
> whole stack runs around **US$ 15–20 / month** for a small organization.
> Without the power panel, ~US$ 30/month.

## Prerequisites

- An AWS account.
- AWS CLI v2 installed and configured (`aws configure`).
- An SSH key pair for EC2 access.
- A domain name (optional but recommended; `nip.io` works for testing).

## 1. VPC & networking

For most users the **default VPC** is fine. Verify it exists:

```bash
aws ec2 describe-vpcs --filters Name=is-default,Values=true \
    --query 'Vpcs[0].VpcId' --output text
```

## 2. Security groups

Two security groups: one for the EC2 (web + SSH), one for the RDS (Postgres
from EC2 only).

```bash
# Web SG
WEB_SG=$(aws ec2 create-security-group \
    --group-name app-web --description "Django app web" \
    --query 'GroupId' --output text)

aws ec2 authorize-security-group-ingress --group-id $WEB_SG \
    --protocol tcp --port 443 --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --group-id $WEB_SG \
    --protocol tcp --port 80 --cidr 0.0.0.0/0   # required for Let's Encrypt http-01
aws ec2 authorize-security-group-ingress --group-id $WEB_SG \
    --protocol tcp --port 22 --cidr YOUR_IP/32  # SSH from your IP only

# DB SG (only from web SG)
DB_SG=$(aws ec2 create-security-group \
    --group-name app-db --description "RDS Postgres for app" \
    --query 'GroupId' --output text)

aws ec2 authorize-security-group-ingress --group-id $DB_SG \
    --protocol tcp --port 5432 --source-group $WEB_SG
```

## 3. EC2 instance

```bash
aws ec2 run-instances \
    --image-id ami-0c7217cdde317cfec \  # Ubuntu 22.04 LTS in us-east-1
    --instance-type t4g.small \          # or t3.micro for free tier
    --key-name your-keypair \
    --security-group-ids $WEB_SG \
    --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=app-prod}]' \
    --block-device-mappings '[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":20,"VolumeType":"gp3"}}]'
```

Note the InstanceId in the response.

Install Python 3.11 on the EC2:

```bash
ssh ubuntu@your-host
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt-get update -qq
sudo apt-get install -y python3.11 python3.11-venv python3.11-dev libpq-dev build-essential nginx certbot python3-certbot-nginx
```

## 4. RDS Postgres

```bash
aws rds create-db-instance \
    --db-instance-identifier app-db \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --engine-version 16 \
    --master-username dbadmin \
    --master-user-password "$(openssl rand -base64 24)" \  # SAVE THIS
    --allocated-storage 20 \
    --storage-type gp3 \
    --vpc-security-group-ids $DB_SG \
    --backup-retention-period 7 \
    --no-publicly-accessible \
    --enable-cloudwatch-logs-exports '["postgresql"]'
```

When `--no-publicly-accessible` is set you must reach the RDS via the EC2 (SSH
tunnel for local dev).

Create the app database and a dedicated user once the instance is `available`:

```bash
psql -h $RDS_ENDPOINT -U dbadmin -d postgres -c \
    "CREATE DATABASE app;"
psql -h $RDS_ENDPOINT -U dbadmin -d app -c \
    "CREATE EXTENSION IF NOT EXISTS pg_trgm;"
```

## 5. S3 buckets

```bash
# Media bucket — private, versioned
aws s3api create-bucket --bucket your-media-bucket
aws s3api put-public-access-block --bucket your-media-bucket \
    --public-access-block-configuration "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
aws s3api put-bucket-versioning --bucket your-media-bucket \
    --versioning-configuration Status=Enabled

# DB backups bucket — private with lifecycle to glacier after 90d
aws s3api create-bucket --bucket your-db-backups
aws s3api put-public-access-block --bucket your-db-backups \
    --public-access-block-configuration "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

## 6. EC2 IAM role for S3

```bash
# Trust policy
cat > /tmp/ec2-trust.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Service": "ec2.amazonaws.com"},
    "Action": "sts:AssumeRole"
  }]
}
EOF

# Permissions: only the two buckets, only the needed actions
cat > /tmp/s3-policy.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket"],
    "Resource": [
      "arn:aws:s3:::your-media-bucket",
      "arn:aws:s3:::your-media-bucket/*",
      "arn:aws:s3:::your-db-backups",
      "arn:aws:s3:::your-db-backups/*"
    ]
  }]
}
EOF

aws iam create-role --role-name app-ec2-role \
    --assume-role-policy-document file:///tmp/ec2-trust.json
aws iam put-role-policy --role-name app-ec2-role \
    --policy-name s3-access --policy-document file:///tmp/s3-policy.json
aws iam create-instance-profile --instance-profile-name app-ec2-profile
aws iam add-role-to-instance-profile \
    --instance-profile-name app-ec2-profile --role-name app-ec2-role

# Attach to the EC2
aws ec2 associate-iam-instance-profile \
    --instance-id i-... \
    --iam-instance-profile Name=app-ec2-profile
```

## 7. Deploy the app

See [`deploy/README.md`](../deploy/README.md) — short version:

```bash
ssh ubuntu@your-host
git clone https://github.com/YOUR-USERNAME/django-admin-based-solution-on-aws.git django-app
cd django-app
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt

sudo tee /etc/django-app.env > /dev/null <<EOF
DJANGO_SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(50))")
DJANGO_DEBUG=0
ALLOWED_HOSTS=your-domain.example.com
CSRF_TRUSTED_ORIGINS=https://your-domain.example.com
DB_HOST=<RDS endpoint>
DB_NAME=app
DB_USER=dbadmin
DB_PASSWORD=...
USE_S3_MEDIA=1
AWS_STORAGE_BUCKET_NAME=your-media-bucket
AWS_DEFAULT_REGION=us-east-1
EOF
sudo chmod 640 /etc/django-app.env
sudo chown root:www-data /etc/django-app.env

sudo cp deploy/nginx/django-app.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/django-app.conf /etc/nginx/sites-enabled/
sudo cp deploy/systemd/django-app.{service,socket} /etc/systemd/system/

# Initial migration + static
sudo bash -c "set -a; source /etc/django-app.env; cd /home/ubuntu/django-app && \
    .venv/bin/python manage.py migrate && \
    .venv/bin/python manage.py collectstatic --noinput && \
    .venv/bin/python manage.py createsuperuser"

sudo systemctl enable --now django-app.socket
sudo systemctl restart nginx
```

## 8. TLS with Let's Encrypt

```bash
sudo certbot --nginx -d your-domain.example.com
```

Certbot edits the nginx config in place to add `listen 443 ssl;` and the cert paths.

## 9. (Optional) Power panel

See [`deploy/lambda-powerpanel/README.md`](../deploy/lambda-powerpanel/README.md).

## 10. (Optional) Weekly DB backup

```bash
sudo cp deploy/systemd/backup-rds.{service,timer} /etc/systemd/system/
sudo cp deploy/scripts/backup-rds.sh /usr/local/bin/
sudo chmod +x /usr/local/bin/backup-rds.sh
sudo systemctl enable --now backup-rds.timer
```
