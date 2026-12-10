#!/usr/bin/env python3
"""beam quota stress probe (P2-8, V4). Bounded: never runs to exhaustion.

Phases:
  1. 60 requests @ concurrency 2
  2. (only if no 429) 20 requests @ concurrency 8 (orchestrator max slots)
Stops early on first 429 and records the count reached. Records latency stats.
Reads beam config from lit_triage/.env.
"""
import os, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for line in open(os.path.join(ROOT, "lit_triage", ".env")):
    line = line.strip()
    if line and "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k, v)

from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENCODE_CONSOLE_TOKEN"],
                base_url=os.environ["BEAM_BASE_URL"],
                default_headers={"x-opencode-session": os.environ.get("OPENCODE_SESSION_HEADER", "")})
MODEL = os.environ.get("BEAM_MODEL", "beam-contributor")

def one(i):
    t0 = time.time()
    try:
        r = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": f"Reply with the word OK ({i})."}],
            max_tokens=64, temperature=0)
        return ("ok", time.time() - t0, r.usage.total_tokens if r.usage else 0)
    except Exception as e:
        msg = str(e)
        code = getattr(e, "status_code", None)
        return ("429" if code == 429 or "429" in msg or "rate" in msg.lower() else "err",
                time.time() - t0, msg[:120])

def phase(name, n, workers):
    results = []
    t_start = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, i) for i in range(n)]
        for f in futs:
            results.append(f.result())
            if results[-1][0] == "429":
                # cancel remaining
                for f2 in futs:
                    f2.cancel()
                break
    ok = [r for r in results if r[0] == "ok"]
    bad = [r for r in results if r[0] != "ok"]
    lat = [r[1] for r in ok]
    print(f"{name}: {len(ok)} ok / {len(results)} sent in {time.time()-t_start:.1f}s"
          + (f" | latency min/med/p90/max = {min(lat):.2f}/{statistics.median(lat):.2f}/"
             f"{sorted(lat)[int(len(lat)*0.9)] if lat else 0:.2f}/{max(lat):.2f}s" if lat else ""))
    for r in bad[:3]:
        print(f"  non-ok: {r[0]}: {r[2]}")
    return results

if __name__ == "__main__":
    r1 = phase("phase1 (60 @ c2)", 60, 2)
    hit429 = any(r[0] == "429" for r in r1)
    r2 = []
    if not hit429:
        r2 = phase("phase2 (20 @ c8)", 20, 8)
        hit429 = any(r[0] == "429" for r in r2)
    allr = r1 + r2
    ok = sum(1 for r in allr if r[0] == "ok")
    print(f"\nVERDICT: {ok}/{len(allr)} ok; "
          + ("429 encountered — threshold recorded above" if hit429 else "no 429 within probe budget"))
    print("Conservative default until fuller test: concurrency=1, batch<=20 (orchestrator rule 4).")