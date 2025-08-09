"""Performance analysis agent.

This agent provides a very rough heuristic of performance issues by
counting the number of nested loops and recursion. Real-world
analysis would integrate profiling tools or static analysis libraries
like ``radon`` to compute cyclomatic complexity and hotspots. The
score decreases as the number of deeply nested loops increases.
"""

import ast
from typing import List

from ..schemas import AgentResult


class LoopVisitor(ast.NodeVisitor):
    """AST visitor to count nested loops in Python code."""

    def __init__(self) -> None:
        self.nested_levels: List[int] = []
        self.current_depth = 0

    def generic_visit(self, node):
        if isinstance(node, (ast.For, ast.While)):
            self.current_depth += 1
            self.nested_levels.append(self.current_depth)
            super().generic_visit(node)
            self.current_depth -= 1
        else:
            super().generic_visit(node)


async def analyze(code: str) -> AgentResult:
    """Assess performance by counting nested loops.

    Parameters
    ----------
    code: str
        Combined source code of the repository.

    Returns
    -------
    AgentResult
        Performance score and messages indicating potential issues.
    """
    visitor = LoopVisitor()
    try:
        tree = ast.parse(code)
        visitor.visit(tree)
    except SyntaxError:
        # If the code cannot be parsed we assume worst-case
        return AgentResult(
            agent_name="performance",
            passed=False,
            score=0.0,
            details={"error": "Syntax error in code"},
            messages=["Failed to parse repository code, cannot assess performance."],
        )

    nested_levels = visitor.nested_levels
    deep_nesting = max(nested_levels) if nested_levels else 0
    total_loops = len(nested_levels)

    # Heuristic: penalise deep nesting and many loops; cap minimum score at 0
    score = max(0.0, 1.0 - (0.1 * deep_nesting + 0.05 * total_loops))
    passed = deep_nesting <= 2
    messages = []
    if deep_nesting > 2:
        messages.append(
            f"Found deeply nested loops (depth {deep_nesting}). Consider refactoring for better performance."
        )
    else:
        messages.append("No significant performance issues detected in loop structures.")

    return AgentResult(
        agent_name="performance",
        passed=passed,
        score=round(score, 2),
        details={"deepest_nesting": deep_nesting, "total_loops": total_loops},
        messages=messages,
    )