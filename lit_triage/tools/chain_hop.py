#!/usr/bin/env python3
"""Chain reaction hop runner with PIPELINED download -> analysis.

Why: the first version downloaded every PDF, then analysed them in a second sweep.
Each paper therefore waited for the whole download phase, and the beam sat idle while
the network worked (measured hop 1: 30 downloads = 102 s of pure waiting before the
first analysis started).

This runner streams instead:

    downloader pool (arxiv 3.5 s slots / oa 1 s slots)
        -> queue.Queue(maxsize=64)
            -> analyser pool (beam 0.3 s slots, 16 in flight)
                -> JSONL written as each paper finishes

A paper starts its beam call the moment its PDF lands, so wall time approaches
max(download_time, analysis_time) instead of their sum.

Also records per-hop metrics into SQLite table `hop_metrics` and prints them.

Usage:
  lit_triage/venv/bin/python lit_triage/tools/chain_hop.py --hop 1 --use-oa --triage-top 60
  lit_triage/venv/bin/python lit_triage/tools/chain_hop.py --hop 2 --from-seeds
"""
import argparse, glob, json, os, queue, re, sqlite3, statistics, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

from beam_client import Beam, SlotLimiter          # noqa: E402
from chain_analyze import (SYSTEM, download, download_url, pdf_text, parse_json,  # noqa: E402
                           quote_support, norm_text, score_paper, PDFDIR)
from chain_refs import DB, OUT                       # noqa: E402

METRICS_SCHEMA = """
CREATE TABLE IF NOT EXISTS hop_metrics (
    hop INTEGER PRIMARY KEY,
    started_at TEXT,
    wall_seconds REAL,
    n_refs INTEGER,
    n_candidates INTEGER,
    n_triage_kept INTEGER,
    n_downloaded INTEGER,
    n_analyzed INTEGER,
    n_with_quote INTEGER,
    n_seeds INTEGER,
    n_seeds_verified INTEGER,
    n_design_match INTEGER,
    median_score REAL,
    note TEXT
);
"""


def safe_name(key):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", key)[:80]


def load_targets(args, data):
    targets = {}
    for r in data["references"]:
        aid = r.get("arxiv_id")
        oa = r.get("oa_url") if (args.use_oa and r.get("oa_is_pdf")) else None
        if not aid and not oa:
            continue
        key = aid or ("doi:" + (r.get("doi") or r["title"])[:60])
        t = targets.setdefault(key, {"key": key, "arxiv_id": aid, "oa_url": oa,
                                     "title": r.get("crossref_title") or r.get("oa_title") or r["title"],
                                     "year": r.get("year"), "seeds": list(r["seeds"])})
        for s in r["seeds"]:
            if s not in t["seeds"]:
                t["seeds"].append(s)
    return list(targets.values())


