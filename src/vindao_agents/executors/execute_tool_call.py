"""Execute a tool call string using the provided tool."""

# stdlib
import ast
from typing import Any

# local
from vindao_agents.formatters import format_exception
from vindao_agents.Tool import Tool


def execute_tool_call(tool_call: str, tool: Tool) -> Any:
    """Execute a tool call written in python syntax.

    The call string comes from the model, so it is never evaluated. It is parsed
    into a syntax tree and only literal arguments are accepted. The tool itself
    still does whatever it is written to do (e.g. the bash tool runs commands).
    """
    try:
        node = ast.parse(tool_call, mode="eval").body
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == tool.name):
            raise ValueError(f"Expected a call to {tool.name}")
        args = [ast.literal_eval(arg) for arg in node.args]
        kwargs = {}
        for keyword in node.keywords:
            if keyword.arg is None:
                raise ValueError("Unpacking with ** is not supported")
            kwargs[keyword.arg] = ast.literal_eval(keyword.value)
        return tool.func(*args, **kwargs)
    except Exception as e:
        return format_exception(e)
