"""Architecture analysis agent.

This agent evaluates high-level architectural characteristics of the
repository. It looks at the overall size of the code base and
composition of functions vs. classes to infer whether the project is
structured in a modular way. In a real-world scenario this agent
could inspect directory structure, package boundaries and adherence
to design patterns. Here we approximate with simple heuristics.
"""

import ast
from typing import List

from ..schemas import AgentResult


async def analyze(code: str) -> AgentResult:
    """Analyse architecture of the code base.

    Parameters
    ----------
    code: str
        Combined source of the repository.

    Returns
    -------
    AgentResult
        Contains architecture score and messages.
    """
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return AgentResult(
            agent_name="architecture",
            passed=False,
            score=0.0,
            details={"error": "Syntax error"},
            messages=["Cannot parse code for architecture analysis."],
        )

    total_lines = len(code.splitlines()) or 1
    func_defs: List[ast.FunctionDef] = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    class_defs: List[ast.ClassDef] = [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    num_funcs = len(func_defs)
    num_classes = len(class_defs)

    # Heuristic: favour code bases with a healthy ratio of classes to functions
    if num_funcs == 0:
        ratio = 1.0 if num_classes > 0 else 0.5
    else:
        ratio = num_classes / num_funcs

    # Score factors: small enough file size (avoid monolithic files), and balanced ratio
    size_penalty = min(0.5, total_lines / 5000)  # penalise huge code bases
    ratio_score = min(1.0, ratio * 2)  # if ratio>=0.5, full marks
    score = max(0.0, 1.0 - size_penalty) * ratio_score
    passed = score > 0.5
    messages: List[str] = []
    messages.append(f"Repository contains {num_funcs} functions and {num_classes} classes.")
    if total_lines > 1000:
        messages.append(
            f"Large monolithic codebase detected ({total_lines} lines). Consider modularising your project."
        )
    if ratio < 0.3:
        messages.append(
            "Low class-to-function ratio; consider using classes or modules to improve structure."
        )
    if ratio >= 0.3 and total_lines <= 1000:
        messages.append("Code structure appears well balanced between classes and functions.")

    return AgentResult(
        agent_name="architecture",
        passed=passed,
        score=round(score, 2),
        details={"lines": total_lines, "functions": num_funcs, "classes": num_classes, "ratio": ratio},
        messages=messages,
    )