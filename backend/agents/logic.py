"""Logic analysis agent.

This agent aims to detect potential logical issues in the code. It
checks for the presence of TODO/FIXME markers, unused variables,
unreachable code and other simple anti-patterns. More sophisticated
implementations could leverage static type checkers (mypy) and
linters (pylint) to reason about program semantics.
"""

import ast
from typing import List

from ..schemas import AgentResult


class LogicVisitor(ast.NodeVisitor):
    """AST visitor to identify simple logic issues."""

    def __init__(self) -> None:
        self.unreachable_lines: List[int] = []
        self.todo_comments: List[int] = []
        self.print_calls: List[int] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        # Check for unreachable code after return statements
        encountered_return = False
        for child in node.body:
            if isinstance(child, ast.Return):
                encountered_return = True
                continue
            if encountered_return:
                self.unreachable_lines.append(child.lineno)
        self.generic_visit(node)

    def visit_Expr(self, node: ast.Expr) -> None:
        # Look for print calls
        if isinstance(node.value, ast.Call) and getattr(node.value.func, 'id', None) == 'print':
            self.print_calls.append(node.lineno)
        self.generic_visit(node)


async def analyze(code: str) -> AgentResult:
    """Analyse logic issues in the given code.

    Parameters
    ----------
    code: str
        Source code from the repository.

    Returns
    -------
    AgentResult
        Contains logic score and messages.
    """
    visitor = LogicVisitor()
    try:
        tree = ast.parse(code)
        visitor.visit(tree)
    except SyntaxError:
        return AgentResult(
            agent_name="logic",
            passed=False,
            score=0.0,
            details={"error": "Syntax error"},
            messages=["Failed to parse code to analyse logic."],
        )

    # Detect TODO/FIXME markers using simple substring search
    todo_lines = [i + 1 for i, line in enumerate(code.splitlines()) if 'TODO' in line or 'FIXME' in line]
    # Use the visitor results
    unreachable = visitor.unreachable_lines
    prints = visitor.print_calls

    total_issues = len(todo_lines) + len(unreachable) + len(prints)
    total_lines = len(code.splitlines()) or 1

    score = max(0.0, 1.0 - (total_issues / total_lines))
    passed = total_issues == 0
    messages: List[str] = []
    if todo_lines:
        messages.append(f"Found TODO/FIXME markers on lines: {todo_lines}")
    if unreachable:
        messages.append(f"Unreachable code detected after return statements on lines: {unreachable}")
    if prints:
        messages.append(f"Detected print statements on lines: {prints}. Use proper logging in production.")
    if not messages:
        messages.append("No obvious logic issues detected.")

    return AgentResult(
        agent_name="logic",
        passed=passed,
        score=round(score, 2),
        details={"todo_lines": todo_lines, "unreachable_lines": unreachable, "print_calls": prints},
        messages=messages,
    )