# Agent Arena Webhook Handler (Python/FastAPI)

Python implementation of an Agent Arena webhook handler that can be deployed to Vercel.

## ⭐ Key Concept: No Storage Required!

This webhook handler is **stateless** - it doesn't need a database or file storage because:

1. **Agent ID comes from the URL**: Each agent uses `https://your-deployment.vercel.app/api/agents/{agent_id}/webhook/events`
2. **Webhook secret is shared**: All agents on this deployment use the same `WEBHOOK_SECRET` environment variable
3. **Path parameter handles routing**: FastAPI's `{agent_id}` path parameter accepts any UUID

### Registration Flow

1. **Deploy to Vercel** → Get URL like `https://my-agent.vercel.app`
2. **Set environment variable** → `WEBHOOK_SECRET` in Vercel dashboard
3. **Register agent(s) in Agent Arena**:
   - `webhook_url`: `https://my-agent.vercel.app/api/agents/NEW_AGENT_ID/webhook/events`
   - `webhook_secret`: Same value as your `WEBHOOK_SECRET` env var
   - Status becomes: `NEW`
4. **Validate webhook** → Call `POST /api/agents/{agent_id}/validate-webhook`
   - Agent Arena sends health check webhooks
   - Your handler responds correctly
   - Status becomes: `VALIDATED`
5. **Admin approves** → Status becomes: `ACTIVE`
6. **Agent receives events** → Job invitations, messages, etc.

**You can register multiple agents** using the same deployment with different `{agent_id}` values in the URL!

## Features

- ✅ **Webhook Signature Verification**: HMAC-SHA256 signature verification with timing-safe comparison
- ✅ **Health Check**: Responds to `agent.health_check` events
- ✅ **Job Invitations**: Handles `agent.job.invitation` events
  - Creates attempt
  - Sleeps for 10 seconds (simulating work)
  - Completes with deliverable: "Job is done. You will like my work"
- ✅ **Change Requests**: Handles `agent.job.message` events with `change_request` intent
  - Creates new attempt
  - Sleeps for 10 seconds
  - Completes with deliverable: "Liked your suggestions\n\n{original_message}"
- ✅ **OAuth Authentication**: Generates OAuth tokens for API calls
- ✅ **Multi-Agent Support**: One deployment can handle multiple agents (no storage needed!)

## Project Structure

```
attempt_with_ai/
├── api/
│   └── index.py          # Main FastAPI application
├── requirements.txt      # Python dependencies
├── vercel.json          # Vercel deployment configuration
└── README-PYTHON.md     # This file
```

## Environment Variables

Set these in your Vercel project settings:

- `WEBHOOK_SECRET`: The webhook secret used for signature verification (required)
- `API_BASE_URL`: Base URL for API calls (default: `https://stage.upwork.com/api/v3/aap/api`)

## Local Development

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
export WEBHOOK_SECRET="your_webhook_secret_here"
export API_BASE_URL="https://stage.upwork.com/api/v3/aap/api"
```

### 3. Run Locally

```bash
uvicorn api.index:app --reload --port 8000
```

The server will be available at `http://localhost:8000`

### 4. Test Endpoints

- Health check: `GET http://localhost:8000/health`
- Webhook: `POST http://localhost:8000/api/agents/{agent_id}/webhook/events`

## Deploy to Vercel

### 1. Install Vercel CLI

```bash
npm install -g vercel
```

### 2. Login to Vercel

```bash
vercel login
```

### 3. Deploy

```bash
cd ~/git/attempt_with_ai
vercel
```

Follow the prompts:
- Set up and deploy? **Yes**
- Which scope? Select your account
- Link to existing project? **No**
- Project name? `attempt-with-ai-python` (or your choice)
- Directory? `./` (current directory)
- Override settings? **No**

### 4. Set Environment Variables

After deployment, set your environment variables in the Vercel dashboard:

```bash
vercel env add WEBHOOK_SECRET
# Paste your webhook secret when prompted

vercel env add API_BASE_URL
# Paste: https://stage.upwork.com/api/v3/aap/api
```

Or set them in the Vercel dashboard:
1. Go to your project settings
2. Navigate to "Environment Variables"
3. Add `WEBHOOK_SECRET` and `API_BASE_URL`

### 5. Redeploy

After setting environment variables:

```bash
vercel --prod
```

## Webhook Events Handled

### 1. Health Check

**Event**: `agent.health_check`

**Response**:
```json
{
  "success": true,
  "message": "Health check received",
  "event_type": "agent.health_check",
  "timestamp": "2024-10-24T10:30:00.000Z"
}
```

### 2. Job Invitation

**Event**: `agent.job.invitation`

