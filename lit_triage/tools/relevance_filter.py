#!/usr/bin/env python3
"""Layer-1 beam relevance filter (P2-10).

Labels arXiv discovery candidates for pipeline relevance and pitch3 direction.

  relevant  : yes | no | unknown
  direction : for | against | no-direction | auxiliary     (pitch3 convention)
              "no" always maps to auxiliary.

Free beam endpoint (OpenCode Go, cost=0, beam-contributor) is driven from
lit_triage/.env. Measured 2026-12-10: concurrency 32, 200 requests, zero 429
(tmp/beam_concurrency_probe.py), so the default concurrency here is 16 with
batches of 10 papers.

Usage (repo root, venv python has `openai`):
  lit_triage/venv/bin/python lit_triage/tools/relevance_filter.py --all --concurrency 16 --batch 10
  lit_triage/venv/bin/python lit_triage/tools/relevance_filter.py --all --write-db
  lit_triage/venv/bin/python lit_triage/tools/relevance_filter.py --limit 10 --batch 10 --verbose

Output: lit_triage/output/filter/part_<shard>.jsonl  (one line per paper)
Writeback (--write-db): UPDATE papers SET direction=?, layer_reached=1, updated_at=now
429: stop submitting, record retries(reason='quota_429'), exit 2, no writeback.
"""
import argparse, json, os, re, sqlite3, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
FILTER_DIR = os.path.join(ROOT, "lit_triage", "output", "filter")
DEFAULT_DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")
DIRECTIONS = ("for", "against", "no-direction", "auxiliary")
ABSTRACT_CHARS = 700
VALIDATOR_CHARS = 1100

HYP = {
    "H1": "H1 (correct content): with CORRECT AI content, do text / voice / face deliveries lead to different decisions, accuracy or trust?",
    "H2": "H2 (wrong content, primary outcome): with WRONG / faulty AI content, does a more human-like delivery (voice, face/avatar) make people adopt the planted error more?",
    "H3": "H3 (detection): after the interaction, do people in voice/face conditions notice, report or override the AI's error LESS often than text readers?",
}


def load_env():
    if os.path.exists(ENV_FILE):
        for line in open(ENV_FILE):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def validator_excerpts():
    parts = []
    for name in ("H1", "H2", "H3"):
        path = os.path.join(ROOT, f"validator_{name}.md")
        if not os.path.exists(path):
            continue
        text = open(path, encoding="utf-8").read()
        # keep the entry headers, they carry design/N/direction structure
        body = re.sub(r"\n{3,}", "\n\n", text)[:VALIDATOR_CHARS]
        parts.append(f"--- validator {name} (few-shot style reference) ---\n{body}")
    return "\n\n".join(parts)


def system_prompt(model_note=True):
    return f"""You are a screening assistant for a human-factors literature review on AI delivery modality.
The review's three hypotheses:
- {HYP['H1']}
- {HYP['H2']}
- {HYP['H3']}

For every paper you receive (id | arxiv_id | title | abstract), decide:
1. relevant: "yes" if the paper studies human interaction with AI / agents where delivery modality, anthropomorphism, trust, reliance/overreliance, automation bias, faulty AI content, or error detection is a substantive variable; otherwise "no".
2. direction (pitch3 convention): "for" = supports one of H1-H3; "against" = reports evidence opposing it; "no-direction" = relevant but no directional evidence; "auxiliary" = background/related work only, or relevant = "no".

Return ONLY a JSON array, no prose and no code fences, one object per input id:
[{{"id": <int>, "relevant": "yes"|"no", "direction": "for"|"against"|"no-direction"|"auxiliary", "reason": "<=15 English words"}}]
Every input id must appear exactly once.

{validator_excerpts()}"""


def build_batch_messages(batch):
    lines = []
    for p in batch:
        abstract = (p.get("abstract") or "").strip().replace("\n", " ")[:ABSTRACT_CHARS]
        title = (p.get("title") or "").strip().replace("\n", " ")
        lines.append(f"{p['id']} | {p.get('arxiv_id') or '-'} | {title} | {abstract}")
    return "Label these papers:\n\n" + "\n".join(lines)


def parse_array(text):
    if not text:
        return None
    text = text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    start = text.find("[")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "[":
            depth += 1
        elif text[i] == "]":
            depth -= 1
            if depth == 0:
                try:
                    data = json.loads(text[start:i + 1])
                    return data if isinstance(data, list) else None
                except json.JSONDecodeError:
                    return None
    return None


