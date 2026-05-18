# Power panel — Lambda

A single-page HTML UI that **starts and stops your EC2 + RDS** on demand. Lives
in a Lambda Function exposed via a [Function URL](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html)
with a simple shared-password gate.

The point: run your stack 9 hours a day, save ~60% on EC2/RDS hours, and never
have to log into the AWS Console for the most common chore.

## How it looks

```
┌──────────────────────────────────────────┐
│  Your Org · Control panel                │
│                                          │
│  EC2 (app-prod)          [stopped]       │
│  RDS (app-db)            [available]     │
│                                          │
│  [ Start everything ]  [ Stop everything ]
│  [ Start EC2 ]  [ Stop EC2 ]             │
│  [ Start RDS ]  [ Stop RDS ]             │
│                                          │
│  Last action: start EC2 — 12:31:04 UTC   │
└──────────────────────────────────────────┘
```

Authentication: a single password sent as `?p=` in the URL or in a form field.
Not enterprise-grade but plenty for a personal panel behind an obscure Function URL.

## Files

| File | Purpose |
|---|---|
| `lambda_function.py` | The Lambda handler. Self-contained: renders the HTML page, validates the password, drives `boto3.client('ec2')` and `boto3.client('rds')`. |
| `iam-policy.json` | Minimum IAM policy: start/stop a specific EC2 instance + start/stop a specific RDS instance + write CloudWatch logs. Edit the ARNs for your resources. |
| `iam-trust.json` | Trust policy so Lambda can assume the role. |

## Deploy

```bash
cd deploy/lambda-powerpanel

# Replace placeholders with your real ARNs first!
sed -i 's|123456789012|YOUR_ACCOUNT_ID|g; \
        s|i-0123456789abcdef0|YOUR_EC2_INSTANCE_ID|g; \
        s|sa-east-1|YOUR_REGION|g' iam-policy.json

# 1) Role
aws iam create-role \
    --role-name power-panel-role \
    --assume-role-policy-document file://iam-trust.json
aws iam put-role-policy \
    --role-name power-panel-role \
    --policy-name power-panel-inline \
    --policy-document file://iam-policy.json

# 2) Function (Python 3.12 runtime, no dependencies needed)
zip function.zip lambda_function.py
aws lambda create-function \
    --function-name app-powerpanel \
    --runtime python3.12 \
    --role arn:aws:iam::YOUR_ACCOUNT_ID:role/power-panel-role \
    --handler lambda_function.lambda_handler \
    --zip-file fileb://function.zip \
    --environment "Variables={ADMIN_PASSWORD=change-me,EC2_INSTANCE_ID=i-...,RDS_INSTANCE_ID=app-db,REGION=sa-east-1}"

# 3) Function URL (no AWS auth — handler validates password)
aws lambda create-function-url-config \
    --function-name app-powerpanel \
    --auth-type NONE
```

Open the printed URL with `?p=YOUR_PASSWORD` and you're done.

## Why a Lambda Function URL (and not API Gateway)?

- Function URLs are free.
- No API Gateway model — one less moving piece.
- A single Lambda is enough for the trickle of clicks a power panel sees.

## Why not use AWS Instance Scheduler?

Scheduler is great if you want a fixed schedule. We wanted **on-demand**: the
power panel still gets *scheduled* stops at 18h via EventBridge → Lambda invoke,
but starts are manual (open laptop → click → 30 seconds later you have prod).

## Security caveats

- The function URL has no AWS auth. Anyone who knows it can guess the password.
- The password is a single shared secret stored in `ADMIN_PASSWORD`. Rotate it
  occasionally. **Don't reuse passwords from anywhere else.**
- The IAM policy is scoped to **one** EC2 and **one** RDS — even if the Lambda
  is compromised, the blast radius is bounded.
- Function URLs support `AWS_IAM` auth — switch to that for a hardened deploy.
