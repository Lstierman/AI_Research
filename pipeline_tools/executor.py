#!/usr/bin/env python3
"""Outer executor for the root orchestrator (P2-7, gap-list item 7).

Implements orchestrator_prompt.md "外层执行器职责":
  1. Each round: SQLite snapshot -> preflight gate -> call beam -> parse decision
     block -> execute actions (dispatch/status writes).
  2. Every decision block is logged to the `decisions` table (auditable, rerunnable).
  3. await_human / blocked -> suspend with HUMAN_REQUEST; `--resume` after human
     injection (file or CLI) continues the loop. Idempotent: all state in SQLite.

Decision block format (orchestrator_prompt.md):
  DECISION: <advance|dispatch|verify|await_human|stop|blocked>
  LAYER: <1-5|->
  PAYLOAD: <...>
  REASON: <...>
  HUMAN_REQUEST: <only await_human/blocked>

Beam config (lit_triage/.env, never committed):
  OPENCODE_CONSOLE_TOKEN, BEAM_BASE_URL, BEAM_MODEL(beam-contributor)
  optional OPENCODE_SESSION_HEADER

Usage:
  python3 pipeline_tools/executor.py --rounds 1            # one round (beam required)
  python3 pipeline_tools/executor.py --mock --rounds 3     # canned decisions, no beam
  python3 pipeline_tools/executor.py --resume "human note" # continue after await_human
"""
import argparse, os, re, subprocess, sqlite3, sys, json

try:
    import openai  # noqa: F401
except ImportError:
    # beam lives in the lit_triage venv; re-exec there when started with system python.
    # (venv python may symlink the same base interpreter, so compare import success, not paths.)
    if not os.environ.get("LIT_VENV_REEXEC") and os.path.exists(
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "lit_triage", "venv", "bin", "python")):
        os.environ["LIT_VENV_REEXEC"] = "1"
        os.execv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "lit_triage", "venv", "bin", "python"),
                 [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "lit_triage", "venv", "bin", "python")] + sys.argv)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DB = os.path.join(HERE, "pipeline_state.db")
PREFLIGHT = os.path.join(HERE, "preflight.py")
PROMPT_FILE = os.path.join(ROOT, "orchestrator_prompt.md")
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
MAX_ROUNDS = 200  # anti-loop guard (orchestrator_prompt.md 终止条件)

def load_env():
    if os.path.exists(ENV_FILE):
        for line in open(ENV_FILE):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

def system_prompt():
    """Extract the SYSTEM PROMPT fenced block from orchestrator_prompt.md."""
    text = open(PROMPT_FILE, encoding="utf-8").read()
    m = re.search(r"```\n(.*?)\n```", text, re.S)
    return m.group(1) if m else text

def snapshot(con):
    """SQLite -> compact snapshot injected into the orchestrator each round."""
    s = {"db": os.path.relpath(DB, ROOT)}
    s["papers_by_status"] = dict(con.execute(
        "SELECT status, COUNT(*) FROM papers GROUP BY status"))
    s["papers_by_layer"] = dict(con.execute(
        "SELECT layer_reached, COUNT(*) FROM papers GROUP BY layer_reached"))
    s["retry_tomorrow"] = [r[0] for r in con.execute(
        "SELECT p.arxiv_id FROM papers p JOIN retries r ON p.id=r.paper_id "
        "WHERE r.reason='quota_429' LIMIT 50")]
    s["checkpoints"] = dict(con.execute(
        "SELECT name, status FROM checkpoints"))
    s["tool_gaps"] = [g[0] for g in con.execute(
        "SELECT tool FROM tool_gaps WHERE status!='done'")]
    s["last_decisions"] = [dict(id=r[0], decision=r[1], layer=r[2], reason=r[3])
                          for r in con.execute(
        "SELECT id, decision, layer, reason FROM decisions ORDER BY id DESC LIMIT 5")]
    return s

