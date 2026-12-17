import math
from datetime import datetime, timezone


def add(a: float, b: float) -> float:
    return a + b


def subtract(a: float, b: float) -> float:
    return a - b


def multiply(a: float, b: float) -> float:
    return a * b


def divide(numerator: float, denominator: float) -> float:
    if denominator == 0:
        raise ZeroDivisionError("Cannot divide by zero. Provide a non-zero denominator.")
    return numerator / denominator


def power(base: float, exponent: float) -> float:
    return math.pow(base, exponent)


def square_root(value: float) -> float:
    if value < 0:
        raise ValueError("Cannot take the square root of a negative number.")
    return math.sqrt(value)


class CalculationHistory:
    """In-memory log of calculations performed during this server session."""

    def __init__(self) -> None:
        self._entries: list[dict[str, object]] = []

    def record(self, expression: str, result: float) -> dict[str, object]:
        entry = {
            "id": len(self._entries) + 1,
            "expression": expression,
            "result": result,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._entries.append(entry)
        return entry

    def all(self) -> list[dict[str, object]]:
        return list(self._entries)

    def recent(self, count: int) -> list[dict[str, object]]:
        if count <= 0:
            raise ValueError("count must be a positive integer.")
        return self._entries[-count:]

    def clear(self) -> int:
        cleared = len(self._entries)
        self._entries.clear()
        return cleared