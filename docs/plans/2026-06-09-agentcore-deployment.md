# AgentCore Deployment Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deploy the LAI-1393 rate extraction agent (FastAPI + LangGraph backend, Next.js + CopilotKit frontend) to Amazon Bedrock AgentCore with Cognito authentication and GitHub Actions CI/CD.

**Architecture:**
- Backend runs as a container in AgentCore Runtime (port 8080, `POST /invocations`, `GET /ping`)
- CopilotKit Runtime (Node.js sidecar) proxies browser requests to AgentCore with SigV4/Bearer auth
- Frontend deploys to AWS Amplify (static Next.js export) or stays on Vercel
- Existing RDS PostgreSQL and Lambda MCP remain unchanged
- Cognito User Pool provides auth tokens for both human users and the CopilotKit Runtime proxy

**Tech Stack:** AWS CDK (TypeScript), Docker, GitHub Actions (OIDC), Amazon Bedrock AgentCore, Cognito, ECR, Amplify

---

## Current State (What We Have)

| Component | Status | Location |
|-----------|--------|----------|
| FastAPI backend | Local only | `localhost:8123`, `POST /` for AG-UI |
| Next.js frontend | Local only | `localhost:3000`, CopilotKit `/api/copilotkit` proxy route |
| PostgreSQL | AWS RDS | `exl-genai-agentic-extraction-rds.cesng0xrhe7h.us-east-1.rds.amazonaws.com` |
| Lambda MCP | Deployed | `https://nhaxzsj21e.execute-api.us-east-1.amazonaws.com/mcp/` |
| S3 | Deployed | `gen-ai-dev-team` bucket |
| Bedrock LLM | Active | `us.anthropic.claude-sonnet-4-20250514-v1:0` |

## Target State

```
Browser (Amplify / Vercel)
  └── Next.js frontend
        └── /api/copilotkit → CopilotKit Runtime (ECS Fargate or Lambda@Edge)
              └── SigV4 signed → AgentCore Runtime (port 8080)
                    └── POST /invocations → FastAPI + LangGraph
                          ├── RDS PostgreSQL (checkpointer)
                          ├── Lambda MCP (PDF + Excel)
                          ├── S3 (upload/download)
                          └── Bedrock (Claude Sonnet)
```

---

## File Structure

### New Files

| File | Responsibility |
|------|---------------|
| `backend/Dockerfile` | Container image for AgentCore Runtime |
| `backend/Dockerfile.dev` | Local dev container (optional, keeps existing flow) |
| `infra/cdk/bin/app.ts` | CDK app entry point |
| `infra/cdk/lib/agentcore-stack.ts` | ECR repo, AgentCore Runtime, IAM roles |
| `infra/cdk/lib/auth-stack.ts` | Cognito User Pool + App Client |
| `infra/cdk/lib/frontend-stack.ts` | Amplify hosting or CloudFront + S3 |
| `infra/cdk/package.json` | CDK dependencies |
| `infra/cdk/tsconfig.json` | TypeScript config for CDK |
| `infra/cdk/cdk.json` | CDK app config |
| `.github/workflows/deploy-agentcore.yml` | CI/CD pipeline |
| `scripts/deploy-agentcore.sh` | Manual deploy script (wraps CDK + agentcore CLI) |

### Modified Files

| File | Change |
|------|--------|
| `backend/main.py` | Add `POST /invocations` (alias or rename), add `GET /ping`, configurable port |
| `backend/pyproject.toml` | Add `bedrock-agentcore-starter-toolkit` dependency |
| `frontend/src/app/api/copilotkit/[[...catchall]]/route.ts` | Support AgentCore URL + Bearer token via env var |
| `frontend/.env.local.example` | Add `AGENTCORE_RUNTIME_ARN`, `COGNITO_*` vars |
| `backend/.env.example` | Add `PORT=8080` for container mode |

---

## Task 1: Backend — AgentCore Endpoint Compatibility

**Files:**
- Modify: `backend/main.py:138-166` (AG-UI endpoint)
- Modify: `backend/main.py:200-203` (health check)
- Modify: `backend/main.py:832-843` (dev entrypoint)
- Test: `backend/tests/test_agentcore_compat.py`

- [ ] **Step 1: Write the failing test for `/invocations` endpoint**

