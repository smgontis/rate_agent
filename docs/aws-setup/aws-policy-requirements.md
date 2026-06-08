# AWS Policy & Resource Requirements — LAI-1393 Rate Extraction Agent

**Date:** 2026-04-28  
**Requester:** sm_gontis@exlservice.com  
**Account:** 585390368961  
**Region:** us-east-1

Hand this document to your AWS admin team. They need to:
1. Create all resources listed in **Section 1**
2. Create the IAM policy in **Section 2** and attach it to the SSO role

---

## Section 1 — Resources to Create

### 1.1 S3 Bucket — one bucket, session-scoped folders

**Bucket name:** `exl-genai-RateExtractionAgent`

**Folder structure per session:**
```
exl-genai-RateExtractionAgent/
  {thread_id}/
    inputs/
      rate-card.pdf
      supplementary-factors.xlsx
    outputs/
      rate-card_age_duration_20260428120000.csv
```

Everything for a session lives under one `{thread_id}/` prefix. Inputs uploaded by the browser go into `{thread_id}/inputs/`. The agent's exported CSV goes into `{thread_id}/outputs/`. No cross-session data leakage by design.

**Required bucket settings:**
- Block all public access: **ON**
- Versioning: OFF
- Server-side encryption: SSE-S3 (AES-256)

**CORS configuration** (required — browser uploads directly to S3 via presigned PUT URL):

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["PUT"],
    "AllowedOrigins": [
      "http://localhost:3000",
      "https://your-production-domain.com"
    ],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 3000
  }
]
```

---

### 1.2 Aurora PostgreSQL (Serverless v2)

**Cluster identifier:** `exl-genai-RateExtractionAgent-db`

| Setting | Value |
|---|---|
| Engine | Aurora PostgreSQL |
| Engine version | 16.x (latest) |
| Capacity type | Serverless v2 |
| Min ACU | 0.5 |
| Max ACU | 4 |
| Master username | `agentuser` |
| Initial database | `agentdb` |
| Multi-AZ | Optional (single instance fine for dev) |
| Public accessibility | Yes (or VPC with bastion — see note below) |

> **Connectivity note:** The backend currently runs locally (`localhost:8123`) and via Docker Compose. For the connection to work, either make the cluster publicly accessible (with security group allowing port 5432 from your IP/ECS) or set up a VPC with appropriate routing. For dev, publicly accessible + IP-restricted security group is the simplest path.

**Connection string format** (put in `backend/.env` and `backend/.env.docker`):
```
DATABASE_URL=postgresql://agentuser:{password}@{cluster-endpoint}:5432/agentdb
```

---

### 1.3 Bedrock Model Access

Request access in AWS Console → **Bedrock → Model access → Manage model access**:

| Model | Model ID | Why needed |
|---|---|---|
| Claude Sonnet 4.6 | `anthropic.claude-sonnet-4-6` | Primary LLM — plan generation, format identification, column assignment |
| Claude Haiku 4.5 | `anthropic.claude-haiku-4-5` | Optional fallback for cheaper tool-dispatch rounds |

**If direct model IDs are unavailable**, use cross-region inference profiles instead:
- `us.anthropic.claude-sonnet-4-6-20251101-v1:0`
- `us.anthropic.claude-haiku-4-5-20251001-v1:0`

Set whichever ID works as `BEDROCK_MODEL_ID` in `backend/.env`.

---

### 1.4 Secrets Manager (Optional — recommended for production)

| Secret name | Contents |
|---|---|
| `exl-genai-RateExtractionAgent-config` | JSON: `{ "DATABASE_URL": "...", "BUCKET_NAME": "exl-genai-RateExtractionAgent", "BEDROCK_MODEL_ID": "..." }` |

---

## Section 2 — IAM Policy to Create and Attach

**Policy name:** `exl-genai-RateExtractionAgent-policy`

**Attach to SSO permission set:**
```
AWSReservedSSO_UC_585390368961_LDS_Developer_1d821cbc03d90e82
```

### Policy Document

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "S3SessionBucket",
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:HeadObject",
        "s3:DeleteObject",
        "s3:ListBucket",
        "s3:GetBucketLocation"
      ],
      "Resource": [
        "arn:aws:s3:::exl-genai-RateExtractionAgent",
        "arn:aws:s3:::exl-genai-RateExtractionAgent/*"
      ]
    },
    {
      "Sid": "BedrockInvokeModels",
      "Effect": "Allow",
      "Action": [
        "bedrock:InvokeModel",
        "bedrock:InvokeModelWithResponseStream"
      ],
      "Resource": [
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-sonnet-4-6",
        "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-haiku-4-5",
        "arn:aws:bedrock:us-east-1:585390368961:inference-profile/us.anthropic.claude-sonnet-4-6-20251101-v1:0",
        "arn:aws:bedrock:us-east-1:585390368961:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0"
      ]
    },
    {
      "Sid": "AuroraConnect",
      "Effect": "Allow",
      "Action": [
        "rds-db:connect"
      ],
      "Resource": [
        "arn:aws:rds-db:us-east-1:585390368961:dbuser:*/agentuser"
      ]
    },
    {
      "Sid": "AuroraDescribe",
      "Effect": "Allow",
      "Action": [
        "rds:DescribeDBClusters",
        "rds:DescribeDBInstances"
      ],
      "Resource": [
        "arn:aws:rds:us-east-1:585390368961:cluster:exl-genai-RateExtractionAgent-db",
        "arn:aws:rds:us-east-1:585390368961:db:exl-genai-RateExtractionAgent-db-*"
      ]
    },
    {
      "Sid": "SecretsManagerReadConfig",
      "Effect": "Allow",
      "Action": [
        "secretsmanager:GetSecretValue",
        "secretsmanager:DescribeSecret"
      ],
      "Resource": [
        "arn:aws:secretsmanager:us-east-1:585390368961:secret:exl-genai-RateExtractionAgent-config*"
      ]
    }
  ]
}
```

