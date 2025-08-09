"""Orchestrator responsible for coordinating analysis across agents.

This module exposes an `analyze_repository` coroutine which accepts a
repository URL and optional commit hash. It first checks the cache
for a precomputed analysis, then concurrently invokes each agent to
analyse the code. Results are aggregated into an :class:`AnalysisResponse`.
If an agent repeatedly fails it is temporarily disabled via a simple
circuit breaker mechanism to protect the system from cascading
failures.
"""

import asyncio
import hashlib
import logging
import os
import shutil
import tempfile
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from git import Repo, GitCommandError  # type: ignore

from . import agents
from .config import get_settings
from .redis_cache import cache_get, cache_set
from .schemas import AgentResult, AnalysisRequest, AnalysisResponse, RepositoryInfo

settings = get_settings()
logger = logging.getLogger(__name__)
logging.basicConfig(level=settings.LOG_LEVEL)


@dataclass
class CircuitBreaker:
    """Simple circuit breaker implementation for microservices."""

    failure_threshold: int = 3
    recovery_timeout: int = 120  # seconds before attempting to recover
    state: str = field(default="closed")  # closed, open, half-open
    failure_count: int = field(default=0)
    last_failure_time: Optional[float] = field(default=None)

    def can_execute(self) -> bool:
        """Return whether the circuit is closed or half-open and ready to test."""
        if self.state == "closed":
            return True
        if self.state == "open":
            # Allow a test execution after timeout
            if self.last_failure_time is None:
                return False
            import time

            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "half-open"
                return True
            return False
        if self.state == "half-open":
            return True
        return True

    def record_success(self) -> None:
        self.failure_count = 0
        self.state = "closed"
        self.last_failure_time = None

    def record_failure(self) -> None:
        import time

        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "open"


# Initialise circuit breakers per agent
circuit_breakers: Dict[str, CircuitBreaker] = {
    name: CircuitBreaker() for name in agents.__all__
}


async def clone_repository(repo_url: str, commit: Optional[str] = None) -> Tuple[str, str]:
    """Clone the given repository into a temporary directory.

    Returns
    -------
    Tuple[str, str]
        Path to the cloned repository and the commit that was checked out.

    Raises
    ------
    GitCommandError
        If the repository cannot be cloned.
    """
    tmp_dir = tempfile.mkdtemp(prefix="repo_clone_")
    logger.info(f"Cloning repository {repo_url} into {tmp_dir}")
    try:
        repo = Repo.clone_from(repo_url, tmp_dir)
        if commit:
            repo.git.checkout(commit)
            checked_out = commit
        else:
            checked_out = repo.head.commit.hexsha
    except GitCommandError as exc:
        logger.error(f"Failed to clone repository {repo_url}: {exc}")
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise
    return tmp_dir, checked_out


def read_repository_code(repo_path: str) -> str:
    """Concatenate all Python source files from the repository into one string.

    Only `.py` files under the repository root are read. In a real
    system you might traverse directories, respect .gitignore, and
    support multiple languages. To limit memory usage the contents
    are truncated after 100k characters, sufficient for analysis.
    """
    contents: List[str] = []
    char_limit = 100_000
    for root, _, files in os.walk(repo_path):
        for fname in files:
            if fname.endswith(".py"):
                fpath = os.path.join(root, fname)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        data = f.read()
                        contents.append(data)
                        if sum(len(c) for c in contents) > char_limit:
                            break
                except Exception as exc:
                    logger.warning(f"Failed to read file {fpath}: {exc}")
        if sum(len(c) for c in contents) > char_limit:
            break
    return "\n".join(contents)[:char_limit]


async def analyse_repository(request: AnalysisRequest) -> AnalysisResponse:
    """Analyse a GitHub repository using all agents.

    This is the primary orchestration function. It coordinates
    repository cloning, caching, concurrent agent execution and
    aggregation of results.
    """
    # Build a cache key from repo and commit
    cache_key = hashlib.sha256(f"{request.repo_url}:{request.commit_hash}".encode()).hexdigest()
    cached = await cache_get(cache_key)
    if cached:
        logger.info(f"Returning cached result for {request.repo_url}@{request.commit_hash}")
        import json

        data = json.loads(cached)
        # Deserialize into AnalysisResponse
        results = [AgentResult(**r) for r in data["results"]]
        return AnalysisResponse(repo=RepositoryInfo(**data["repo"]), results=results, summary=data.get("summary"))

    # Clone repository
    try:
        repo_path, checked_out = await asyncio.get_event_loop().run_in_executor(
            None, clone_repository, request.repo_url, request.commit_hash
        )
    except Exception as exc:
        # Return failure response
        logger.error(f"Error cloning repository: {exc}")
        repo_info = RepositoryInfo(name=os.path.basename(request.repo_url.rstrip('/')), url=request.repo_url)
        failure_result = AgentResult(
            agent_name="clone",
            passed=False,
            score=0.0,
            details={"error": str(exc)},
            messages=["Failed to clone repository; analysis aborted."],
        )
        return AnalysisResponse(repo=repo_info, results=[failure_result], summary="Clone failed.")

    # Read code
    code = await asyncio.get_event_loop().run_in_executor(None, read_repository_code, repo_path)

    # Prepare tasks for each agent respecting circuit breakers
    tasks = []
    agent_names: List[str] = []
    for agent_name in agents.__all__:
        cb = circuit_breakers[agent_name]
        if not cb.can_execute():
            logger.warning(f"Circuit open for agent {agent_name}, skipping execution.")
            result = AgentResult(
                agent_name=agent_name,
                passed=False,
                score=0.0,
                details={},
                messages=["Agent unavailable due to repeated failures (circuit open)."],
            )
            tasks.append(asyncio.create_task(asyncio.sleep(0, result)))
            agent_names.append(agent_name)
            continue
        # Fetch the agent function
        agent_module = getattr(agents, agent_name)
        coro = agent_module.analyze(code)
        tasks.append(coro)
        agent_names.append(agent_name)

    # Run agents concurrently with timeout per agent
    results: List[AgentResult] = []
    for agent_name, task in zip(agent_names, tasks):
        cb = circuit_breakers[agent_name]
        try:
            result = await asyncio.wait_for(task, timeout=settings.AGENT_TIMEOUT)
            # Reset circuit breaker on success
            cb.record_success()
            results.append(result)
        except Exception as exc:
            logger.error(f"Agent {agent_name} failed: {exc}")
            cb.record_failure()
            results.append(
                AgentResult(
                    agent_name=agent_name,
                    passed=False,
                    score=0.0,
                    details={"error": str(exc)},
                    messages=[f"Agent {agent_name} encountered an error during analysis."],
                )
            )

    # Create aggregated response
    repo_info = RepositoryInfo(
        name=os.path.basename(request.repo_url.rstrip('/')),
        url=request.repo_url,
        branch=request.commit_hash or checked_out,
    )
    # Compose summary
    passes = sum(1 for r in results if r.passed)
    summary = f"{passes}/{len(results)} agents passed their checks."
    response = AnalysisResponse(repo=repo_info, results=results, summary=summary)

    # Persist in cache
    try:
        import json

        json_data = {
            "repo": repo_info.dict(),
            "results": [r.dict() for r in results],
            "summary": summary,
        }
        await cache_set(cache_key, json.dumps(json_data), expire=3600)
    except Exception as exc:
        logger.warning(f"Failed to cache analysis result: {exc}")

    # Clean up cloned repo
    shutil.rmtree(repo_path, ignore_errors=True)

    return response