"""Pydantic models defining request/response schemas.

These models provide strong typing for inbound requests and outbound
responses. Using explicit schemas helps document the API and
integrates seamlessly with FastAPI's OpenAPI generation.
"""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class RepositoryInfo(BaseModel):
    """Metadata about a GitHub repository."""

    name: str
    url: str
    branch: Optional[str] = "main"


class AnalysisRequest(BaseModel):
    """Request body for triggering an analysis.

    Attributes
    ----------
    repo_url: URL of the GitHub repository to analyse.
    commit_hash: Optional commit SHA to analyse a specific state of the
        repository. If omitted the default branch is used.
    """

    repo_url: str = Field(..., description="GitHub repository URL")
    commit_hash: Optional[str] = Field(
        None, description="Optional specific commit SHA to analyse"
    )


class AgentResult(BaseModel):
    """Result returned by an individual agent."""

    agent_name: str
    passed: bool
    score: float
    details: Dict[str, any] = Field(default_factory=dict)
    messages: List[str] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    """Aggregated response from all agents."""

    repo: RepositoryInfo
    results: List[AgentResult]
    summary: Optional[str] = None

    def overall_passed(self) -> bool:
        """Return True if all agents passed the analysis."""
        return all(r.passed for r in self.results)