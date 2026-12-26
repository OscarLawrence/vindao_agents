"""Tests for the @-syntax tool call parser."""

# third party
import pytest

# local
from vindao_agents.ToolParsers import AtSyntaxParser

TOOLS = ["bash", "write_file"]


@pytest.mark.parametrize(
    "call",
    [
        'write_file("a.py", "print(len(str(1)))")',
        'bash("echo :)")',
        'write_file("a.py", """def f():\n    return (1)\n""")',
        'write_file(\n    "a.txt",\n    content="x",\n)',
        'write_file("ü.txt", "héllo )")',
    ],
)
def test_parses_complete_call(call):
    result = AtSyntaxParser().parse(f"Sure.\n  @{call}\ntrailing text (", TOOLS)
    assert result == (call.split("(")[0], call)


@pytest.mark.parametrize(
    "content",
    [
        "Do not run @bash('rm x') yet",
        "`@bash('ls')`",
        '@bash("echo :)',
        '@write_file("a.md", """\n@bash("rm x")\n',
        "@unknown('x')",
    ],
)
def test_ignores_non_calls(content):
    assert AtSyntaxParser().parse(content, TOOLS) is None


def test_no_tools():
    assert AtSyntaxParser().parse("@bash('ls')", []) is None
