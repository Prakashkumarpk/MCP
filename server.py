# -------------------------Single MCP File----------------------------

# import logging
# import math
# import sys
# from typing import Annotated

# from pydantic import Field
# from mcp.server import MCPServer
# from mcp.server.mcpserver.exceptions import ToolError
# from mcp.types import ToolAnnotations

# # Always log to stderr so stdout stays pure JSON-RPC for stdio transport
# logging.basicConfig(level=logging.INFO, stream=sys.stderr)
# logger = logging.getLogger("calculator")

# mcp = MCPServer("Calculator")

# SAFE_READ_ONLY = ToolAnnotations(
#     read_only_hint=True,
#     destructive_hint=False,
#     idempotent_hint=True,
#     open_world_hint=False,
# )


# @mcp.tool(title="Divide Numbers", annotations=SAFE_READ_ONLY)
# def divide(
#     numerator: Annotated[float, Field(description="The number to be divided")],
#     denominator: Annotated[float, Field(description="The non-zero divisor")],
# ) -> float:
#     """Divide numerator by denominator and return the exact quotient."""
#     logger.info("Dividing %s by %s", numerator, denominator)
#     if denominator == 0:
#         # ToolError sends a readable message back to the LLM instead of a generic crash
#         raise ToolError("Cannot divide by zero. Provide a non-zero denominator.")
#     return numerator / denominator


# @mcp.resource("calc://constants", mime_type="application/json")
# def get_math_constants() -> dict[str, float]:
#     """Read-only common mathematical constants."""
#     return {"pi": math.pi, "e": math.e, "tau": math.tau}



# if __name__ == "__main__":
#     mcp.run()
# --------------------------------------------------------XXX----------------------------------------------------

import logging
import math
import sys
from typing import Annotated

from pydantic import Field
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import calculator
from calculator import CalculationHistory

# Always log to stderr so stdout stays pure JSON-RPC on stdio transport
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("calculator")

mcp = MCPServer("Calculator")
history = CalculationHistory()

SAFE_CALC = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)

DESTRUCTIVE_RESET = ToolAnnotations(
    read_only_hint=False,
    destructive_hint=True,   # Signals Hosts to ask the user before wiping state
    idempotent_hint=True,
    open_world_hint=False,
)


# ---------------------------------------------------------
# 1. TOOLS (Model-Controlled Actions)
# ---------------------------------------------------------
@mcp.tool(title="Add Numbers", annotations=SAFE_CALC)
def add(
    a: Annotated[float, Field(description="First number")],
    b: Annotated[float, Field(description="Second number")],
) -> float:
    """Add two numbers and return the exact sum."""
    result = calculator.add(a, b)
    history.record(f"{a} + {b}", result)
    logger.info("add(%s, %s) = %s", a, b, result)
    return result


@mcp.tool(title="Subtract Numbers", annotations=SAFE_CALC)
def subtract(
    a: Annotated[float, Field(description="Number to subtract from")],
    b: Annotated[float, Field(description="Number to subtract")],
) -> float:
    """Subtract b from a and return the exact difference."""
    result = calculator.subtract(a, b)
    history.record(f"{a} - {b}", result)
    logger.info("subtract(%s, %s) = %s", a, b, result)
    return result


@mcp.tool(title="Multiply Numbers", annotations=SAFE_CALC)
def multiply(
    a: Annotated[float, Field(description="First factor")],
    b: Annotated[float, Field(description="Second factor")],
) -> float:
    """Multiply two numbers and return the exact product."""
    result = calculator.multiply(a, b)
    history.record(f"{a} * {b}", result)
    logger.info("multiply(%s, %s) = %s", a, b, result)
    return result


@mcp.tool(title="Divide Numbers", annotations=SAFE_CALC)
def divide(
    numerator: Annotated[float, Field(description="The number to be divided")],
    denominator: Annotated[float, Field(description="The non-zero divisor")],
) -> float:
    """Divide numerator by denominator and return the exact quotient."""
    try:
        result = calculator.divide(numerator, denominator)
    except ZeroDivisionError as exc:
        raise ToolError(str(exc)) from exc
    history.record(f"{numerator} / {denominator}", result)
    logger.info("divide(%s, %s) = %s", numerator, denominator, result)
    return result


@mcp.tool(title="Power", annotations=SAFE_CALC)
def power(
    base: Annotated[float, Field(description="Base number")],
    exponent: Annotated[float, Field(description="Exponent to raise the base to")],
) -> float:
    """Raise base to the given exponent and return the result."""
    result = calculator.power(base, exponent)
    history.record(f"{base} ^ {exponent}", result)
    logger.info("power(%s, %s) = %s", base, exponent, result)
    return result


@mcp.tool(title="Square Root", annotations=SAFE_CALC)
def square_root(
    value: Annotated[float, Field(description="Non-negative number")],
) -> float:
    """Return the exact square root of a non-negative number."""
    try:
        result = calculator.square_root(value)
    except ValueError as exc:
        raise ToolError(str(exc)) from exc
    history.record(f"sqrt({value})", result)
    logger.info("square_root(%s) = %s", value, result)
    return result


@mcp.tool(title="Clear Calculation History", annotations=DESTRUCTIVE_RESET)
def clear_history() -> dict[str, object]:
    """Permanently clear all saved calculations from the current session."""
    removed = history.clear()
    logger.info("Cleared %s history entries", removed)
    return {"cleared_entries": removed}


# ---------------------------------------------------------
# 2. RESOURCES (App-Controlled Read-Only Data)
# ---------------------------------------------------------
@mcp.resource("calc://constants", mime_type="application/json")
def get_math_constants() -> dict[str, float]:
    """Read-only common mathematical constants."""
    return {"pi": math.pi, "e": math.e, "tau": math.tau}


@mcp.resource("calc://history", mime_type="application/json")
def get_calculation_history() -> dict[str, object]:
    """Read-only log of all calculations run in this session."""
    entries = history.all()
    return {"count": len(entries), "entries": entries}


@mcp.resource("calc://history/last/{count}", mime_type="application/json")
def get_recent_history(count: str) -> dict[str, object]:
    """Read-only log of the last N calculations (Resource Template)."""
    try:
        n = int(count)
        entries = history.recent(n)
    except ValueError:
        return {"error": "count must be a positive integer (e.g., 3)."}
    return {"requested": n, "entries": entries}


# ---------------------------------------------------------
# 3. PROMPT (User-Controlled /Slash Template)
# ---------------------------------------------------------
@mcp.prompt(title="Solve Word Problem")
def solve_word_problem(
    problem: Annotated[str, Field(description="The math word problem to solve step by step")],
) -> str:
    """Instruct the AI to solve a word problem using only calculator tools—no mental math."""
    return (
        f"Solve this word problem step by step:\n\n{problem}\n\n"
        "Rules:\n"
        "1. Break the problem into numbered arithmetic steps.\n"
        "2. Call the Calculator MCP tools for every single calculation—never compute in your head.\n"
        "3. State the final answer clearly at the end."
    )


if __name__ == "__main__":
    mcp.run()