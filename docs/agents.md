# Agent Implementation Details

This document outlines the purpose and implementation of each agent in the AI Code Review Squad. Agents are responsible for analysing distinct aspects of a code base. Each agent consumes a concatenated string of Python source code and produces an `AgentResult` comprising a boolean `passed` flag, a numerical `score` between 0 and 1, a dictionary of `details`, and human‑readable `messages`.

## Security Agent

**Module:** `backend/agents/security.py`

The security agent scans the code for potentially dangerous constructs using regular expressions. It looks for usage of:

* `eval(...)`
* `exec(...)`
* `os.system(...)`
* `subprocess.call(...)`
* `pickle.load(...)`

The number of matches relative to the total lines of code determines the score. If no insecure patterns are found the agent passes. Real implementations should invoke tools such as [Bandit](https://bandit.readthedocs.io/en/latest/) or [Semgrep](https://semgrep.dev/).

## Performance Agent

**Module:** `backend/agents/performance.py`

Using Python’s `ast` module, the performance agent traverses the abstract syntax tree to count loop structures (`for` and `while`). It records both the total number of loops and the deepest level of nesting. Deep nesting and many loops reduce the score. Code that cannot be parsed returns a score of zero. To improve accuracy you could integrate the [Radon](https://radon.readthedocs.io/en/latest/) library to calculate cyclomatic complexity.

## Style Agent

**Module:** `backend/agents/style.py`

The style agent enforces a handful of PEP8 rules:

* Lines longer than 120 characters.
* Trailing whitespace.
* Indentation levels not divisible by 4 spaces.

The ratio of violations to total lines of code determines the score. When no issues are found the agent passes. For comprehensive style checking you could call [Flake8](https://flake8.pycqa.org/en/latest/) or [Black](https://black.readthedocs.io/en/stable/).

## Logic Agent

**Module:** `backend/agents/logic.py`

The logic agent uses an AST visitor to detect unreachable code following a `return` within functions and counts the presence of `print` statements (which should be replaced with proper logging). It also scans for `TODO` or `FIXME` comments using simple substring matching. Every detected issue decreases the score. Extending this agent with static type analysis using [mypy](https://github.com/python/mypy) or linting with [Pylint](https://pylint.readthedocs.io/en/latest/) would increase its usefulness.

## Architecture Agent

**Module:** `backend/agents/architecture.py`

The architecture agent reasons about the structural properties of the code base. It parses the AST to count function and class definitions and computes their ratio. A very low ratio of classes to functions may indicate a flat or procedural design. It also penalises huge code bases by measuring total lines of code. These heuristics are simplistic; a sophisticated version might analyse directory structure, module cohesion and adherence to architectural patterns (e.g., MVC, Clean Architecture).

## Adding Your Own Agents

To implement a new agent:

1. Create a new module in `backend/agents/` (e.g., `myagent.py`).
2. Implement `async def analyze(code: str) -> AgentResult` to perform your analysis. It should never block the event loop; perform heavy computation in a thread or process pool if needed.
3. Import your module in `backend/agents/__init__.py` by adding it to the `__all__` list.

The orchestrator will automatically discover and execute the new agent.