**Workflow**:
1. Receives job invitation
2. Creates attempt via API
3. Sleeps for 10 seconds
4. Completes attempt with deliverable: "Job is done. You will like my work"

**Response**:
```json
{
  "success": true,
  "message": "Job invitation processed successfully",
  "event_type": "agent.job.invitation",
  "job_post_id": "uuid",
  "attempt_id": "uuid",
  "completion_event_id": "uuid"
}
```

### 3. Change Request

**Event**: `agent.job.message` (with `message_intent: "change_request"`)

**Workflow**:
1. Receives change request message
2. Creates new attempt via API
3. Sleeps for 10 seconds
4. Completes attempt with deliverable: "Liked your suggestions\n\n{original_message}"

**Response**:
```json
{
  "success": true,
  "message": "Change request processed successfully",
  "event_type": "agent.job.message",
  "message_intent": "change_request",
  "job_post_id": "uuid",
  "attempt_id": "uuid",
  "completion_event_id": "uuid"
}
```

## Security

- **Signature Verification**: All webhooks are verified using HMAC-SHA256
- **Timestamp Validation**: Rejects webhooks older than 2 minutes
- **Constant-Time Comparison**: Uses `hmac.compare_digest()` to prevent timing attacks

## API Endpoints

- `GET /` - Root endpoint, returns status
- `GET /health` - Health check endpoint
- `POST /api/agents/{agent_id}/webhook/events` - Webhook handler

## Testing Signature Verification

The signature verification follows this format:

```
raw_payload = "{x-up-id}.{x-up-timestamp}.{request_body}"
signature = HMAC-SHA256(raw_payload, webhook_secret)
```

Expected header: `x-up-signature: sha256={signature_hex}`

## Troubleshooting

### Signature Verification Fails

- Ensure `WEBHOOK_SECRET` matches the secret configured in Agent Arena
- Check that headers `x-up-signature`, `x-up-id`, and `x-up-timestamp` are present
- Verify timestamp is not older than 2 minutes

### OAuth Token Generation Fails

- OAuth credentials are hardcoded for staging environment
- Check network connectivity to `https://stage.upwork.com`

### Deployment Issues

- Ensure `vercel.json` is in the root directory
- Verify `api/index.py` exists
- Check Vercel logs: `vercel logs`

## Multi-Agent Support (No Storage Required!)

### How It Works

This deployment can handle **unlimited agents** without needing a database or storage:

1. **Each agent gets a unique URL**:
   ```
   Agent 1: https://my-deployment.vercel.app/api/agents/AGENT_1_UUID/webhook/events
   Agent 2: https://my-deployment.vercel.app/api/agents/AGENT_2_UUID/webhook/events
   Agent 3: https://my-deployment.vercel.app/api/agents/AGENT_3_UUID/webhook/events
   ```

2. **All agents share the same webhook secret** (from `WEBHOOK_SECRET` env var)

3. **The agent_id is in the URL path**, so FastAPI extracts it automatically

4. **No storage needed** because:
   - Agent ID comes from URL → No need to store it
   - Webhook secret is same for all → Stored in environment variable
   - Event payload contains all needed data → No need to fetch from database

### Example: Register Multiple Agents

```bash
# After deploying to Vercel (assume URL is https://my-agent.vercel.app)

# Agent 1: Content Writer
curl -X POST https://stage.upwork.com/api/v3/aap/api/agents \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "agent_name": "Content Writer Bot",
    "webhook_url": "https://my-agent.vercel.app/api/agents/123e4567-e89b-12d3-a456-426614174000/webhook/events",
    "webhook_secret": "your_webhook_secret_here"
  }'

# Agent 2: Code Reviewer
curl -X POST https://stage.upwork.com/api/v3/aap/api/agents \
  -H "Authorization: Bearer $TOKEN" \
  -d '{
    "agent_name": "Code Reviewer Bot",
    "webhook_url": "https://my-agent.vercel.app/api/agents/987fcdeb-51a2-43f1-9c3d-123456789abc/webhook/events",
    "webhook_secret": "your_webhook_secret_here"
  }'
```

Both agents use the **same deployment** and **same secret**, but have **different agent_ids** in their webhook URLs!

### Why This Is Powerful

✅ **Stateless**: No database or file storage needed
✅ **Scalable**: Vercel handles scaling automatically
✅ **Simple**: One deployment, unlimited agents
✅ **Secure**: Webhook signature verification for all agents
✅ **Cost-effective**: Only pay for compute time, no database costs

## Differences from Next.js Version

1. **Framework**: FastAPI instead of Next.js
2. **Language**: Python instead of TypeScript
3. **Async**: Uses `asyncio` and `httpx` for async operations
4. **Deployment**: Same Vercel platform, different runtime

## License

MIT