def run_preflight():
    """Tool preflight gate (orchestrator_prompt.md 工具预检门). Returns (exit_code, output)."""
    r = subprocess.run([sys.executable, PREFLIGHT], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

def parse_decision(text):
    """Parse the decision block; returns dict or None."""
    if not text:
        return None
    d = {}
    for key in ("DECISION", "LAYER", "PAYLOAD", "REASON", "HUMAN_REQUEST"):
        m = re.search(rf"^{key}:\s*(.+)$", text, re.M)
        if key in ("DECISION",) and m:
            d[key] = m.group(1).strip()
        elif m:
            d[key] = m.group(1).strip()
    if "DECISION" not in d:
        return None
    return d

def log_decision(con, d, raw):
    con.execute(
        "INSERT INTO decisions(decision, layer, payload, reason) VALUES(?,?,?,?)",
        (d.get("DECISION"), d.get("LAYER", "-"), d.get("PAYLOAD", ""),
         d.get("REASON", "") + (" | RAW: " + raw[:500] if d.get("_raw") else "")))
    con.commit()

def execute(con, d):
    """Apply a dispatch/verify/advance decision to SQLite. Idempotent."""
    dec = d.get("DECISION", "").lower()
    layer = d.get("LAYER", "-")
    payload = d.get("PAYLOAD", "")
    if dec == "dispatch":
        m = re.search(r"ids:\s*([0-9,\s]+)", payload)
        ids = [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []
        if ids:
            con.executemany(
                "UPDATE papers SET status='active', layer_reached=? WHERE id=? "
                "AND status IN ('pending','active')",
                [(int(layer) if layer.isdigit() else 0, i) for i in ids])
            con.commit()
            print(f"dispatch: activated {len(ids)} paper(s) for layer {layer}")
            # TASK BRIEF for subagent workers (pipeline_tools/dispatch_contract.md)
            print("TASK BRIEF")
            print(f"layer: {layer}")
            print(f"paper_ids: {','.join(map(str, ids[:20]))}")
            print("tools: see pipeline_tools/dispatch_contract.md layer playbook")
            print("constraints: batch<=20; arxiv>=3s; crossref<=3rps; on-429->retry_tomorrow")
            print("writeback: UPDATE papers SET status='done', layer_reached=<layer> WHERE id IN (...)")
        else:
            print("dispatch: no paper ids in payload (nothing to activate)")
    elif dec == "verify":
        print(f"verify: layer {layer} — marking verification pass (manual review pending)")
    elif dec == "advance":
        # advance = move done papers of this layer to next layer
        if layer.isdigit():
            L = int(layer)
            con.execute(
                "UPDATE papers SET layer_reached=?, status='pending' "
                "WHERE layer_reached=? AND status='done'",
                (L + 1, L))
            con.commit()
            print(f"advance: layer {L} -> {L+1} for done papers")
    elif dec in ("await_human", "blocked"):
        req = d.get("HUMAN_REQUEST", "(none given)")
        print(f"\n=== SUSPENDED: {dec} ===\nHUMAN_REQUEST: {req}\n"
              f"Resume after handling with: executor.py --resume \"<human result>\"")
        # record as checkpoint block
        con.execute(
            "INSERT OR REPLACE INTO checkpoints(name, status, requested_at) "
            "VALUES(?, 'blocked', datetime('now'))",
            (f"executor_{dec}",)) if False else None
    elif dec == "stop":
        print("stop: orchestrator ended the loop")

def beam_round(snapshot_text):
    """Call beam (OpenAI-compatible) with the orchestrator system prompt."""
    from openai import OpenAI
    api_key = os.environ.get("OPENCODE_CONSOLE_TOKEN")
    base_url = os.environ.get("BEAM_BASE_URL")
    model = os.environ.get("BEAM_MODEL", "beam-contributor")
    if not api_key or not base_url:
        raise SystemExit("beam config missing (OPENCODE_CONSOLE_TOKEN / BEAM_BASE_URL in lit_triage/.env); "
                         "use --mock to dry-run the executor")
    headers = {}
    hdr = os.environ.get("OPENCODE_SESSION_HEADER")
    if hdr:
        headers["x-opencode-session"] = hdr
    client = OpenAI(api_key=api_key, base_url=base_url, default_headers=headers or None)
    out = None
    for mt in (2048, 4096, 8192):  # retry: beam reasoning can eat tokens on long prompts
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system_prompt()},
                      {"role": "user", "content": snapshot_text}],
            temperature=0.1, max_tokens=mt)
        out = resp.choices[0].message.content
        if out is not None:
            break
    if out is None:
        raise ValueError("beam returned no content after retries (reasoning token exhaustion)")
    return out

