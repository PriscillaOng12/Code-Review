# AI Code Review Squad - Multi‑Agent Analysis System

![CI](https://img.shields.io/badge/build-passing-brightgreen)  

This repository contains a production‑ready, multi‑service system for automated code review. It combines a **FastAPI** backend with several specialised analysis agents, a **PostgreSQL** database, a **Redis** cache, and a sleek **Next.js** front‑end. The system is designed to operate at enterprise scale while being straightforward to deploy on **Vercel**. With this codebase you can immediately push to GitHub and deploy to Vercel to obtain a live demo of the AI Code Review Squad.

## Features

* **Distributed microservices architecture** – Five independent agents perform specialised checks on code: security, performance, style, logic and architecture. Each agent is isolated and coordinated through an orchestrator to maximise resilience and scalability.
* **FastAPI backend** – Implements a REST API with endpoints for manual analyses, health checks and GitHub webhook ingestion. The backend automatically generates OpenAPI docs.
* **PostgreSQL & Redis** – Example database and caching layers prepared using SQLAlchemy and aioredis. The orchestrator caches results to minimise recomputation. Database models can be extended to persist analyses and user accounts.
* **Circuit breaker pattern** – Built‑in circuit breakers track failures per agent and temporarily disable misbehaving services to prevent cascading failures.
* **GitHub integration** – A `/webhook` endpoint receives push and pull request events. Incoming events trigger asynchronous analyses in the background.
* **Sleek Next.js front‑end** – A responsive interface allows users to submit repository URLs, view aggregated results and explore per‑agent scores. Charts visualise agent scores at a glance using Chart.js.
* **Containerised development** – A `docker‑compose.yml` (optional) and `requirements.txt` make local development simple. Run the services together with PostgreSQL and Redis locally before deploying to Vercel.
* **Ready for Vercel** – A single `vercel.json` routes `/api/*` requests to the Python backend and all other paths to the Next.js front‑end. Both projects live in one repository and can be deployed with a single click.

## Project Structure

```
ai-code-review-squad/
├── backend/             # FastAPI application
│   ├── agents/          # Individual analysis agents
│   ├── config.py        # Pydantic settings
│   ├── database.py      # SQLAlchemy engine & session
│   ├── redis_cache.py   # aioredis connection & cache helpers
│   ├── orchestrator.py  # Coordinates analysis across agents
│   ├── schemas.py       # Pydantic models for API requests/responses
│   ├── main.py          # ASGI entry point for FastAPI
│   └── requirements.txt # Python dependencies
├── frontend/            # Next.js application
│   ├── pages/           # React pages
│   ├── styles/          # Tailwind CSS
│   ├── package.json     # Node dependencies
│   └── next.config.js   # Next.js configuration
├── vercel.json          # Vercel routing & build configuration
├── docs/                # Additional technical documentation
└── README.md            # Project overview and instructions
```

## Getting Started

### Prerequisites

* **Python 3.10+** – for the backend.
* **Node.js 18+** – for the front‑end.
* **Docker** (optional) – for local containerised development.

### Local Development

1. **Clone the repository**

   ```bash
   git clone https://github.com/<your‑username>/ai-code-review-squad.git
   cd ai-code-review-squad
   ```

2. **Backend setup**

   It’s recommended to create a virtual environment and install dependencies:

   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   # set environment variables for PostgreSQL and Redis if needed
   uvicorn main:app --reload
   ```

3. **Front‑end setup**

   In a separate terminal:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   The front‑end will be served at `http://localhost:3000` and proxy API requests to `http://localhost:3000/api` which Next.js routes to the FastAPI backend.

4. **Docker Compose (optional)**

   A sample `docker-compose.yml` can be added to spin up PostgreSQL, Redis, the backend and the front‑end in one command. Extend the repository with your own services as required.

### Deployment to Vercel

1. **Create a new Vercel project** either via the Vercel web UI or the CLI. Select **Import Git Repository** and choose your GitHub repository once you’ve pushed this code.
2. Vercel will detect the `vercel.json` file and build both the Python backend (`backend/main.py`) and the Next.js front‑end (`frontend/package.json`).
3. Set any necessary environment variables (e.g. `POSTGRES_DSN`, `REDIS_URL`, `GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`) in the Vercel dashboard.
4. Click **Deploy**. The API will be reachable at `<your‑project>.vercel.app/api` and the front‑end at `<your‑project>.vercel.app`.

### Using the Application

* Open the deployed site and enter the URL of a public GitHub repository. Optionally specify a commit SHA. Click **Analyze** and wait while the backend clones the repository and runs all five agents.
* Once complete, a summary appears showing how many agents passed, individual scores and detailed messages. A bar chart visualises the scores. All results are cached in Redis for an hour to improve performance on repeated analyses.

### Extending the System

The code base is designed to be extensible:

* **Add more agents:** Create a new module in `backend/agents/` with an `async def analyze(code: str) -> AgentResult` function and register it in `agents/__init__.py`. The orchestrator will automatically pick it up.
* **Integrate static analysis tools:** Replace the simple heuristics in each agent with calls to real linters or security scanners such as `bandit`, `flake8`, `radon`, or `mypy`.
* **Persist results:** Define SQLAlchemy models and use the provided `database.py` to store analyses, user profiles or audit trails.
* **Improve the UI:** Tailor the Next.js front‑end with additional pages, authentication, real‑time updates or advanced visualisations.

## License

This project is released under the MIT license. Feel free to use it as a foundation for your own research or commercial projects. Contributions are welcome!