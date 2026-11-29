"""Interface for comparing paired evaluation items under a shared rubric."""

from typing import Iterable


def compare_eval(lines: Iterable[str]) -> dict:
    """Accept UTF-8-decoded JSONL lines and return the evaluation contract result."""
    raise NotImplementedError("compare_eval is reserved for the maintainer")
