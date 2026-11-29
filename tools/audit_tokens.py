"""Interface for auditing optimizer-step supervision and training loss."""

from typing import Iterable


def audit_tokens(lines: Iterable[str]) -> dict:
    """Accept UTF-8-decoded JSONL lines and return the training contract result."""
    raise NotImplementedError("audit_tokens is reserved for the maintainer")
