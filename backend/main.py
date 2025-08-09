"""Entry point for the FastAPI backend.

This module defines the ASGI application used by Vercel and other
deployment targets. It exposes REST endpoints for triggering
analysis, receiving GitHub webhooks, and retrieving cached results.
The OpenAPI schema is automatically generated and accessible at
`/docs` when running locally. When deployed on Vercel the API will
be served under the `/api` prefix according to vercel.json routing.
"""

import json
import logging
import os
import asyncio
from typing import Dict, Optional

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .orchestrator import analyse_repository
from .schemas import AnalysisRequest, AnalysisResponse

settings = get_settings()
logger = logging.getLogger("uvicorn.error")

app = FastAPI(
    title="AI Code Review Squad",
    description="Distributed microservices system orchestrating multiple AI agents to review code.",
    version="1.0.0",
)

# Configure CORS to allow requests from the frontend domain on Vercel
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production specify the front-end domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
async def health() -> Dict[str, str]:
    """Health check endpoint to verify the service is running."""
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalysisResponse, tags=["Analysis"])
async def analyze_endpoint(request: AnalysisRequest, background_tasks: BackgroundTasks) -> AnalysisResponse:
    """Trigger an analysis for a given repository.

    The analysis is performed synchronously from the caller's
    perspective; the response is returned once all agents have
    completed. For large repositories this may take some time. On
    Vercel we recommend offloading long analyses to background tasks
    or queue workers. For demonstration we run synchronously.
    """
    logger.info(f"Received analysis request for {request.repo_url}@{request.commit_hash}")
    response = await analyse_repository(request)
    return response


@app.post("/webhook", status_code=status.HTTP_202_ACCEPTED, tags=["GitHub"])
async def github_webhook(request: Request) -> JSONResponse:
    """Receive GitHub webhook events.

    This endpoint is configured to accept events from GitHub such as
    push events or pull request events. Upon receiving a push the
    repository analysis can be triggered in the background. Here we
    simply log the event and return a 202 response. Authentication
    using a secret or signature header should be added in production.
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    event = request.headers.get("X-GitHub-Event")
    repo_url: Optional[str] = None
    commit_hash: Optional[str] = None
    if event == "push":
        repo = payload.get("repository", {})
        repo_url = repo.get("clone_url")
        commit_hash = payload.get("after")
    elif event == "pull_request":
        repo = payload.get("repository", {})
        repo_url = repo.get("clone_url")
        commit_hash = payload.get("pull_request", {}).get("head", {}).get("sha")
    else:
        logger.info(f"Unhandled GitHub event: {event}")
        return JSONResponse(content={"status": "ignored", "reason": "event not handled"}, status_code=202)

    if repo_url:
        req = AnalysisRequest(repo_url=repo_url, commit_hash=commit_hash)
        # Offload analysis to background task to return immediately
        from .orchestrator import analyse_repository  # import inside to avoid circular

        async def run_analysis(req: AnalysisRequest) -> None:
            await analyse_repository(req)

        # Note: BackgroundTasks only supports sync call; we wrap async call
        background_tasks.add_task(asyncio.run, run_analysis(req))
        logger.info(f"Webhook triggered analysis for {repo_url}@{commit_hash}")
    return JSONResponse(content={"status": "accepted"}, status_code=202)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unexpected exceptions and return JSON responses."""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})