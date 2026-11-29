"""Interface for comparing two resolved training configurations."""


def compare_config(a: dict, b: dict) -> dict:
    """Compare the supplied evidence and return ordered field differences."""
    raise NotImplementedError("compare_config is reserved for the maintainer")
