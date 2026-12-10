#!/usr/bin/env python3
"""Per-layer tool preflight. Run BEFORE the orchestrator dispatches a layer.
Exit 0 = all ready; exit 1 = blocking gaps (orchestrator must set blocked_tools)."""
import os, sqlite3, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LIT = os.path.join(ROOT, "lit_triage")  # main-env relative path (P0-2 fix, 2026-12-10)
VENV_PY = os.path.join(LIT, "venv", "bin", "python")
rows = []  # (tool, layer, status, blocking, fix)

def add(tool, layer, ok, blocking, fix=""):
    rows.append((tool, layer, "OK" if ok else "MISSING", "BLOCK" if (blocking and not ok) else "warn", fix if not ok else ""))

def venv_has(pkg):
    """Check package in the lit_triage venv (not the system python)."""
    if not os.path.exists(VENV_PY):
        return False
    r = subprocess.run([VENV_PY, "-c", f"import {pkg}"], capture_output=True)
    return r.returncode == 0

# L0 state
db = os.path.join(HERE, "pipeline_state.db")
add("sqlite_state_db", 0, os.path.exists(db), True, f"python {HERE}/init_db.py")
if os.path.exists(db):
    con = sqlite3.connect(db)
    have = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    need = {"papers","h_verdicts","retries","checkpoints","tool_gaps","decisions"}
    add("sqlite_schema_complete", 0, need <= have, True, "re-run init_db.py")
# L1 discovery
add("beam_env", 1, os.path.exists(os.path.join(LIT, ".env")), True, "create lit_triage/.env with OPENCODE_CONSOLE_TOKEN (UI-only, never commit)")
def coci_ok():
    """P1-3 fix: API snowball stored in coci_citations (full dump 83-160GB infeasible)."""
    if not os.path.exists(db):
        return False
    con = sqlite3.connect(db)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "coci_citations" not in tables:
        return False
    return con.execute("SELECT COUNT(*) FROM coci_citations").fetchone()[0] > 0
add("coci_snowball", 1, coci_ok(), False, "V1: run lit_triage/tools/coci_client.py --depth 1 (API snowball; full dump 83-160GB infeasible)")
def arxiv_ok():
    import urllib.request
    try:
        req = urllib.request.Request("https://export.arxiv.org/api/query?search_query=all:test&max_results=1",
                                     headers={"User-Agent": "lit-triage-preflight/0.1"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.status == 200
    except Exception:
        return False
add("arxiv_reachable", 1, arxiv_ok(), False, "network check failed; retry later (non-blocking, spacing >=3s at runtime)")
# L2 screening
add("asreview_installed", 2, venv_has("asreview"), True, "pip install asreview==3.1 in lit_triage venv")
add("validator_templates", 2, all(os.path.exists(os.path.join(ROOT, f)) for f in ["validator_H1.md","validator_H2.md","validator_H3.md"]), True, "restore validator_H*.md")
# L3 fulltext
add("requests_available", 3, venv_has("requests"), True, "pip install requests in lit_triage venv")
# L4 extraction
ra = os.path.join(LIT, "tools", "ReviewAid")
add("reviewaid_files", 4, os.path.isdir(ra) and os.path.exists(os.path.join(ra, "extractor.py")), True, "restore lit_triage/tools/ReviewAid")
add("headless_runner", 4, os.path.exists(os.path.join(LIT, "tools", "runner.py")), False, "V7: write ~1h headless runner (non-blocking for manual UI mode)")
add("ollama", 4, venv_has("ollama"), False, "V8: optional fallback, install if memory allows (~1.7G)")
# L5 aggregation
add("output_dir", 5, os.path.isdir(os.path.join(LIT, "output")), True, "mkdir lit_triage/output")

blocking = [r for r in rows if r[3] == "BLOCK"]
print(f"{'TOOL':24} {'LAYER':6} {'STATUS':8} {'SEVERITY':7} FIX")
for t, l, s, sev, fix in rows:
    print(f"{t:24} L{l:<5} {s:8} {sev:7} {fix}")
print(f"\n{len(blocking)} blocking gap(s).")
sys.exit(1 if blocking else 0)