def triage_titles(beam, targets, keep):
    def one(chunk):
        lines = "\n".join(f"[{i}] {t['title'][:180]} ({t.get('year') or 'n.d.'})"
                          for i, t in enumerate(chunk))
        out = beam.json(
            "You screen candidate papers for a review on AI delivery modality (text vs voice vs face), "
            "human trust, over-reliance on AI and error detection. Score each numbered title 0-100 for "
            'relevance to that topic. Return ONLY a JSON array of {"i": int, "score": int}.',
            lines, max_tokens=16384) or []
        return {int(x["i"]): int(x["score"]) for x in out
                if isinstance(x, dict) and str(x.get("i", "")).isdigit()}
    chunks = [targets[i:i + 25] for i in range(0, len(targets), 25)]
    with ThreadPoolExecutor(max_workers=8) as ex:
        for chunk, scored in zip(chunks, ex.map(one, chunks)):
            for i, t in enumerate(chunk):
                t["triage"] = scored.get(i, 0)
    targets.sort(key=lambda t: -t.get("triage", 0))
    return targets[:keep]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hop", type=int, default=1)
    ap.add_argument("--use-oa", action="store_true")
    ap.add_argument("--triage-top", type=int, default=0)
    ap.add_argument("--max-targets", type=int, default=80)
    ap.add_argument("--download-workers", type=int, default=8)
    ap.add_argument("--analysis-workers", type=int, default=16)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--limit", type=int, default=0, help="smoke test: only N targets")
    args = ap.parse_args()

    t0 = time.time()
    path = os.path.join(OUT, f"hop{args.hop}_refs.json")
    data = json.load(open(path))
    beam = Beam(max_tokens=32768, min_interval=0.3, max_inflight=args.analysis_workers)

    targets = load_targets(args, data)
    print(f"hop {args.hop}: {data['n_refs']} refs -> {len(targets)} candidates "
          f"({sum(1 for t in targets if t['arxiv_id'])} arXiv, "
          f"{sum(1 for t in targets if not t['arxiv_id'])} OA)")
    if args.triage_top and len(targets) > args.triage_top:
        t = time.time()
        targets = triage_titles(beam, targets, args.triage_top)
        print(f"triage kept {len(targets)} in {time.time()-t:.1f}s")
    if args.max_targets:
        targets = targets[:args.max_targets]
    if args.limit:
        targets = targets[:args.limit]

    os.makedirs(PDFDIR, exist_ok=True)
    out_path = os.path.join(OUT, f"hop{args.hop}_analyzed.jsonl")
    results = {}
    if os.path.exists(out_path):
        for line in open(out_path):
            try:
                rec = json.loads(line)
                results[rec["arxiv_id"]] = rec
            except Exception:
                pass
    # cross-hop dedup: skip anything already analysed in an earlier hop
    seen = set(results)
    for f in glob.glob(os.path.join(OUT, "hop*_analyzed.jsonl")):
        for line in open(f):
            try:
                seen.add(json.loads(line)["arxiv_id"])
            except Exception:
                pass
    todo = [t for t in targets if (t.get("arxiv_id") or t["key"]) not in seen]
    print(f"dedup: {len(seen)} already analysed in earlier hops, {len(todo)} new to process")
    print(f"streaming {len(todo)} papers (cached {len(results)})")

    arxiv_slots = SlotLimiter(3.5)
    oa_slots = SlotLimiter(1.0)
    q = queue.Queue(maxsize=64)
    stats = {"downloaded": 0, "download_failed": 0, "analyzed": 0, "no_quote": 0}
    lock = threading.Lock()

    def downloader(t):
        if t.get("arxiv_id"):
            arxiv_slots.wait()
            dest = os.path.join(PDFDIR, f"{t['arxiv_id']}.pdf")
            good, err = download(t["arxiv_id"], dest)
        else:
            oa_slots.wait()
            dest = os.path.join(PDFDIR, f"{safe_name(t['key'])}.pdf")
            good, err = download_url(t["oa_url"], dest)
        with lock:
            if good:
                stats["downloaded"] += 1
            else:
                stats["download_failed"] += 1
            n = stats["downloaded"] + stats["download_failed"]
        if n % 10 == 0:
            print(f"  [dl] {n}/{len(todo)} ok={stats['downloaded']} fail={stats['download_failed']}", flush=True)
        q.put((t, dest if good else None))
        if not good:
            print(f"  dl fail {t['key'][:40]}: {err}", file=sys.stderr)

    def analyser():
        while True:
            item = q.get()
            if item is None:
                return
            t, pdf = item
            if not pdf:
                continue
            try:
                text = pdf_text(pdf)
                if len(text) < 2000:
                    raise ValueError("text too short")
                rec = parse_json(beam.complete(SYSTEM, f"FULL TEXT:\n{text}", max_tokens=32768))
                if not rec:
                    raise ValueError("no json")
                key = t.get("arxiv_id") or t["key"]
                rec["arxiv_id"] = key
                rec["pdf_path"] = os.path.relpath(pdf, ROOT)
                rec["seeds_citing"] = t["seeds"]
                rec["chars_read"] = len(text)
                rec["triage"] = t.get("triage")
                nt = norm_text(text)
                for h in ("H1", "H2", "H3"):
                    part = rec.get(h) or {}
                    ok, ratio = quote_support(part.get("quote"), nt)
                    part["quote_verified"] = 1 if ok else 0
                    part["quote_match"] = ratio
                    rec[h] = part
                rec["score"] = score_paper(rec, len(t["seeds"]))
                with lock:
                    stats["analyzed"] += 1
                    if stats["analyzed"] % 10 == 0:
                        print(f"  [an] {stats['analyzed']} analysed", flush=True)
                    results[key] = rec
                    with open(out_path, "a") as fh:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            except Exception as e:
                with lock:
                    stats["no_quote"] += 1
                print(f"  analyse fail {t['key'][:40]}: {str(e)[:90]}", file=sys.stderr)
            finally:
                q.task_done()

    t_stream = time.time()
    consumers = [threading.Thread(target=analyser, daemon=True) for _ in range(args.analysis_workers)]
    for c in consumers:
        c.start()
    with ThreadPoolExecutor(max_workers=args.download_workers) as ex:
        list(ex.map(downloader, todo))
    for _ in consumers:
        q.put(None)
    for c in consumers:
        c.join()
    stream_s = time.time() - t_stream
    print(f"stream finished in {stream_s:.1f}s: downloaded={stats['downloaded']} "
          f"failed={stats['download_failed']} analysed={stats['analyzed']}")

    all_recs = list(results.values())
    quoted = [r for r in all_recs
              if any((r.get(h) or {}).get("quote_verified") for h in ("H1", "H2", "H3"))]
    ranked = sorted(all_recs, key=lambda r: (-r.get("score", 0), str(r["arxiv_id"])))
    picks = [r for r in ranked if r.get("score", 0) > 0 and
             any((r.get(h) or {}).get("related") == "yes" and (r.get(h) or {}).get("quote_verified")
                 for h in ("H1", "H2", "H3"))][:args.top]
    design = [r for r in picks if r.get("delivery_modality_manipulated") == "yes"
              or r.get("planted_error") == "yes"]

    con = sqlite3.connect(DB)
    con.executescript(METRICS_SCHEMA)
    for r in all_recs:
        for h in ("H1", "H2", "H3"):
            part = r.get(h) or {}
            con.execute("INSERT OR REPLACE INTO paper_evidence(arxiv_id, hop, hypothesis, related, quote, "
                        "quote_verified, why, delivery_iv, planted_error, n_participants, study_type, title, score) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (r["arxiv_id"], args.hop, h, part.get("related"), part.get("quote"),
                         part.get("quote_verified"), part.get("why"),
                         r.get("delivery_modality_manipulated"), r.get("planted_error"),
                         str(r.get("n_participants")), r.get("study_type"), r.get("title") or "",
                         r.get("score")))
    for i, r in enumerate(picks, 1):
        con.execute("INSERT OR REPLACE INTO chain_seeds(hop, arxiv_id, title, score, reason, selected_by) "
                    "VALUES(?,?,?,?,?,?)",
                    (args.hop + 1, r["arxiv_id"], r.get("title") or "", r["score"],
                     f"hop{args.hop} rank {i}: verified quotes for "
                     f"{','.join(h for h in ('H1','H2','H3') if (r.get(h) or {}).get('related')=='yes')}",
                     "rule"))
    med = statistics.median([r.get("score", 0) for r in picks]) if picks else 0
    con.execute("INSERT OR REPLACE INTO hop_metrics(hop, started_at, wall_seconds, n_refs, n_candidates, "
                "n_triage_kept, n_downloaded, n_analyzed, n_with_quote, n_seeds, n_seeds_verified, "
                "n_design_match, median_score, note) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (args.hop, time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t0)),
                 round(time.time() - t0, 1), data["n_refs"], len(list(load_targets(args, data))),
                 len(targets), stats["downloaded"], len(all_recs), len(quoted), len(picks), len(picks),
                 len(design), med, f"stream={stream_s:.0f}s oa={args.use_oa}"))
    con.commit()

    lines = [f"# Chain hop {args.hop} — pipelined run", "",
             f"- candidates: {len(load_targets(args, data))}; downloaded {stats['downloaded']}; "
             f"analysed {len(all_recs)}; with >=1 verified quote: {len(quoted)}",
             f"- nominated seeds: {len(picks)} (design-match: {len(design)}); median score {med}",
             f"- wall time: {time.time()-t0:.0f}s (stream {stream_s:.0f}s, download and analysis overlapped)", "",
             "| # | id | score | year | delivery | planted | N | H1/H2/H3 | title |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(picks, 1):
        hs = "/".join((r.get(h) or {}).get("related", "-")[:1].upper() for h in ("H1", "H2", "H3"))
        lines.append(f"| {i} | {r['arxiv_id']} | {r['score']} | {r.get('year') or '-'} | "
                     f"{r.get('delivery_modality_manipulated','-')} | {r.get('planted_error','-')} | "
                     f"{r.get('n_participants','-')} | {hs} | {(r.get('title') or '')[:66].replace('|','/')} |")
    lines += ["", "## Verified evidence quotes (seeds only)", ""]
    for i, r in enumerate(picks, 1):
        for h in ("H1", "H2", "H3"):
            part = r.get(h) or {}
            if part.get("related") == "yes" and part.get("quote_verified"):
                lines.append(f"{i}. **{r['arxiv_id']} {h}** — \"{part['quote'][:180]}\"")
    report = os.path.join(OUT, f"hop{args.hop}_report.md")
    open(report, "w").write("\n".join(lines) + "\n")
    print(f"\nseeds={len(picks)} (design-match {len(design)}), median score {med}")
    print(f"wall={time.time()-t0:.0f}s -> {report}")
    con.close()


if __name__ == "__main__":
    main()