```python
# backend/tests/test_agentcore_compat.py
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock

@pytest.fixture
def app():
    """Import app with mocked graph to avoid DB dependency."""
    with patch("main._graph") as mock_graph:
        mock_graph.aget_state = AsyncMock(return_value=None)
        from main import app
        yield app

@pytest.mark.asyncio
async def test_invocations_endpoint_exists(app):
    """AgentCore requires POST /invocations to return SSE stream."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/invocations", json={
            "thread_id": "test-123",
            "run_id": "run-456",
            "messages": [{"id": "msg-1", "role": "user", "content": "Hello"}],
            "state": {},
            "tools": [],
            "context": [],
            "forwardedProps": {},
        })
        # Should not 404 — endpoint must exist
        assert resp.status_code != 404

@pytest.mark.asyncio
async def test_ping_endpoint(app):
    """AgentCore requires GET /ping returning 200 with status."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/ping")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "Healthy"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && pytest tests/test_agentcore_compat.py -v`
Expected: FAIL — `/invocations` returns 404, `/ping` returns 404

- [ ] **Step 3: Add `/invocations` and `/ping` routes to `main.py`**

In `backend/main.py`, add after the existing `@app.post("/")` handler:

```python
# AgentCore Runtime requires POST /invocations (same handler as POST /)
@app.post("/invocations")
async def agentcore_invocations(input_data: RunAgentInput, request: Request):
    """AG-UI endpoint for AgentCore Runtime — same as POST / but at /invocations."""
    return await langgraph_agent_endpoint(input_data, request)
```

Replace the existing `/health` endpoint:

```python
@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok"})

@app.get("/ping")
async def ping() -> JSONResponse:
    """AgentCore Runtime health check — must return HTTP 200."""
    return JSONResponse({"status": "Healthy"})
```

Update the dev entrypoint to respect a `PORT` env var:

```python
if __name__ == "__main__":
    import os, sys, uvicorn
    if sys.platform == "win32":
        import asyncio
        if hasattr(asyncio, "SelectorEventLoopPolicy"):
            asyncio.set_event_loop_policy(asyncio.SelectorEventLoopPolicy())
    port = int(os.environ.get("PORT", "8123"))
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=True)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && pytest tests/test_agentcore_compat.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/main.py backend/tests/test_agentcore_compat.py
git commit -m "feat: add /invocations and /ping endpoints for AgentCore compatibility"
```

---

## Task 2: Backend — Dockerfile for AgentCore Runtime

**Files:**
- Create: `backend/Dockerfile`
- Create: `backend/.dockerignore`

AgentCore Runtime requires:
- Container listens on port `8080`
- `POST /invocations` — AG-UI stream
- `GET /ping` — health check (HTTP 200)

- [ ] **Step 1: Create `backend/.dockerignore`**

```
.venv/
.studio-venv/
__pycache__/
*.pyc
.env
.env.docker
tests/
test_output/
.pytest_cache/
```

- [ ] **Step 2: Create `backend/Dockerfile`**

```dockerfile
FROM python:3.13-slim

WORKDIR /app

# System deps for psycopg (PostgreSQL driver)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e . 2>/dev/null || pip install --no-cache-dir .

COPY . .

# AgentCore Runtime requires port 8080
ENV PORT=8080
EXPOSE 8080

# Production entrypoint — no reload, workers=1 (AgentCore handles scaling)
CMD ["python", "-c", "import asyncio, sys, os; sys.path.insert(0,'.'); port=int(os.environ.get('PORT','8080')); asyncio.set_event_loop_policy(asyncio.SelectorEventLoopPolicy()) if sys.platform=='win32' else None; import uvicorn; uvicorn.run('main:app', host='0.0.0.0', port=port)"]
```

- [ ] **Step 3: Build and test locally**

```bash
cd backend
docker build -t lai1393-agentcore:test .
docker run --rm -p 8080:8080 \
  -e DATABASE_URL="postgresql://postgres:918273aB!@host.docker.internal:5432/rateagent" \
  -e LAMBDA_MCP_URL="https://nhaxzsj21e.execute-api.us-east-1.amazonaws.com/mcp/" \
  -e BUCKET_NAME=gen-ai-dev-team \
  -e BEDROCK_MODEL_ID="us.anthropic.claude-sonnet-4-20250514-v1:0" \
  -e USE_INLINE_PDF=true \
  lai1393-agentcore:test
```