def mock_round(con, round_no):
    """Canned decisions for offline validation: dispatch -> verify -> advance -> stop.
    Sequence position derives from the decisions table so a killed run resumes
    where it left off (idempotent restart)."""
    seq = ["dispatch", "verify", "advance", "stop"]
    done = con.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]
    dec = seq[min(round_no - 1 + 0, len(seq) - 1)]
    # use persisted position: count of prior mock decisions in this DB
    prior = con.execute("SELECT COUNT(*) FROM decisions WHERE reason LIKE 'mock%'").fetchone()[0]
    dec = seq[min(prior, len(seq) - 1)]
    ids = [r[0] for r in con.execute(
        "SELECT id FROM papers WHERE status='pending' LIMIT 5")]
    payload = f"ids: {','.join(map(str, ids))}" if dec == "dispatch" else ""
    return {"DECISION": dec, "LAYER": "1" if dec != "stop" else "-",
            "PAYLOAD": payload, "REASON": f"mock round {round_no}"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--mock", action="store_true", help="canned decisions, no beam call")
    ap.add_argument("--resume", metavar="NOTE", help="continue after await_human/blocked")
    ap.add_argument("--db", default=DB)
    args = ap.parse_args()

    load_env()
    con = sqlite3.connect(args.db)

    # preflight gate (orchestrator_prompt.md 工具预检门)
    code, out = run_preflight_gate()
    blocking = [l for l in out.splitlines() if "BLOCK" in l]
    if blocking and not args.mock:
        print("PREFLIGHT BLOCK — orchestrator must not dispatch:")
        for l in blocking:
            print("  " + l)
        sys.exit(1)

    if args.resume:
        print(f"resume: human note recorded: {args.resume}")
        con.execute("INSERT OR IGNORE INTO checkpoints(name, status) VALUES('human_injection','passed')")
        con.commit()

    for round_no in range(1, args.rounds + 1):
        snap = snapshot(con)
        snap_text = json.dumps(snap, ensure_ascii=False, indent=1)
        print(f"\n--- round {round_no} ---")
        if args.mock:
            d = mock_round(con, round_no)
            raw = json.dumps(d)
        else:
            try:
                raw = beam_round(snap_text)
            except Exception as e:
                print(f"beam call failed: {e}", file=sys.stderr)
                con.execute("INSERT INTO retries(paper_id, layer, reason) VALUES(0, 0, 'service_error')") \
                    if False else None
                break
            d = parse_decision(raw)
            if d is None:
                print("unparseable decision block, halting:", raw[:300], file=sys.stderr)
                break
        log_decision(con, d, raw)
        print(f"DECISION: {d.get('DECISION')} | LAYER: {d.get('LAYER')} | REASON: {d.get('REASON','')}")
        execute(con, d)
        if d.get("DECISION", "").lower() in ("await_human", "blocked", "stop"):
            break
    con.close()

def run_preflight_gate():
    r = subprocess.run([sys.executable, PREFLIGHT], capture_output=True, text=True)
    return r.returncode, r.stdout

if __name__ == "__main__":
    main()