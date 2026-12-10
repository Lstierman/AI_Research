#!/usr/bin/env python3
"""Layer-2/4 bridge: beam deep screening of layer-1 survivors.

Layer 1 gave every candidate a coarse `direction`; this pass re-reads the ones
that were not `auxiliary` with the field template (validator style) and produces
an inclusion score plus the extraction skeleton used later by layer 4.

Free beam endpoint from lit_triage/.env (cost=0). One paper per request,
default concurrency 16 (measured clean up to c32 on 2026-12-10).

Usage:
  lit_triage/venv/bin/python lit_triage/tools/deep_screen.py --top 131 --concurrency 16
  lit_triage/venv/bin/python lit_triage/tools/deep_screen.py --ids 1,8,15 --concurrency 8

Output:
  lit_triage/output/layer2/deep_screen.jsonl
  lit_triage/output/layer2/top_review.md   (human top-N review table, N=--review-n)
"""
import argparse, json, os, re, sqlite3, sys, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ENV_FILE = os.path.join(ROOT, "lit_triage", ".env")
OUT_DIR = os.path.join(ROOT, "lit_triage", "output", "layer2")
DB = os.path.join(ROOT, "pipeline_tools", "pipeline_state.db")

SYSTEM = """You are a systematic-review screener and coder for a human-factors study on AI delivery modality.

Study hypotheses:
H1 (correct content): with correct AI content, do text / voice / face deliveries change decisions, accuracy or trust?
H2 (wrong content, primary): with wrong AI content, does a more human-like delivery (voice, face/avatar) increase adoption of the planted error?
H3 (detection): after the task, do voice/face participants detect or report the AI error LESS often than text readers?

Relevant = the paper has human participants interacting with an AI system where delivery modality, anthropomorphism, trust, reliance/overreliance, automation bias, faulty AI content, or error detection is a substantive measured variable.
Excluded = purely technical model papers, benchmarks, robotics hardware papers with no human factors, unrelated domains.

Return ONLY one JSON object, no prose, no code fences:
{"inclusion": <int 0-100, probability the paper belongs in this review>,
 "study_type": "experiment"|"survey"|"field study"|"interview"|"review/meta-analysis"|"theory/position"|"technical"|"other",
 "delivery_iv": "yes"|"no"|"unclear",
 "planted_error": "yes"|"no"|"unclear",
 "n_participants": "<number or NA>",
 "outcomes": "<=12 words, main measured variables",
 "hypotheses": ["H1","H2","H3"] (subset, [] if none supported/tested),
 "direction": "for"|"against"|"no-direction"|"auxiliary",
 "key_claim": "<=20 words, the paper's central empirical claim",
 "reason": "<=20 words, why it should or should not be screened in"}
"""


