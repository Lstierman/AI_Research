#!/usr/bin/env python3
"""Rate-limited, non-blocking beam client.

Policy asked for 2026-12-10: one request every >=3 s, but requests overlap
(asynchronous wait) instead of blocking serially. So this client

  * releases a new request slot every `min_interval` seconds (default 3.0),
  * allows up to `max_inflight` requests to be waiting at the same time,
  * returns as soon as the API answers (the caller's thread pool turns that into
    real parallelism).

Wall time for N requests is therefore ~max(N * min_interval, slowest request),
not N * latency.

Usage:
    from beam_client import Beam
    beam = Beam()                      # reads lit_triage/.env
    text = beam.complete(system, user, max_tokens=32768)

    with Beam() as beam: ...
"""
import json
import os
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
DEFAULT_MAX_TOKENS = 32768
DEFAULT_MIN_INTERVAL = 3.0
DEFAULT_MAX_INFLIGHT = 32


def load_env(path=None):
    path = path or ENV_FILE
    if not os.path.exists(path):
        return
    for line in open(path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


class Beam:
    def __init__(self, max_tokens=DEFAULT_MAX_TOKENS, min_interval=DEFAULT_MIN_INTERVAL,
                 max_inflight=DEFAULT_MAX_INFLIGHT, model=None, timeout=600):
        load_env()
        from openai import OpenAI
        self.model = model or os.environ.get("BEAM_MODEL", "beam-contributor")
        headers = {}
        if os.environ.get("OPENCODE_SESSION_HEADER"):
            headers["x-opencode-session"] = os.environ["OPENCODE_SESSION_HEADER"]
        self.client = OpenAI(api_key=os.environ["OPENCODE_CONSOLE_TOKEN"],
                             base_url=os.environ["BEAM_BASE_URL"],
                             default_headers=headers or None, timeout=timeout)
        self.default_max_tokens = max_tokens
        self.min_interval = float(min_interval)
        self.max_inflight = int(max_inflight)
        self._slot_lock = threading.Lock()
        self._next_slot = 0.0
        self._inflight = threading.BoundedSemaphore(self.max_inflight)
        self.requests = 0
        self._count_lock = threading.Lock()
        self.hit429 = threading.Event()

    # -- rate limiting -----------------------------------------------------
    def _wait_slot(self):
        with self._slot_lock:
            now = time.monotonic()
            slot = max(now, self._next_slot)
            self._next_slot = slot + self.min_interval
        delay = slot - time.monotonic()
        if delay > 0:
            time.sleep(delay)

    # -- request -----------------------------------------------------------
    def complete(self, system, user, max_tokens=None, attempts=3, temperature=0):
        """Send one chat request; returns content (may be None if the model only reasoned)."""
        payload = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        last = None
        for attempt in range(attempts):
            self._wait_slot()
            with self._inflight:
                with self._count_lock:
                    self.requests += 1
                try:
                    r = self.client.chat.completions.create(
                        model=self.model, messages=payload, temperature=temperature,
                        max_tokens=max_tokens or self.default_max_tokens)
                    out = r.choices[0].message.content
                    if out is None:
                        # reasoning ate the whole budget: retry once with double
                        if attempt < attempts - 1 and (max_tokens or self.default_max_tokens) < 131072:
                            max_tokens = min(131072, (max_tokens or self.default_max_tokens) * 2)
                            continue
                    return out
                except Exception as e:
                    last = e
                    msg = str(e)
                    if "429" in msg or getattr(e, "status_code", None) == 429:
                        self.hit429.set()
                        time.sleep(6 * (attempt + 1))
                        continue
                    time.sleep(2)
        raise RuntimeError(f"beam request failed: {last}")

    def json(self, system, user, max_tokens=None, attempts=3):
        """Return the first JSON object/array found in the answer."""
        for _ in range(attempts):
            out = self.complete(system, user, max_tokens=max_tokens)
            if not out:
                continue
            for opener, closer in (("{", "}"), ("[", "]")):
                start = out.find(opener)
                if start < 0:
                    continue
                depth = 0
                for i in range(start, len(out)):
                    if out[i] == opener:
                        depth += 1
                    elif out[i] == closer:
                        depth -= 1
                        if depth == 0:
                            try:
                                return json.loads(out[start:i + 1])
                            except json.JSONDecodeError:
                                break
        return None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class SlotLimiter:
    """Generic 'one request every N seconds, overlapping' gate.

    Used for arXiv (3.5 s) and Crossref (0.34 s) where the wall clock is set by the
    spacing, not by the response time. Thread safe.
    """

    def __init__(self, interval):
        self.interval = float(interval)
        self._lock = threading.Lock()
        self._next = 0.0
        self.count = 0

    def wait(self):
        with self._lock:
            now = time.monotonic()
            slot = max(now, self._next)
            self._next = slot + self.interval
            self.count += 1
        delay = slot - time.monotonic()
        if delay > 0:
            time.sleep(delay)
