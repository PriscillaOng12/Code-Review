"""Security analysis agent.

This agent scans the provided source code for common insecure patterns
such as usage of `eval`, `exec`, or executing shell commands. It
returns a score between 0 and 1 representing how secure the code
appears. A score of 1 means no insecure patterns were found. The
analysis is intentionally simple for demonstration purposes but can
be extended to integrate tools like Bandit or Semgrep for deeper
analysis.
"""

import re
from typing import List

from ..schemas import AgentResult


INSECURE_PATTERNS = [
    re.compile(r"\beval\("),
    re.compile(r"\bexec\("),
    re.compile(r"os\.system\("),
    re.compile(r"subprocess\.call\("),
    re.compile(r"pickle\.load\("),
]


async def analyze(code: str) -> AgentResult:
    """Perform a security analysis on the given code.

    Parameters
    ----------
    code: str
        Source code of the repository concatenated into a single
        string. In a real implementation this would iterate over
        files; here we scan the combined code for insecure patterns.

    Returns
    -------
    AgentResult
        Contains the security score and messages describing
        discovered issues.
    """
    total_lines = len(code.splitlines()) or 1
    insecure_hits: List[str] = []
    for pattern in INSECURE_PATTERNS:
        matches = pattern.findall(code)
        insecure_hits.extend(matches)

    num_hits = len(insecure_hits)
    score = max(0.0, 1.0 - (num_hits / (total_lines / 10)))  # adjust by lines
    passed = num_hits == 0
    messages = []
    if num_hits > 0:
        messages.append(f"Detected {num_hits} insecure code patterns such as {', '.join(set(insecure_hits))}.")
    else:
        messages.append("No obvious insecure patterns detected.")

    return AgentResult(
        agent_name="security",
        passed=passed,
        score=round(score, 2),
        details={"insecure_count": num_hits},
        messages=messages,
    )