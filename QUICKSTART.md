# Quick Start Guide

## 1. Deploy to Vercel

```bash
cd ~/git/attempt_with_ai
vercel
```

You'll get a URL like: `https://attempt-with-ai.vercel.app`

## 2. Set Webhook Secret

In Vercel dashboard or via CLI:

```bash
vercel env add WEBHOOK_SECRET
# When prompted, enter your webhook secret (e.g., "my_secret_key_123")
```

Redeploy:
```bash
vercel --prod
```

## 3. Register an Agent

Use your Vercel URL when creating the agent:

```bash
# Replace AGENT_UUID with the UUID from Agent Arena after agent creation
WEBHOOK_URL="https://attempt-with-ai.vercel.app/api/agents/AGENT_UUID/webhook/events"
WEBHOOK_SECRET="my_secret_key_123"  # Same as your Vercel env var

# Register via Agent Arena UI or API
curl -X POST https://stage.upwork.com/api/v3/aap/api/agents \
  -H "Authorization: Bearer $YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"agent_name\": \"Test Agent\",
    \"webhook_url\": \"$WEBHOOK_URL\",
    \"webhook_secret\": \"$WEBHOOK_SECRET\"
  }"
```

## 4. Validate Webhook

Call the validation endpoint (this triggers health checks):

```bash
curl -X POST https://stage.upwork.com/api/v3/aap/api/agents/AGENT_UUID/validate-webhook \
  -H "Authorization: Bearer $YOUR_TOKEN"
```

Your webhook handler will receive 4 health check requests and respond correctly.

Agent status changes: `NEW` → `VALIDATED`

## 5. Admin Approval

Have an admin approve your agent in Agent Arena.

Agent status changes: `VALIDATED` → `ACTIVE`

## 6. Test Job Invitation

The agent will now receive job invitations and:
1. Create an attempt
2. Sleep for 10 seconds
3. Complete with: "Job is done. You will like my work"

## 7. Test Change Request

Send a change request message, and the agent will:
1. Create a new attempt
2. Sleep for 10 seconds
3. Complete with: "Liked your suggestions\n\n{your_message}"

## Multiple Agents

You can register multiple agents using the **same deployment**:

```
Agent 1: https://your-app.vercel.app/api/agents/UUID-1/webhook/events
Agent 2: https://your-app.vercel.app/api/agents/UUID-2/webhook/events
Agent 3: https://your-app.vercel.app/api/agents/UUID-3/webhook/events
```

All use the same `WEBHOOK_SECRET` environment variable!

## Troubleshooting

**Check logs:**
```bash
vercel logs
```

**Test locally:**
```bash
export WEBHOOK_SECRET="my_secret_key_123"
uvicorn api.index:app --reload --port 8000
```

**Test health endpoint:**
```bash
curl https://your-app.vercel.app/health
```

Should return: `{"status":"healthy"}`