def load_env():
    for line in open(ENV_FILE):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def parse_obj(text):
    if not text:
        return None
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M)
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=131, help="screen the N highest-ranked survivors")
    ap.add_argument("--ids", help="explicit comma separated paper ids")
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--review-n", type=int, default=30)
    ap.add_argument("--model", default=None)
    ap.add_argument("--force", action="store_true", help="re-screen ids already in the jsonl")
    args = ap.parse_args()

    load_env()
    from openai import OpenAI
    headers = {}
    if os.environ.get("OPENCODE_SESSION_HEADER"):
        headers["x-opencode-session"] = os.environ["OPENCODE_SESSION_HEADER"]
    client = OpenAI(api_key=os.environ["OPENCODE_CONSOLE_TOKEN"], base_url=os.environ["BEAM_BASE_URL"],
                    default_headers=headers or None, timeout=180)
    model = args.model or os.environ.get("BEAM_MODEL", "beam-contributor")

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, "deep_screen.jsonl")
    done = {}
    if os.path.exists(out_path) and not args.force:
        for line in open(out_path):
            try:
                rec = json.loads(line)
                done[rec["id"]] = rec
            except Exception:
                continue

    con = sqlite3.connect(DB)
    abstracts = {}
    ab_path = os.path.join(ROOT, "lit_triage", "output", "abstracts.json")
    if os.path.exists(ab_path):
        abstracts = json.load(open(ab_path))
    rows = list(con.execute(
        "SELECT id, arxiv_id, title, direction FROM papers WHERE direction!='auxiliary' "
        "ORDER BY CASE direction WHEN 'for' THEN 0 WHEN 'against' THEN 1 ELSE 2 END, id"))
    if args.ids:
        want = {int(x) for x in args.ids.split(",") if x.strip()}
        rows = [r for r in rows if r[0] in want] or list(con.execute(
            "SELECT id, arxiv_id, title, direction FROM papers WHERE id IN (%s)" %
            ",".join("?" * len(want)), sorted(want)))
    rows = [r for r in rows if args.force or r[0] not in done][:args.top]
    print(f"deep screen: {len(rows)} papers, model={model}, concurrency={args.concurrency}")

    lock = threading.Lock()
    stats = {"ok": 0, "fail": 0, "429": 0}
    hit429 = threading.Event()

    def one(row):
        pid, aid, title, direction = row
        if hit429.is_set():
            return None
        abstract = (abstracts.get(aid) or "").strip().replace("\n", " ")[:2500]
        user = f"id: {pid}\narxiv: {aid}\ntitle: {title}\nabstract: {abstract}"
        for attempt in range(2):
            try:
                r = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": user}],
                    temperature=0, max_tokens=8192)
                obj = parse_obj(r.choices[0].message.content)
                if obj is None:
                    continue
                obj["id"] = pid
                obj["arxiv_id"] = aid
                obj["title"] = title
                obj["layer1_direction"] = direction
                with lock:
                    stats["ok"] += 1
                return obj
            except Exception as e:
                code = getattr(e, "status_code", None)
                if code == 429 or "429" in str(e):
                    hit429.set()
                    with lock:
                        stats["429"] += 1
                    return None
                if attempt == 1:
                    with lock:
                        stats["fail"] += 1
                    print(f"  id {pid} failed: {str(e)[:120]}", file=sys.stderr)
        return None

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futs = [ex.submit(one, r) for r in rows]
        with open(out_path, "a") as fh:
            for fut in as_completed(futs):
                rec = fut.result()
                if rec:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    fh.flush()
    print(f"done in {time.time()-t0:.1f}s: ok={stats['ok']} fail={stats['fail']} 429={stats['429']}")
    if hit429.is_set():
        print("429 encountered — stopping; rerun later", file=sys.stderr)
        sys.exit(2)

    # merge and build the human review table
    recs = {}
    for line in open(out_path):
        try:
            r = json.loads(line)
            recs[r["id"]] = r
        except Exception:
            continue
    ordered = sorted(recs.values(), key=lambda r: (-int(r.get("inclusion") or 0), r["id"]))
    md = [f"# Layer-2 beam pre-screening — top {args.review_n} of {len(ordered)} survivors",
          "",
          "Generated by `lit_triage/tools/deep_screen.py` (beam-contributor, free endpoint).",
          "Scores are a screening aid; the inclusion decision is gate 2 and belongs to the human.",
          "",
          "| # | id | title | incl | type | deliv IV | planted err | N | hypotheses | direction |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(ordered[:args.review_n], 1):
        md.append("| {i} | {id} | {t} | {s} | {st} | {d} | {p} | {n} | {h} | {dir} |".format(
            i=i, id=r["id"], t=(r["title"] or "")[:90].replace("|", "/"), s=r.get("inclusion"),
            st=r.get("study_type", "?"), d=r.get("delivery_iv", "?"), p=r.get("planted_error", "?"),
            n=r.get("n_participants", "?"), h=",".join(r.get("hypotheses") or []) or "-",
            dir=r.get("direction", "?")))
    md += ["", "## Key claims", ""]
    for i, r in enumerate(ordered[:args.review_n], 1):
        md.append(f"{i}. **{r['id']}** {r['title'][:100]} — {r.get('key_claim','')} _({r.get('reason','')})_")
    review_path = os.path.join(OUT_DIR, f"top_review_{args.review_n}.md")
    open(review_path, "w").write("\n".join(md) + "\n")
    print(f"review table -> {review_path} ({len(ordered)} scored)")
    con.close()


if __name__ == "__main__":
    main()