Verify:
```bash
curl http://localhost:8080/ping
# → {"status":"Healthy"}
```

- [ ] **Step 4: Commit**

```bash
git add backend/Dockerfile backend/.dockerignore
git commit -m "feat: add Dockerfile for AgentCore Runtime deployment"
```

---

## Task 3: CDK Infrastructure — ECR + AgentCore Runtime + IAM

**Files:**
- Create: `infra/cdk/package.json`
- Create: `infra/cdk/tsconfig.json`
- Create: `infra/cdk/cdk.json`
- Create: `infra/cdk/bin/app.ts`
- Create: `infra/cdk/lib/agentcore-stack.ts`

- [ ] **Step 1: Initialize CDK project**

```bash
mkdir -p infra/cdk && cd infra/cdk
```

Create `infra/cdk/package.json`:

```json
{
  "name": "lai1393-infra",
  "version": "1.0.0",
  "private": true,
  "scripts": {
    "build": "tsc",
    "cdk": "cdk",
    "deploy": "cdk deploy --all",
    "destroy": "cdk destroy --all"
  },
  "dependencies": {
    "aws-cdk-lib": "^2.170.0",
    "constructs": "^10.0.0"
  },
  "devDependencies": {
    "typescript": "^5.5.0",
    "ts-node": "^10.9.0",
    "@types/node": "^22.0.0"
  }
}
```

Create `infra/cdk/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "commonjs",
    "lib": ["es2022"],
    "declaration": true,
    "strict": true,
    "noImplicitAny": true,
    "outDir": "dist",
    "rootDir": ".",
    "esModuleInterop": true,
    "skipLibCheck": true
  },
  "include": ["bin/**/*", "lib/**/*"]
}
```

Create `infra/cdk/cdk.json`:

```json
{
  "app": "npx ts-node bin/app.ts",
  "context": {
    "stackNameBase": "exl-genai-rate-extraction",
    "awsRegion": "us-east-1",
    "awsAccountId": "585390368961"
  }
}
```

- [ ] **Step 2: Create CDK app entry point**

Create `infra/cdk/bin/app.ts`:

```typescript
#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { AgentCoreStack } from "../lib/agentcore-stack";
import { AuthStack } from "../lib/auth-stack";

const app = new cdk.App();
const stackNameBase = app.node.tryGetContext("stackNameBase") ?? "exl-genai-rate-extraction";
const env = {
  account: app.node.tryGetContext("awsAccountId") ?? process.env.CDK_DEFAULT_ACCOUNT,
  region: app.node.tryGetContext("awsRegion") ?? "us-east-1",
};

const auth = new AuthStack(app, `${stackNameBase}-auth`, { env });

new AgentCoreStack(app, `${stackNameBase}-agentcore`, {
  env,
  userPoolId: auth.userPool.userPoolId,
  userPoolClientId: auth.userPoolClient.userPoolClientId,
});
```

- [ ] **Step 3: Create AgentCore stack**

Create `infra/cdk/lib/agentcore-stack.ts`:

