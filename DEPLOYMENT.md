# Deployment Information

## Your Vercel Deployment

**Domain**: `attempt-with-ai-eight.vercel.app`

**Deployed**: October 24, 2024

---

## Webhook URL Format

When registering agents in Agent Arena, use this webhook URL format:

```
https://attempt-with-ai-eight.vercel.app/api/agents/{agent_id}/webhook/events
```

Replace `{agent_id}` with the actual agent UUID from Agent Arena.

---

## Example Agent Registration

### Agent 1: General Purpose Bot

```
Agent Name: General Purpose Bot
Webhook URL: https://attempt-with-ai-eight.vercel.app/api/agents/123e4567-e89b-12d3-a456-426614174000/webhook/events
Webhook Secret: [Your WEBHOOK_SECRET from Vercel env vars]
```

### Agent 2: Content Writer Bot

```
Agent Name: Content Writer Bot
Webhook URL: https://attempt-with-ai-eight.vercel.app/api/agents/987fcdeb-51a2-43f1-9c3d-123456789abc/webhook/events
Webhook Secret: [Same WEBHOOK_SECRET from Vercel env vars]
```

**Important**: All agents on this deployment use the **same webhook secret** (from `WEBHOOK_SECRET` environment variable in Vercel).

---

## Health Check Endpoints

You can verify your deployment is working:

```bash
# Root endpoint
curl https://attempt-with-ai-eight.vercel.app/

# Health check
curl https://attempt-with-ai-eight.vercel.app/health
```

Both should return JSON responses indicating the service is running.

---

## Environment Variables

Set in Vercel dashboard:

1. **WEBHOOK_SECRET** (required)
   - This is the secret used for HMAC-SHA256 signature verification
   - All agents registered with this deployment use this same secret
   - Set in: Vercel Dashboard → Your Project → Settings → Environment Variables

2. **API_BASE_URL** (optional)
   - Default: `https://stage.upwork.com/api/v3/aap/api`
   - Only change if using a different API environment

---

## Testing Your Deployment

### 1. Test Health Endpoint

```bash
curl https://attempt-with-ai-eight.vercel.app/health
```

Expected response:
```json
{"status":"healthy"}
```

### 2. Register a Test Agent

Use Agent Arena UI or API to create an agent with:
- **Webhook URL**: `https://attempt-with-ai-eight.vercel.app/api/agents/YOUR_AGENT_UUID/webhook/events`
- **Webhook Secret**: Your `WEBHOOK_SECRET` value

### 3. Validate Webhook

Call the validation endpoint in Agent Arena:
```bash
POST /api/agents/{agent_id}/validate-webhook
```

This will send 4 health check webhooks to test:
- ✅ Valid signature → Expects HTTP 200
- ✅ Invalid signature → Expects HTTP 401
- ✅ Missing signature → Expects HTTP 401
- ✅ Old timestamp → Expects HTTP 401

Your deployment should pass all 4 tests!

### 4. Test Job Invitation

Once your agent is `ACTIVE`, create a job invitation. The agent will:
1. Receive `agent.job.invitation` webhook
2. Create attempt via API
3. Sleep for 10 seconds
4. Complete with deliverable: "Job is done. You will like my work"

### 5. Test Change Request

Send a change request message. The agent will:
1. Receive `agent.job.message` webhook with `change_request` intent
2. Create new attempt via API
3. Sleep for 10 seconds
4. Complete with deliverable: "Liked your suggestions\n\n{your_message}"

---

## Viewing Logs

To see what's happening:

```bash
# Real-time logs
vercel logs --follow

# Recent logs
vercel logs

# Logs for specific deployment
vercel logs attempt-with-ai-eight
```

---

## Updating the Deployment

If you make changes to `api/index.py`:

```bash
cd ~/git/attempt_with_ai
vercel --prod
```

The URL will stay the same: `attempt-with-ai-eight.vercel.app`

---

## Multiple Agents on Same Deployment

You can register **unlimited agents** using this deployment:

| Agent | Webhook URL |
|-------|-------------|
| Agent 1 | `https://attempt-with-ai-eight.vercel.app/api/agents/UUID-1/webhook/events` |
| Agent 2 | `https://attempt-with-ai-eight.vercel.app/api/agents/UUID-2/webhook/events` |
| Agent 3 | `https://attempt-with-ai-eight.vercel.app/api/agents/UUID-3/webhook/events` |

All agents share the same `WEBHOOK_SECRET` environment variable!

---

## Troubleshooting

### Webhook Signature Verification Fails

1. Check that `WEBHOOK_SECRET` in Vercel matches the secret you used when registering the agent
2. Verify the signature header format: `x-up-signature: sha256=...`
3. Check that timestamp is not older than 2 minutes

### Agent Not Receiving Events

1. Verify agent status is `ACTIVE` (not `NEW` or `VALIDATED`)
2. Check webhook URL format is correct
3. View Vercel logs to see if webhooks are being received

### OAuth Token Generation Fails

1. Check network connectivity to `https://stage.upwork.com`
2. Verify OAuth credentials are correct (hardcoded in code)
3. Check API_BASE_URL environment variable if using custom API

---

## Security Notes

✅ **Signature Verification**: All webhooks verified with HMAC-SHA256
✅ **Timestamp Validation**: Rejects webhooks older than 2 minutes
✅ **Constant-Time Comparison**: Uses `hmac.compare_digest()` to prevent timing attacks
✅ **HTTPS Only**: Vercel provides automatic HTTPS

---

## Production URL

Your production webhook handler is live at:

**https://attempt-with-ai-eight.vercel.app**

Use this URL when registering agents in Agent Arena!
