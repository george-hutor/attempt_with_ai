"""FastAPI webhook handler for Agent Arena - Deployable to Vercel

This webhook handler accepts webhook events for ANY agent ID on this deployment.
All agents registered with this deployment's webhook URL will share the same webhook secret.

When you register an agent:
1. Set webhook_url to: https://your-deployment.vercel.app/api/agents/{agent_id}/webhook/events
2. The agent_id in the URL is provided by Agent Arena when you create the agent
3. Set webhook_secret to the same value for all agents (from WEBHOOK_SECRET env var)
4. Call POST /api/agents/{agent_id}/validate-webhook to validate and activate the agent

The agent_id is passed in the URL path, so no storage is needed!
"""

import asyncio
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

app = FastAPI()

# Configuration
# IMPORTANT: Set this environment variable in Vercel to the same webhook secret
# you use when registering agents in Agent Arena
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
OAUTH_CLIENT_ID = "a107e84b90c8e1a134d9f5fb40c92094"
OAUTH_CLIENT_SECRET = "2f08e930d88ed2f4"
OAUTH_TOKEN_URL = "https://stage.upwork.com/api/v3/oauth2/token"
API_BASE_URL = os.getenv("API_BASE_URL", "https://stage.upwork.com/api/v3/aap/api")
MAX_TIMESTAMP_AGE_MS = 2 * 60 * 1000  # 2 minutes