---

## Section 3 — What Changes in the Code Once Resources Are Ready

Once the admin provides the Aurora connection string and confirms the policy is attached, these are the exact changes I will make:

| File | Change |
|---|---|
| `backend/.env` | Set `BUCKET_NAME=exl-genai-RateExtractionAgent`, remove `INPUT_BUCKET`/`OUTPUT_BUCKET` split, set `DATABASE_URL`, set `BEDROCK_MODEL_ID` |
| `backend/.env.docker` | **Create this file** (currently missing — docker backend starts with zero env vars) |
| `backend/src/agent/tools/s3.py` | Change key paths from `uploads/{uuid}/{filename}` to `{thread_id}/inputs/{filename}` and outputs to `{thread_id}/outputs/{filename}` |
| `backend/main.py` | Pass `thread_id` into presigned URL generation so keys are session-scoped |
| `backend/src/db/connection.py` | No changes needed — already uses `DATABASE_URL` env var |
| `docker-compose.yml` | Keep local postgres for offline dev; add `AWS_PROFILE=dev` to backend service |

---

## Section 4 — Summary Checklist for Admin

- [ ] Create S3 bucket `exl-genai-RateExtractionAgent` with CORS config above
- [ ] Create Aurora Serverless v2 cluster `exl-genai-RateExtractionAgent-db` (PostgreSQL 16)
- [ ] Make cluster endpoint reachable from dev machine (public + security group or VPN)
- [ ] Share the connection string: `postgresql://agentuser:{password}@{endpoint}:5432/agentdb`
- [ ] Request Bedrock model access for Claude Sonnet 4.6 (and optionally Haiku 4.5)
- [ ] Create IAM policy `exl-genai-RateExtractionAgent-policy` using the JSON in Section 2
- [ ] Attach policy to SSO permission set `AWSReservedSSO_UC_585390368961_LDS_Developer_1d821cbc03d90e82`
- [ ] (Optional) Create Secrets Manager secret `exl-genai-RateExtractionAgent-config`
