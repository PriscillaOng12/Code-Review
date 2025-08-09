# Architectural Overview

This document provides a high‑level overview of the AI Code Review Squad system. It covers the microservice design, orchestration strategy, error handling, and deployment architecture.

## Microservices

The backend is composed of **five analysis agents**, each responsible for a specific aspect of code quality:

| Agent        | Responsibility                                            |
|--------------|-----------------------------------------------------------|
| **Security** | Searches for insecure patterns such as `eval`, `exec`, dangerous `os` or `subprocess` calls. |
| **Performance** | Performs a static analysis of loop nesting depth and total loops to detect inefficient constructs. |
| **Style**    | Checks PEP8 compliance by measuring line length, trailing whitespace and indentation consistency. |
| **Logic**    | Detects logical anti‑patterns including TODO markers, unreachable code after return statements, and stray `print` calls. |
| **Architecture** | Assesses structural properties such as the ratio of classes to functions and monolithic file size. |

Each agent lives in its own module under `backend/agents/`. Agents expose a single asynchronous function:

```python
async def analyze(code: str) -> AgentResult:
    # perform analysis...
    return AgentResult(...)
```

Agents return a **score** between 0 and 1, a boolean indicating whether the check passed, and a list of human‑readable messages describing detected issues. The simple heuristics used in this project can be replaced with calls to industry‑standard tools like **Bandit** for security or **flake8** for style.

## Orchestrator

The orchestrator coordinates the agents and glues together the rest of the backend. It is implemented in [`backend/orchestrator.py`](../backend/orchestrator.py) and performs the following steps:

1. **Cache lookup:** A SHA‑256 hash of the repository URL and commit hash forms a cache key. Results are stored in Redis for one hour to avoid repeated work.
2. **Repository cloning:** The requested GitHub repository is cloned to a temporary directory using `GitPython`. If a specific commit SHA is provided, that revision is checked out.
3. **Code aggregation:** All Python files are concatenated into a single string limited to 100 kB for efficient analysis. Only `.py` files are inspected, but this logic can be extended.
4. **Circuit breaker check:** A per‑agent circuit breaker counts consecutive failures. If an agent exceeds its failure threshold, it enters an **open** state and is temporarily skipped. After a recovery timeout the circuit transitions to **half‑open** to test if the agent has recovered.
5. **Concurrent agent execution:** Agents are invoked concurrently using `asyncio.gather()`. Individual tasks are given a configurable timeout to protect the system from hanging analysis.
6. **Aggregation:** The `AnalysisResponse` summarises individual results and indicates how many agents passed. A summary string (e.g. “3/5 agents passed”) is included for convenience.
7. **Caching and cleanup:** Results are serialised and stored in Redis. The cloned repository is deleted from disk.

### Circuit Breaker

The circuit breaker pattern prevents a misbehaving agent from degrading overall service quality. Each `CircuitBreaker` records consecutive failures. Once a threshold is reached the breaker enters an **open** state and all future calls to that agent immediately fail fast without executing the agent. After a configurable timeout, the breaker moves to **half‑open** state, allowing one test execution. If the test succeeds the breaker resets to **closed**; otherwise it reopens. This pattern helps maintain system stability.

## API Endpoints

| Method | Path        | Description                                                          |
|--------|-------------|----------------------------------------------------------------------|
| GET    | `/health`   | Returns `{ "status": "ok" }` to indicate the service is running. |
| POST   | `/analyze`  | Accepts an `AnalysisRequest` JSON payload and returns an aggregated `AnalysisResponse`. |
| POST   | `/webhook`  | Accepts GitHub webhook events (push, pull_request) and triggers background analyses. Returns 202 on acceptance. |

### Analysis Request

```json
{
  "repo_url": "https://github.com/username/repo",
  "commit_hash": "abc123" // optional
}
```

### Analysis Response

```json
{
  "repo": {
    "name": "repo",
    "url": "https://github.com/username/repo",
    "branch": "abc123"
  },
  "results": [
    {
      "agent_name": "security",
      "passed": true,
      "score": 0.95,
      "details": { "insecure_count": 1 },
      "messages": ["No obvious insecure patterns detected."]
    },
    // ...
  ],
  "summary": "4/5 agents passed their checks."
}
```

## Front‑end

The front‑end lives under `frontend/` and is built with Next.js and Tailwind CSS. It provides a minimal UI for interacting with the backend:

* **Repository input form:** Users supply a GitHub repository URL and optional commit SHA.
* **Loading state:** The submission button is disabled while analysis is running.
* **Summary and chart:** Upon completion, a bar chart visualises agent scores. Individual agent cards display pass/fail status and messages.
* **Error handling:** Unexpected errors or API failures are shown to the user.

The front‑end communicates with the backend via the `/api/analyze` route. Because of the `vercel.json` configuration, this path maps to the FastAPI application in the backend.

## Deployment Topology

When deployed on Vercel, the system looks like the following:

```
                   ┌─────────────────┐
                   │   Vercel CDN    │
                   └─────────────────┘
                          │
             ┌──────────────────────────────┐
             │ Client (Browser)             │
             └──────────────────────────────┘
                          │
         ┌───────────────Proxy layer────────────────┐
         │                                           │
    /api/* routes                            Front‑end routes
         │                                           │
  ┌─────────────┐                           ┌────────────────┐
  │  Python     │                           │  Next.js app   │
  │  serverless │                           └────────────────┘
  │  functions  │
  └───────┬─────┘
          │
          ├────→ Git clone (GitHub)
          ├────→ Redis cache
          └────→ PostgreSQL (optional persistence)
```

**Serverless** execution means each request spins up a lightweight instance of the Python runtime. Because the code uses lazy initialisation for the database and Redis, cold starts are minimised.

## Future Enhancements

* **Asynchronous background workers** – Offload heavy analyses to a job queue (Celery or RQ) backed by Redis. The serverless API would enqueue jobs and immediately return a job ID.
* **Authentication & authorisation** – Integrate GitHub OAuth to allow users to log in and restrict analyses to owned repositories.
* **Detailed reporting** – Generate HTML or PDF reports summarising analysis results and link directly to offending lines in GitHub.
* **CI/CD integration** – Provide GitHub Action workflows that invoke the API on each push to enforce quality gates.
* **Additional languages** – Extend the architecture to support code written in other languages by swapping out agents or adding new ones.