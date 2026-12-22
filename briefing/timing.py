"""Tiny logging helper: every line shows the clock time and seconds since the run started."""

import time
from datetime import datetime

_START = time.monotonic()


def log(message: str) -> None:
    elapsed = time.monotonic() - _START
    print(f"[{datetime.now():%H:%M:%S} +{elapsed:6.1f}s] {message}", flush=True)
