"""Chronological pagination, retaining the provider's original timestamp."""

from datetime import datetime


def anchor(rows, field, previous):
    if not rows:
        return None
    try:
        dates = [datetime.fromisoformat(r[field]) for r in rows]
        if dates != sorted(dates, reverse=True) or (
            previous
            and (
                dates[0] > datetime.fromisoformat(previous)
                or dates[-1] >= datetime.fromisoformat(previous)
            )
        ):
            raise ValueError
        if len(dates) > 1 and dates[-1] == dates[-2]:
            raise ValueError
    except TypeError, KeyError, ValueError:
        raise ValueError("uncertain_boundary") from None
    return rows[-1][field]