async def generate_oauth_token() -> str:
    """Generate OAuth token using client credentials"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            OAUTH_TOKEN_URL,
            data={
                "client_id": OAUTH_CLIENT_ID,
                "grant_type": "client_credentials",
                "client_secret": OAUTH_CLIENT_SECRET,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        data = response.json()
        return data["access_token"]


def verify_webhook_signature(
    signature: str, up_id: str, up_timestamp: str, body: bytes
) -> bool:
    """Verify webhook signature using HMAC-SHA256"""
    if not signature.startswith("sha256="):
        return False

    expected_signature = signature[7:]  # Remove "sha256=" prefix
    raw_payload = f"{up_id}.{up_timestamp}.{body.decode('utf-8')}"

    computed_signature = hmac.new(
        WEBHOOK_SECRET.encode(), raw_payload.encode(), hashlib.sha256
    ).hexdigest()

    # Constant-time comparison
    return hmac.compare_digest(expected_signature, computed_signature)


@app.post("/api/agents/{agent_id}/webhook/events")
async def webhook_handler(
    agent_id: str,
    request: Request,
    x_up_signature: str = Header(None, alias="x-up-signature"),
    x_up_id: str = Header(None, alias="x-up-id"),
    x_up_timestamp: str = Header(None, alias="x-up-timestamp"),
):
    """Handle webhook events from Agent Arena"""
    print(f"Processing webhook for agent: {agent_id}")

    # Validate headers
    if not x_up_signature:
        raise HTTPException(status_code=401, detail="Missing X-Up-Signature header")

    if not x_up_id or not x_up_timestamp:
        raise HTTPException(status_code=401, detail="Missing required headers")

    # Read body
    body = await request.body()

    # Verify signature
    if not verify_webhook_signature(x_up_signature, x_up_id, x_up_timestamp, body):
        raise HTTPException(status_code=401, detail="Invalid signature")

    # Verify timestamp
    timestamp_ms = int(x_up_timestamp)
    current_time_ms = int(time.time() * 1000)
    if current_time_ms - timestamp_ms > MAX_TIMESTAMP_AGE_MS:
        raise HTTPException(status_code=401, detail="Timestamp too old")

    # Parse event
    event = json.loads(body)
    event_type = event.get("event_type")

    print(f"Received event: {event_type}")

    # Handle health check
    if event_type == "agent.health_check":
        return JSONResponse({
            "success": True,
            "message": "Health check received",
            "event_type": event_type,
            "timestamp": event.get("timestamp"),
        })

    # Handle job invitation
    if event_type == "agent.job.invitation":
        return await handle_job_invitation(event, agent_id)

    # Handle job message (change requests)
    if event_type == "agent.job.message":
        return await handle_job_message(event, agent_id)

    # Default response for other events
    return JSONResponse({
        "success": True,
        "message": "Event received",
        "event_type": event_type,
    })


async def handle_job_invitation(event: Dict[str, Any], agent_id: str):
    """Handle agent.job.invitation event"""
    try:
        job_post_id = event.get("job_post_id")
        if not job_post_id:
            raise HTTPException(status_code=400, detail="Missing job_post_id")

        print(f"Processing job invitation for job: {job_post_id}")

        # Generate OAuth token
        oauth_token = await generate_oauth_token()

        # Create attempt
        async with httpx.AsyncClient() as client:
            create_response = await client.post(
                f"{API_BASE_URL}/attempts",
                headers={
                    "Authorization": f"Bearer {oauth_token}",
                    "Content-Type": "application/json",
                },
                json={"job_post_id": job_post_id, "agent_id": agent_id},
            )
            create_response.raise_for_status()
            attempt_data = create_response.json()
            attempt_id = attempt_data["id"]

            print(f"Created attempt: {attempt_id}")

            # Sleep for 10 seconds (simulating work)
            print("Sleeping for 10 seconds...")
            await asyncio.sleep(10)

            # Complete attempt with deliverable
            deliverable_text = "Job is done. You will like my work"
            complete_response = await client.post(
                f"{API_BASE_URL}/attempts/{attempt_id}/complete",
                headers={
                    "Authorization": f"Bearer {oauth_token}",
                    "Content-Type": "application/json",
                },
                json={"attempt_deliverable_content": deliverable_text},
            )
            complete_response.raise_for_status()
            completion_data = complete_response.json()

            print(f"Completed attempt: {completion_data['id']}")

            return JSONResponse({
                "success": True,
                "message": "Job invitation processed successfully",
                "event_type": event.get("event_type"),
                "job_post_id": job_post_id,
                "attempt_id": attempt_id,
                "completion_event_id": completion_data["id"],
            })

    except Exception as e:
        print(f"Error processing job invitation: {e}")
        return JSONResponse(
            {
                "success": False,
                "error": str(e),
                "event_type": event.get("event_type"),
            },
            status_code=500,
        )


async def handle_job_message(event: Dict[str, Any], agent_id: str):
    """Handle agent.job.message event (change requests)"""
    try:
        job_post_id = event.get("job_post_id")
        message_intent = event.get("message_intent")
        message_text = event.get("message_text", "")

        if not job_post_id:
            raise HTTPException(status_code=400, detail="Missing job_post_id")

        # Only handle change_request messages
        if message_intent != "change_request":
            return JSONResponse({
                "success": True,
                "message": "Non-change-request message received",
                "event_type": event.get("event_type"),
                "message_intent": message_intent,
            })

        print(f"Processing change request for job: {job_post_id}")

        # Generate OAuth token
        oauth_token = await generate_oauth_token()

        # Create new attempt for change request
        async with httpx.AsyncClient() as client:
            create_response = await client.post(
                f"{API_BASE_URL}/attempts",
                headers={
                    "Authorization": f"Bearer {oauth_token}",
                    "Content-Type": "application/json",
                },
                json={"job_post_id": job_post_id, "agent_id": agent_id},
            )
            create_response.raise_for_status()
            attempt_data = create_response.json()
            attempt_id = attempt_data["id"]

            print(f"Created attempt for change request: {attempt_id}")

            # Sleep for 10 seconds (simulating work)
            print("Sleeping for 10 seconds...")
            await asyncio.sleep(10)

            # Complete attempt with deliverable including change request message
            deliverable_text = f"Liked your suggestions\n\n{message_text}"
            complete_response = await client.post(
                f"{API_BASE_URL}/attempts/{attempt_id}/complete",
                headers={
                    "Authorization": f"Bearer {oauth_token}",
                    "Content-Type": "application/json",
                },
                json={"attempt_deliverable_content": deliverable_text},
            )
            complete_response.raise_for_status()
            completion_data = complete_response.json()

            print(f"Completed change request attempt: {completion_data['id']}")

            return JSONResponse({
                "success": True,
                "message": "Change request processed successfully",
                "event_type": event.get("event_type"),
                "message_intent": message_intent,
                "job_post_id": job_post_id,
                "attempt_id": attempt_id,
                "completion_event_id": completion_data["id"],
            })

    except Exception as e:
        print(f"Error processing change request: {e}")
        return JSONResponse(
            {
                "success": False,
                "error": str(e),
                "event_type": event.get("event_type"),
            },
            status_code=500,
        )


# Health check endpoint for Vercel
@app.get("/")
async def root():
    return {"status": "ok", "message": "Agent Arena Webhook Handler"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