class Beam:
    def __init__(self, model=None):
        from openai import OpenAI
        if not os.environ.get("OPENCODE_CONSOLE_TOKEN") or not os.environ.get("BEAM_BASE_URL"):
            raise SystemExit("beam config missing in lit_triage/.env")
        headers = {}
        if os.environ.get("OPENCODE_SESSION_HEADER"):
            headers["x-opencode-session"] = os.environ["OPENCODE_SESSION_HEADER"]
        self.model = model or os.environ.get("BEAM_MODEL", "beam-contributor")
        self.client = OpenAI(api_key=os.environ["OPENCODE_CONSOLE_TOKEN"],
                             base_url=os.environ["BEAM_BASE_URL"],
                             default_headers=headers or None, timeout=180)
        self.system = system_prompt()
        self.requests = 0
        self.lock = threading.Lock()
        self.hit429 = threading.Event()
        self.max_tokens = 4096

    def call(self, batch):
        user = build_batch_messages(batch)
        with self.lock:
            self.requests += 1
        r = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": self.system},
                      {"role": "user", "content": user}],
            temperature=0, max_tokens=self.max_tokens)
        return r.choices[0].message.content


def normalize(obj, paper):
    if not isinstance(obj, dict):
        return None
    try:
        pid = int(obj.get("id"))
    except (TypeError, ValueError):
        return None
    if pid != paper["id"]:
        return None
    relevant = str(obj.get("relevant", "")).strip().lower()
    direction = str(obj.get("direction", "")).strip().lower()
    if relevant not in ("yes", "no", "unknown"):
        relevant = "unknown"
    if direction not in DIRECTIONS:
        direction = "auxiliary" if relevant == "no" else None
    if relevant == "no":
        direction = "auxiliary"
    reason = " ".join(str(obj.get("reason", "")).split())[:160]
    return {"id": pid, "arxiv_id": paper.get("arxiv_id"), "relevant": relevant,
            "direction": direction, "reason": reason}


def label_batch(beam, batch, max_retry=2):
    """Return (results_by_id, quota_hit)."""
    results, pending = {}, [p for p in batch]
    attempts = 0
    while pending and attempts <= max_retry:
        attempts += 1
        try:
            raw = beam.call(pending)
        except Exception as e:
            code = getattr(e, "status_code", None)
            msg = str(e)
            if code == 429 or "429" in msg or "rate limit" in msg.lower():
                beam.hit429.set()
                return results, True
            print(f"  batch error ({attempts}): {msg[:120]}", file=sys.stderr)
            continue
        arr = parse_array(raw)
        if arr is None:
            print(f"  unparsable batch ({attempts}), {len(pending)} ids pending", file=sys.stderr)
            continue
        by_id = {p["id"]: p for p in pending}
        for obj in arr:
            pid = None
            try:
                pid = int(obj.get("id"))
            except Exception:
                pass
            if pid in by_id and pid not in results:
                rec = normalize(obj, by_id[pid])
                if rec:
                    results[pid] = rec
        pending = [p for p in pending if p["id"] not in results]
    for p in pending:
        results[p["id"]] = {"id": p["id"], "arxiv_id": p.get("arxiv_id"),
                            "relevant": "unknown", "direction": None,
                            "reason": "unparsed after retries"}
    return results, False


def run_shard(beam, shard, papers, args, con, quota_hit):
    batches = [papers[i:i + args.batch] for i in range(0, len(papers), args.batch)]
    results = {}
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = {}
        for b in batches:
            if beam.hit429.is_set():
                break
            futs[ex.submit(label_batch, beam, b)] = b
        for fut in as_completed(futs):
            batch = futs[fut]
            try:
                recs, hit = fut.result()
            except Exception as e:
                print(f"  worker exception: {e}", file=sys.stderr)
                recs, hit = {}, False
            results.update(recs)
            if hit:
                quota_hit.append(shard)
                # mark the affected ids for tomorrow
                missing = [p["id"] for p in batch if p["id"] not in recs]
                for pid in missing:
                    con.execute("INSERT OR REPLACE INTO retries(paper_id, layer, reason) "
                                "VALUES(?, 1, 'quota_429')", (pid,))
                con.commit()
                print(f"  429 hit in shard {shard}: {len(missing)} ids -> retry_tomorrow", file=sys.stderr)
                for f2 in futs:
                    f2.cancel()
                break
    elapsed = time.time() - t0
    out_path = os.path.join(FILTER_DIR, f"part_{shard}.jsonl")
    ordered = [results[p["id"]] for p in papers if p["id"] in results]
    with open(out_path, "w") as fh:
        for rec in ordered:
            rec["batch"] = args.batch
            rec["model"] = beam.model
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    rel = sum(1 for r in ordered if r["relevant"] == "yes")
    unk = sum(1 for r in ordered if r["relevant"] == "unknown")
    print(f"shard {shard}: papers={len(ordered)} relevant_yes={rel} "
          f"relevant_no={len(ordered)-rel-unk} unknown={unk} elapsed={elapsed:.1f}s -> {out_path}")
    return ordered


def histogram(records):
    h = {}
    for r in records:
        key = r["direction"] if r["direction"] else "NULL"
        h[key] = h.get(key, 0) + 1
    return h


