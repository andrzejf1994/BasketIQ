from datetime import UTC, datetime
from email.utils import parsedate_to_datetime


class RateLimited(Exception):
    def __init__(self, wait):
        self.wait = wait


def check_rate(response):
    if response.status not in (429, 503):
        return
    value = response.headers.get("Retry-After", "60")
    try:
        wait = int(value)
    except ValueError:
        try:
            wait = (
                int((parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
                + 1
            )
        except TypeError, ValueError:
            wait = 60
    raise RateLimited(max(1, wait))
