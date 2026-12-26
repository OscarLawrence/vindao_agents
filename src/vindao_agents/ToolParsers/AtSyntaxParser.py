"""Default parser implementation using @-syntax for tool calls."""

# stdlib
import io
import re
import tokenize

# local
from .ToolParser import ToolParser


class AtSyntaxParser(ToolParser):
    """Parser for tool calls in the format @tool_name(...).

    This is the default parser implementation that detects tool calls
    using the @-syntax convention (e.g., @read_file('path/to/file.txt')).
    """

    def parse(self, content: str, tool_names: list[str]) -> tuple[str, str] | None:
        """Parse a tool call using @-syntax from the given content.

        A call only counts when the @ is the first thing on its line, so that
        calls mentioned in running text are not executed.

        Args:
            content: The text content to parse for tool calls
            tool_names: List of available tool names to match against

        Returns:
            A tuple of (tool_name, tool_call) if found, where tool_call
            has the @ symbol removed. Returns None if no tool call is detected.

        Examples:
            >>> parser = AtSyntaxParser()
            >>> parser.parse("Let me look.\\n@read_file('test.txt')", ["read_file"])
            ('read_file', "read_file('test.txt')")
        """
        names = "|".join(re.escape(name) for name in tool_names)
        # Only the first candidate counts: anything after an unfinished call may be part of its arguments.
        match = re.search(rf"^[ \t]*@({names})[ \t]*\(", content, re.MULTILINE) if names else None
        if not match:
            return None

        source = content[match.start(1) :]
        end = self._find_call_end(source)
        if end is None:
            return None
        return match.group(1), source[:end]

    def _find_call_end(self, source: str) -> int | None:
        """Return the offset just past the parenthesis closing the call, or None if it is not closed yet."""
        line_offsets = [0]
        for line in io.StringIO(source):
            line_offsets.append(line_offsets[-1] + len(line))

        depth = 0
        try:
            for token in tokenize.generate_tokens(io.StringIO(source).readline):
                if token.type != tokenize.OP:
                    continue
                if token.string in ("(", "[", "{"):
                    depth += 1
                elif token.string in (")", "]", "}"):
                    depth -= 1
                    if depth == 0:
                        row, column = token.end
                        return line_offsets[row - 1] + column
        except (tokenize.TokenError, SyntaxError):
            return None
        return None

    def get_instructions(self) -> str:
        """Get instructions for the LLM on how to format tool calls using @-syntax.

        Returns:
            Instructions explaining the @-syntax format for tool calls.
        """
        return """You can call the functions like normal python functions, but need to prepend your call with a @ symbol.
A call is only executed when it starts on its own line, outside of running text.
Arguments must be literal values (strings, numbers, lists, ...), not variables or expressions.
Use triple-quoted strings for multi-line arguments.
Functions will be executed immediately and you will be reinvoked with the functions response available
You will be reinvoked until no function call is detected within your response
You can disable tool calling by starting your response with: @DISABLE_TOOL_CALL@

## Example function call

def read_file(file_path: str) -> str:
    '''Reads the content of a file and returns it as a string.'''

Usage:
@read_file('README.md')"""
