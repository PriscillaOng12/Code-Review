"""Style analysis agent.

This agent checks for basic PEP8 style issues such as long lines,
trailing whitespace and inconsistent indentation. In production you
would integrate a linter like flake8 or black to provide detailed
reports. Here we implement a few checks manually to illustrate the
concept.
"""

from typing import List

from ..schemas import AgentResult


MAX_LINE_LENGTH = 120


async def analyze(code: str) -> AgentResult:
    """Analyse code style.

    Parameters
    ----------
    code: str
        Source code to analyse.

    Returns
    -------
    AgentResult
        Contains style score and messages.
    """
    lines = code.splitlines()
    long_lines = [i + 1 for i, line in enumerate(lines) if len(line) > MAX_LINE_LENGTH]
    trailing_ws = [i + 1 for i, line in enumerate(lines) if line.rstrip() != line]
    indent_issues = []
    for i, line in enumerate(lines):
        stripped = line.lstrip()
        # Skip empty or comment lines
        if not stripped or stripped.startswith("#"):
            continue
        indent_length = len(line) - len(stripped)
        if indent_length % 4 != 0:
            indent_issues.append(i + 1)

    total_issues = len(long_lines) + len(trailing_ws) + len(indent_issues)
    total_lines = len(lines) or 1

    score = max(0.0, 1.0 - (total_issues / total_lines))
    passed = total_issues == 0
    messages: List[str] = []
    if long_lines:
        messages.append(f"{len(long_lines)} lines exceed {MAX_LINE_LENGTH} characters: {long_lines}")
    if trailing_ws:
        messages.append(f"{len(trailing_ws)} lines contain trailing whitespace: {trailing_ws}")
    if indent_issues:
        messages.append(f"{len(indent_issues)} lines have incorrect indentation (not multiples of 4 spaces): {indent_issues}")
    if not messages:
        messages.append("Code follows basic style guidelines.")

    return AgentResult(
        agent_name="style",
        passed=passed,
        score=round(score, 2),
        details={
            "long_lines": long_lines,
            "trailing_whitespace": trailing_ws,
            "indent_issues": indent_issues,
        },
        messages=messages,
    )