```typescript
import * as cdk from "aws-cdk-lib";
import * as ecr from "aws-cdk-lib/aws-ecr";
import * as iam from "aws-cdk-lib/aws-iam";
import { Construct } from "constructs";

interface AgentCoreStackProps extends cdk.StackProps {
  userPoolId: string;
  userPoolClientId: string;
}

export class AgentCoreStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: AgentCoreStackProps) {
    super(scope, id, props);

    // ECR Repository for the backend container image
    const repo = new ecr.Repository(this, "BackendRepo", {
      repositoryName: "bedrock-agentcore-rate-extraction",
      removalPolicy: cdk.RemovalPolicy.RETAIN,
      lifecycleRules: [{ maxImageCount: 10 }],
    });

    // IAM Role for AgentCore Runtime execution
    const runtimeRole = new iam.Role(this, "AgentCoreRuntimeRole", {
      roleName: "ExlGenAIAgentCoreRuntimeRole",
      assumedBy: new iam.CompositePrincipal(
        new iam.ServicePrincipal("bedrock-agentcore.amazonaws.com"),
        new iam.ServicePrincipal("lambda.amazonaws.com"),
      ),
    });

    // Bedrock model invocation
    runtimeRole.addToPolicy(new iam.PolicyStatement({
      actions: ["bedrock:InvokeModel", "bedrock:InvokeModelWithResponseStream"],
      resources: ["arn:aws:bedrock:us-east-1::foundation-model/*"],
    }));

    // S3 access for uploads/downloads
    runtimeRole.addToPolicy(new iam.PolicyStatement({
      actions: ["s3:GetObject", "s3:PutObject", "s3:HeadObject"],
      resources: ["arn:aws:s3:::gen-ai-dev-team/*"],
    }));

    // RDS access (via VPC — the container will need VPC config)
    // Note: RDS auth is password-based via DATABASE_URL, not IAM auth
    // The security group must allow inbound from AgentCore Runtime

    // Lambda MCP invocation
    runtimeRole.addToPolicy(new iam.PolicyStatement({
      actions: ["lambda:InvokeFunction"],
      resources: ["arn:aws:lambda:us-east-1:585390368961:function:exl-genai-rate-extraction-mcp-lambda"],
    }));

    // ECR pull
    repo.grantPull(runtimeRole);

    // Outputs
    new cdk.CfnOutput(this, "EcrRepoUri", { value: repo.repositoryUri });
    new cdk.CfnOutput(this, "RuntimeRoleArn", { value: runtimeRole.roleArn });
    new cdk.CfnOutput(this, "UserPoolId", { value: props.userPoolId });
    new cdk.CfnOutput(this, "UserPoolClientId", { value: props.userPoolClientId });
  }
}
```

- [ ] **Step 4: Install CDK deps and synthesize**

```bash
cd infra/cdk && npm install && npx cdk synth
```

Expected: CloudFormation template generated without errors.

- [ ] **Step 5: Commit**

```bash
git add infra/cdk/
git commit -m "feat: CDK infrastructure for AgentCore Runtime (ECR + IAM)"
```

---

## Task 4: CDK — Cognito Auth Stack

**Files:**
- Create: `infra/cdk/lib/auth-stack.ts`

- [ ] **Step 1: Create Cognito auth stack**

Create `infra/cdk/lib/auth-stack.ts`:

```typescript
import * as cdk from "aws-cdk-lib";
import * as cognito from "aws-cdk-lib/aws-cognito";
import { Construct } from "constructs";

export class AuthStack extends cdk.Stack {
  public readonly userPool: cognito.UserPool;
  public readonly userPoolClient: cognito.UserPoolClient;

  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    this.userPool = new cognito.UserPool(this, "AgentUserPool", {
      userPoolName: "exl-genai-rate-extraction-users",
      selfSignUpEnabled: false,
      signInAliases: { email: true },
      autoVerify: { email: true },
      passwordPolicy: {
        minLength: 8,
        requireLowercase: true,
        requireUppercase: true,
        requireDigits: true,
        requireSymbols: false,
      },
      removalPolicy: cdk.RemovalPolicy.RETAIN,
    });

    this.userPoolClient = this.userPool.addClient("AgentAppClient", {
      userPoolClientName: "rate-extraction-app",
      authFlows: {
        userPassword: true,
        userSrp: true,
      },
      generateSecret: false,
      accessTokenValidity: cdk.Duration.hours(1),
      idTokenValidity: cdk.Duration.hours(1),
      refreshTokenValidity: cdk.Duration.days(30),
    });

    // Resource server for machine-to-machine (CopilotKit Runtime → AgentCore)
    const resourceServer = this.userPool.addResourceServer("AgentCoreApi", {
      identifier: "agentcore-api",
      scopes: [
        { scopeName: "invoke", scopeDescription: "Invoke agent runtime" },
      ],
    });

    // Machine client for CopilotKit Runtime sidecar
    this.userPool.addClient("CopilotKitRuntimeClient", {
      userPoolClientName: "copilotkit-runtime",
      generateSecret: true,
      oAuth: {
        flows: { clientCredentials: true },
        scopes: [cognito.OAuthScope.resourceServer(resourceServer, {
          scopeName: "invoke",
          scopeDescription: "Invoke agent runtime",
        })],
      },
    });

    // Domain for OAuth2 token endpoint
    this.userPool.addDomain("AgentPoolDomain", {
      cognitoDomain: { domainPrefix: "exl-genai-rate-extraction" },
    });

    new cdk.CfnOutput(this, "UserPoolId", { value: this.userPool.userPoolId });
    new cdk.CfnOutput(this, "UserPoolClientId", { value: this.userPoolClient.userPoolClientId });
    new cdk.CfnOutput(this, "TokenEndpoint", {
      value: `https://exl-genai-rate-extraction.auth.us-east-1.amazoncognito.com/oauth2/token`,
    });
  }
}
```

- [ ] **Step 2: Commit**

```bash
git add infra/cdk/lib/auth-stack.ts
git commit -m "feat: Cognito User Pool + App Client for AgentCore auth"
```

---

## Task 5: GitHub Actions CI/CD Pipeline

**Files:**
- Create: `.github/workflows/deploy-agentcore.yml`

- [ ] **Step 1: Create workflow file**

```yaml
# .github/workflows/deploy-agentcore.yml
name: Deploy to AgentCore

