#!/usr/bin/env python3
"""Round snapshot aggregator for the beam orchestrator session.

Aggregates SQLite state + V-gate registry + preflight into ONE compact JSON —
the per-round input the orchestrator model needs (orchestrator_prompt.md
§每轮输入). Stdlib only; runs with system python3.

Usage:
  python3 pipeline_tools/snapshot.py             # compact JSON to stdout
  python3 pipeline_tools/snapshot.py --pretty    # indented
  python3 pipeline_tools/snapshot.py --out s.json
"""
import argparse, datetime, json, os, sqlite3, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB = os.path.join(HERE, "pipeline_state.db")
VGATES = os.path.join(HERE, "vgate_status.json")
PREFLIGHT = os.path.join(HERE, "preflight.py")

PENDING_CAP = 30   # keep snapshot compact
RETRY_CAP = 50

def build(db):
    con = sqlite3.connect(db)
    papers_total = con.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    by_status = dict(con.execute("SELECT status, COUNT(*) FROM papers GROUP BY status"))
    by_layer = {str(k): v for k, v in con.execute(
        "SELECT layer_reached, COUNT(*) FROM papers GROUP BY layer_reached")}
    pending_ids = [r[0] for r in con.execute(
        "SELECT id FROM papers WHERE status='pending' ORDER BY id LIMIT ?", (PENDING_CAP,))]
    retry = [r[0] for r in con.execute(
        "SELECT p.arxiv_id FROM papers p JOIN retries r ON p.id=r.paper_id "
        "WHERE r.reason='quota_429' LIMIT ?", (RETRY_CAP,))]
    checkpoints = dict(con.execute("SELECT name, status FROM checkpoints"))
    decisions = [dict(id=r[0], decision=r[1], layer=r[2], reason=(r[3] or "")[:120],
                      at=r[4]) for r in con.execute(
        "SELECT id, decision, layer, reason, created_at FROM decisions ORDER BY id DESC LIMIT 5")]
    has_coci = con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='coci_citations'"
    ).fetchone()
    coci_edges = con.execute("SELECT COUNT(*) FROM coci_citations").fetchone()[0] if has_coci else 0
    con.close()

    pf_exit, pf_block, pf_warn = None, [], []
    try:
        r = subprocess.run([sys.executable, PREFLIGHT], capture_output=True, text=True, timeout=30)
        pf_exit = r.returncode
        for line in r.stdout.splitlines():
            if "BLOCK" in line:
                pf_block.append(line.strip())
            elif "MISSING" in line:
                pf_warn.append(line.strip())
    except Exception as e:
        pf_exit = -1
        pf_warn.append(f"preflight error: {e}")

    v_gates = {}
    if os.path.exists(VGATES):
        v_gates = {k: v.get("status") for k, v in json.load(open(VGATES)).items()
                   if not k.startswith("_")}

    return {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "db": os.path.relpath(db, ROOT),
        "papers": {"total": papers_total, "by_status": by_status, "by_layer": by_layer,
                   "pending_ids": pending_ids, "retry_tomorrow": retry},
        "checkpoints": checkpoints,
        "v_gates": v_gates,
        "coci_edges": coci_edges,
        "preflight": {"exit": pf_exit, "blocking": pf_block, "warn_count": len(pf_warn)},
        "recent_decisions": decisions,
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DB)
    ap.add_argument("--pretty", action="store_true")
    ap.add_argument("--out", help="write JSON to file instead of stdout")
    args = ap.parse_args()
    data = build(args.db)
    text = json.dumps(data, ensure_ascii=False, indent=2 if args.pretty else None)
    if args.out:
        open(args.out, "w").write(text)
        print(f"wrote {args.out}")
    else:
        print(text)

if __name__ == "__main__":
    main()
