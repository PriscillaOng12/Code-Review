"""Namespace package for AI code review agents.

Each module implements a specialised code analysis agent. Agents take
source code as input and return an instance of :class:`AgentResult`
describing whether the code passed a set of checks, along with a
numeric score and descriptive messages. To add a new agent simply
create a new module with an `analyze` coroutine that accepts the
repository code as a string and returns an AgentResult.
"""

__all__ = ["security", "performance", "style", "logic", "architecture"]