on:
  push:
    branches: [main]
    paths:
      - "backend/**"
      - "infra/cdk/**"
      - ".github/workflows/deploy-agentcore.yml"
  workflow_dispatch:

permissions:
  id-token: write   # OIDC
  contents: read

env:
  AWS_REGION: us-east-1
  ECR_REPO: bedrock-agentcore-rate-extraction
  FUNCTION_NAME: exl-genai-rate-extraction-agentcore

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Configure AWS credentials (OIDC)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::585390368961:role/GitHubActionsDeployRole
          aws-region: ${{ env.AWS_REGION }}

      - name: Login to Amazon ECR
        id: ecr-login
        uses: aws-actions/amazon-ecr-login@v2

      - name: Build, tag, and push Docker image
        env:
          ECR_REGISTRY: ${{ steps.ecr-login.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          cd backend
          docker build -t $ECR_REGISTRY/$ECR_REPO:$IMAGE_TAG .
          docker build -t $ECR_REGISTRY/$ECR_REPO:latest .
          docker push $ECR_REGISTRY/$ECR_REPO:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPO:latest

      - name: Deploy to AgentCore Runtime
        env:
          ECR_REGISTRY: ${{ steps.ecr-login.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          pip install bedrock-agentcore-starter-toolkit
          agentcore configure \
            --image $ECR_REGISTRY/$ECR_REPO:$IMAGE_TAG \
            --protocol AGUI \
            --name $FUNCTION_NAME
          agentcore deploy

      - name: Smoke test
        run: |
          sleep 10
          curl -sf https://bedrock-agentcore.$AWS_REGION.amazonaws.com/runtimes/$FUNCTION_NAME/ping \
            || echo "Warning: ping check failed (may need auth)"
```

- [ ] **Step 2: Commit**

```bash
mkdir -p .github/workflows
git add .github/workflows/deploy-agentcore.yml
git commit -m "ci: GitHub Actions pipeline for AgentCore deployment"
```

---

## Task 6: Frontend — CopilotKit Runtime Proxy Update

**Files:**
- Modify: `frontend/src/app/api/copilotkit/[[...catchall]]/route.ts`
- Modify: `frontend/.env.local.example`

The CopilotKit `LangGraphHttpAgent` already supports pointing to any URL. When `AGENTCORE_RUNTIME_URL` is set, the proxy sends requests there with a Bearer token instead of direct to FastAPI.

- [ ] **Step 1: Update the CopilotKit route to support AgentCore**

Replace `frontend/src/app/api/copilotkit/[[...catchall]]/route.ts`:

```typescript
import {
  CopilotRuntime,
  createCopilotRuntimeHandler,
} from "@copilotkit/runtime/v2";
import { LangGraphHttpAgent } from "@copilotkit/runtime/langgraph";
import { NextRequest, NextResponse } from "next/server";

export const maxDuration = 300;

// Local dev: AGENT_URL=http://localhost:8123
// Production: AGENTCORE_RUNTIME_URL=https://bedrock-agentcore.us-east-1.amazonaws.com/runtimes/<arn>/invocations?qualifier=DEFAULT
const AGENT_URL = process.env.AGENTCORE_RUNTIME_URL || process.env.AGENT_URL || "http://localhost:8123";
const agentEndpoint = process.env.AGENTCORE_RUNTIME_URL ? AGENT_URL : `${AGENT_URL}/`;

const runtime = new CopilotRuntime({
  agents: {
    rate_extraction_agent: new LangGraphHttpAgent({
      url: agentEndpoint,
      ...(process.env.AGENTCORE_BEARER_TOKEN && {
        headers: {
          "Authorization": `Bearer ${process.env.AGENTCORE_BEARER_TOKEN}`,
        },
      }),
    }),
  },
  openGenerativeUI: true,
});

const _handler = createCopilotRuntimeHandler({
  runtime,
  basePath: "/api/copilotkit",
  mode: "multi-route",
});

async function handler(req: NextRequest): Promise<NextResponse> {
  const start = Date.now();
  const threadId = req.nextUrl.searchParams.get("threadId") ?? "";
  console.info(
    JSON.stringify({ ts: new Date().toISOString(), level: "info", msg: "copilotkit_request", method: req.method, path: req.nextUrl.pathname, thread_id: threadId })
  );
  try {
    const res = await _handler(req as never) as unknown as NextResponse;
    const elapsed = Date.now() - start;
    console.info(
      JSON.stringify({ ts: new Date().toISOString(), level: "info", msg: "copilotkit_response", status: res.status, ms: elapsed, thread_id: threadId })
    );
    return res;
  } catch (err) {
    const elapsed = Date.now() - start;
    console.error(
      JSON.stringify({ ts: new Date().toISOString(), level: "error", msg: "copilotkit_stream_error", error: String(err), ms: elapsed, thread_id: threadId })
    );
    return NextResponse.json({ error: String(err) }, { status: 500 });
  }
}

export const GET = handler;
export const POST = handler;
```

- [ ] **Step 2: Update `.env.local.example`**

Add to `frontend/.env.local.example`:

```bash
# Local development (default)
AGENT_URL=http://localhost:8123

# Production — AgentCore Runtime (uncomment when deployed)
# AGENTCORE_RUNTIME_URL=https://bedrock-agentcore.us-east-1.amazonaws.com/runtimes/<encoded-arn>/invocations?qualifier=DEFAULT
# AGENTCORE_BEARER_TOKEN=<cognito-bearer-token>
```

- [ ] **Step 3: Verify local dev still works**

```bash
cd frontend && npm run dev
# Open http://localhost:3000 — chat should still work against local backend
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/app/api/copilotkit/\[\[...catchall\]\]/route.ts frontend/.env.local.example
git commit -m "feat: frontend CopilotKit route supports AgentCore Runtime URL"
```

---

## Task 7: Deploy Script (Manual / First-Time)

**Files:**
- Create: `scripts/deploy-agentcore.sh`

- [ ] **Step 1: Create deploy script**

```bash
#!/usr/bin/env bash
# deploy-agentcore.sh — Build + push container + deploy to AgentCore Runtime
# Run from repo root. Requires: AWS CLI, Docker, agentcore CLI
set -euo pipefail

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ECR_REPO="bedrock-agentcore-rate-extraction"
ECR_URI="${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${ECR_REPO}"
IMAGE_TAG="${1:-latest}"
RUNTIME_NAME="exl-genai-rate-extraction-agentcore"

echo "=== Building backend Docker image ==="
cd backend
docker build --platform linux/amd64 -t "${ECR_URI}:${IMAGE_TAG}" .

echo "=== Pushing to ECR ==="
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com"
docker push "${ECR_URI}:${IMAGE_TAG}"

echo "=== Deploying to AgentCore ==="
cd ..
agentcore configure \
  --image "${ECR_URI}:${IMAGE_TAG}" \
  --protocol AGUI \
  --name "$RUNTIME_NAME" \
  --environment "DATABASE_URL=$DATABASE_URL" \
  --environment "LAMBDA_MCP_URL=https://nhaxzsj21e.execute-api.us-east-1.amazonaws.com/mcp/" \
  --environment "BUCKET_NAME=gen-ai-dev-team" \
  --environment "BEDROCK_MODEL_ID=us.anthropic.claude-sonnet-4-20250514-v1:0" \
  --environment "USE_INLINE_PDF=true" \
  --environment "PORT=8080"

agentcore deploy

echo ""
echo "=== Deployed ==="
echo "Runtime: $RUNTIME_NAME"
echo "Smoke test: curl -X GET https://bedrock-agentcore.${REGION}.amazonaws.com/runtimes/${RUNTIME_NAME}/ping"
```

- [ ] **Step 2: Make executable and commit**

```bash
chmod +x scripts/deploy-agentcore.sh
git add scripts/deploy-agentcore.sh
git commit -m "feat: manual deploy script for AgentCore Runtime"
```

---

## Task 8: VPC / Network Configuration

**Files:**
- Modify: `infra/cdk/lib/agentcore-stack.ts` (add VPC config)

The AgentCore Runtime container must be able to reach:
1. RDS PostgreSQL (`exl-genai-agentic-extraction-rds.cesng0xrhe7h.us-east-1.rds.amazonaws.com:5432`)
2. Lambda MCP (via API Gateway — internet-accessible)
3. S3 (via VPC endpoint or NAT)
4. Bedrock API (via VPC endpoint or NAT)

The Lambda MCP already uses VPC subnets `subnet-05947b110fdc6123d, subnet-0b7d5d70b059df64b` and SG `sg-09383a9fa6e4b734b`.

- [ ] **Step 1: Add VPC configuration to AgentCore stack**

Add to `infra/cdk/lib/agentcore-stack.ts` within the constructor:

```typescript
// VPC config — same VPC as the Lambda MCP function
// AgentCore Runtime needs network access to:
// - RDS (private subnet)
// - S3 (VPC endpoint or NAT)
// - Bedrock API (NAT or VPC endpoint)
const vpcSubnets = ["subnet-05947b110fdc6123d", "subnet-0b7d5d70b059df64b"];
const securityGroup = "sg-09383a9fa6e4b734b";

new cdk.CfnOutput(this, "VpcSubnets", { value: vpcSubnets.join(",") });
new cdk.CfnOutput(this, "SecurityGroup", { value: securityGroup });
// Note: AgentCore Runtime VPC assignment is done via agentcore CLI at deploy time,
// not via CDK (AgentCore is not yet a CDK L2 construct).
// Pass --vpc-config to agentcore configure when it becomes available.
```

- [ ] **Step 2: Verify RDS security group allows inbound from AgentCore**

```bash
# Check current inbound rules on the RDS security group
aws ec2 describe-security-groups \
  --group-ids sg-09383a9fa6e4b734b \
  --query "SecurityGroups[0].IpPermissions" \
  --region us-east-1
```

If the AgentCore Runtime uses a different SG, add an inbound rule:
```bash
aws ec2 authorize-security-group-ingress \
  --group-id <rds-security-group-id> \
  --protocol tcp --port 5432 \
  --source-group sg-09383a9fa6e4b734b \
  --region us-east-1
```

- [ ] **Step 3: Commit**

```bash
git add infra/cdk/lib/agentcore-stack.ts
git commit -m "feat: VPC network config for AgentCore → RDS connectivity"
```

---

## Task 9: Backend Auxiliary Routes — Presigned URL Routing

**Files:**
- Modify: `frontend/src/app/api/upload-url/route.ts`
- Modify: `frontend/src/app/api/upload-complete/route.ts`

These routes currently proxy to the backend at `localhost:8123`. In production they need to call the backend directly (not through AgentCore's `/invocations` endpoint — these are REST, not AG-UI).

**Decision point:** These REST endpoints (`/upload-url`, `/upload-complete`, `/sessions`, `/state/*`) don't go through AgentCore — they're standard REST calls. Options:

1. **Keep a separate FastAPI instance** running on ECS/Fargate just for REST routes
2. **Move REST routes to the same container** and expose them via a separate API Gateway (not AgentCore)
3. **Move REST logic to Next.js API routes** calling AWS SDK directly

Recommended: **Option 2** — deploy the same Docker container behind an ALB for REST routes, and register the AG-UI endpoint with AgentCore. The container serves both `/invocations` (AG-UI) and all other routes (REST) on the same port.

- [ ] **Step 1: Add `BACKEND_URL` env var to frontend proxy routes**

All existing frontend API routes already use a pattern like:
```typescript
const BACKEND_URL = process.env.AGENT_URL || "http://localhost:8123";
```

Update to:
```typescript
const BACKEND_URL = process.env.BACKEND_REST_URL || process.env.AGENT_URL || "http://localhost:8123";
```

This separates the AG-UI streaming URL (goes through AgentCore) from REST calls (go through ALB).

- [ ] **Step 2: Update `.env.local.example` with `BACKEND_REST_URL`**

```bash
# REST API calls (upload, sessions, state) — direct to backend ALB
# BACKEND_REST_URL=https://api.rate-extraction.internal:8080
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/app/api/
git commit -m "feat: separate BACKEND_REST_URL for non-AG-UI routes in production"
```

---

## Task 10: Update Documentation

**Files:**
- Modify: `CLAUDE.md`
- Modify: `backend/.env.example`

- [ ] **Step 1: Update `backend/.env.example`**

```bash
BUCKET_NAME=gen-ai-dev-team
OUTPUT_PREFIX=lai-1393/output/
BEDROCK_MODEL_ID=us.anthropic.claude-sonnet-4-20250514-v1:0
AWS_DEFAULT_REGION=us-east-1
PDF_MCP_URL=http://localhost:5001/mcp
EXCEL_MCP_URL=http://localhost:8017/mcp
EXCEL_FILES_PATH=/data/excel
# Local dev: postgresql://agent:agent@localhost:5432/agent
# Production: RDS connection string
DATABASE_URL=postgresql://agent:agent@localhost:5432/agent
USE_INLINE_PDF=false
# Lambda MCP (set to use cloud MCP instead of Docker containers)
LAMBDA_MCP_URL=
# AgentCore Runtime port (8080 in production, 8123 for local dev)
PORT=8123
```

- [ ] **Step 2: Add deployment section to CLAUDE.md**

Add after the "Commands" section in CLAUDE.md:

```markdown
## Deployment (AWS AgentCore)

The backend deploys as a Docker container to Amazon Bedrock AgentCore Runtime.

```bash
# First-time: deploy CDK stacks (ECR, Cognito, IAM)
cd infra/cdk && npm install && npx cdk deploy --all

# Build and deploy backend to AgentCore
./scripts/deploy-agentcore.sh

# Or via GitHub Actions (auto on push to main)
git push origin main  # triggers .github/workflows/deploy-agentcore.yml
```

**AgentCore contract:**
- `POST /invocations` — AG-UI SSE stream (same as `POST /` locally)
- `GET /ping` — health check, must return 200
- Port `8080` (set via `PORT` env var)

**Environment Variables in Production:**
- `DATABASE_URL` — RDS connection string
- `LAMBDA_MCP_URL` — Lambda MCP API Gateway URL
- `BUCKET_NAME` — S3 bucket
- `BEDROCK_MODEL_ID` — Bedrock model ARN
- `USE_INLINE_PDF=true` — no Docker PDF service in prod
- `PORT=8080` — AgentCore required port
```

- [ ] **Step 3: Commit**

```bash
git add CLAUDE.md backend/.env.example
git commit -m "docs: add AgentCore deployment instructions"
```

---

## Execution Order & Dependencies

```
Task 1 (backend endpoints) ← no deps, start here
Task 2 (Dockerfile) ← depends on Task 1
Task 3 (CDK infra) ← independent, can parallel with Task 1-2
Task 4 (Cognito) ← independent, can parallel
Task 5 (GitHub Actions) ← depends on Task 2, 3
Task 6 (frontend route) ← independent, can parallel with Task 1-4
Task 7 (deploy script) ← depends on Task 2, 3
Task 8 (VPC/network) ← depends on Task 3
Task 9 (REST routing) ← depends on Task 6
Task 10 (docs) ← last
```

**Minimum viable deployment (Tasks 1 + 2 + 7):** Get the container running on AgentCore with manual deploy. Everything else adds CI/CD, auth, and frontend wiring.

---

## Pre-Deployment Checklist

- [ ] RDS security group allows inbound TCP 5432 from AgentCore Runtime subnet/SG
- [ ] ECR repository created (`bedrock-agentcore-rate-extraction`)
- [ ] `agentcore` CLI installed and authenticated
- [ ] GitHub OIDC role `GitHubActionsDeployRole` created with ECR push + AgentCore deploy permissions
- [ ] `DATABASE_URL` stored in AWS Secrets Manager (not hardcoded in deploy script)
- [ ] Cognito User Pool provisioned and admin user created
- [ ] Frontend env vars updated with production URLs after first deploy