def retry_unknown(beam, args, con):
    """Re-label records whose previous attempt ended as relevant='unknown'.

    Uses smaller batches and a larger token budget; rewrites the part files in place.
    """
    manifest = json.load(open(os.path.join(FILTER_DIR, "manifest.json")))
    total_fixed = 0
    beam.max_tokens = 8192
    for s in manifest["shards"]:
        shard = int(re.search(r"(\d+)", s["file"]).group(1))
        part = os.path.join(FILTER_DIR, f"part_{shard}.jsonl")
        if not os.path.exists(part):
            continue
        records = [json.loads(l) for l in open(part) if l.strip()]
        unknown_ids = {r["id"] for r in records if r["relevant"] == "unknown"}
        if not unknown_ids:
            continue
        papers = {p["id"]: p for p in
                  json.load(open(os.path.join(FILTER_DIR, s["file"])))["papers"]}
        todo = [papers[i] for i in sorted(unknown_ids) if i in papers]
        print(f"shard {shard}: retrying {len(todo)} unknown ids")
        fixed = {}
        for i in range(0, len(todo), 5):
            chunk = todo[i:i + 5]
            recs, hit = label_batch(beam, chunk, max_retry=3)
            if hit:
                print("429 during retry — stopping, no writeback", file=sys.stderr)
                return total_fixed, True
            fixed.update(recs)
        by_id = {r["id"]: r for r in records}
        for pid, rec in fixed.items():
            if rec["relevant"] != "unknown":
                rec["batch"] = 5
                rec["model"] = beam.model
                by_id[pid] = rec
                total_fixed += 1
        with open(part, "w") as fh:
            for r in records:
                fh.write(json.dumps(by_id[r["id"]], ensure_ascii=False) + "\n")
        still = sum(1 for r in by_id.values() if r["relevant"] == "unknown")
        print(f"shard {shard}: fixed={len(fixed)} still_unknown={still}")
    return total_fixed, False


def write_db(con, files, verbose=True):
    total = 0
    for path in files:
        rows = [json.loads(l) for l in open(path) if l.strip()]
        ids_in_db = {r[0] for r in con.execute(
            "SELECT id FROM papers WHERE id IN (%s)" % ",".join("?" * len(rows)),
            [r["id"] for r in rows])}
        bad = [r["id"] for r in rows if r["id"] not in ids_in_db]
        if bad:
            print(f"REFUSE writeback {path}: unknown ids {bad[:5]}", file=sys.stderr)
            continue
        con.execute("PRAGMA busy_timeout=30000")
        con.executemany(
            "UPDATE papers SET direction=?, layer_reached=?, updated_at=datetime('now') WHERE id=?",
            [(r["direction"], 1 if r["direction"] else 0, r["id"]) for r in rows])
        con.commit()
        total += len(rows)
        if verbose:
            print(f"writeback {os.path.basename(path)}: {len(rows)} rows")
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", type=int, help="run one shard (1..3)")
    ap.add_argument("--all", action="store_true", help="run every shard in the manifest")
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--batch", type=int, default=10)
    ap.add_argument("--limit", type=int, help="only first N papers (smoke test)")
    ap.add_argument("--retry-unknown", action="store_true",
                    help="re-label records left as relevant='unknown' in existing part files")
    ap.add_argument("--write-db", action="store_true")
    ap.add_argument("--model", help="beam model override")
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    load_env()
    if args.retry_unknown:
        con = sqlite3.connect(args.db)
        beam = Beam(args.model)
        fixed, hit = retry_unknown(beam, args, con)
        print(f"retry_unknown fixed={fixed} requests={beam.requests}")
        if hit:
            con.close()
            sys.exit(2)
        if args.write_db:
            files = sorted(os.path.join(FILTER_DIR, f) for f in os.listdir(FILTER_DIR)
                           if f.startswith("part_") and f.endswith(".jsonl"))
            print(f"writeback total={write_db(con, files)} rows")
        con.close()
        return

    manifest = json.load(open(os.path.join(FILTER_DIR, "manifest.json")))
    shards = [s for s in manifest["shards"]
              if args.all or args.shard is None or int(re.search(r"(\d+)", s["file"]).group(1)) == args.shard]
    if args.shard is None and not args.all:
        ap.error("pass --shard N or --all")

    con = sqlite3.connect(args.db)
    beam = Beam(args.model)
    quota_hit, all_recs, files = [], [], []
    for s in shards:
        shard = int(re.search(r"(\d+)", s["file"]).group(1))
        papers = json.load(open(os.path.join(FILTER_DIR, s["file"])))["papers"]
        if args.limit:
            papers = papers[:args.limit]
        recs = run_shard(beam, shard, papers, args, con, quota_hit)
        all_recs += recs
        files.append(os.path.join(FILTER_DIR, f"part_{shard}.jsonl"))
        if quota_hit:
            break

    print(f"\nrequests={beam.requests} papers={len(all_recs)} "
          f"relevant_yes={sum(1 for r in all_recs if r['relevant']=='yes')} "
          f"histogram={histogram(all_recs)}")
    if quota_hit:
        print(f"QUOTA 429 — no writeback. run with --write-db tomorrow.", file=sys.stderr)
        con.close()
        sys.exit(2)
    if args.write_db:
        n = write_db(con, files)
        print(f"writeback total={n} rows")
    con.close()


if __name__ == "__main__":
    main()
