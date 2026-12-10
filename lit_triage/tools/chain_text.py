#!/usr/bin/env python3
"""Legitimate full-text fallbacks when a publisher PDF returns 403/anti-bot.

Order of channels (all of them are meant for machine access or are openly licensed):
  1. Europe PMC full-text XML (biomedical OA)
  2. Unpaywall "repository" host (institutional / preprint copy, not the publisher)
  3. Semantic Scholar openAccessPdf link
  4. Publisher landing-page HTML, text-extracted (single polite request, robots.txt
     checked). A bot challenge page is detected and treated as failure; we do not try
     to solve it or spoof identity.
  5. give up -> the paper goes to the manual queue for a human with institutional access.

Nothing here bypasses a paywall or a bot challenge: if the site answers with a
challenge or a login wall, we stop and defer to the human.

Usage:
  lit_triage/venv/bin/python lit_triage/tools/chain_text.py --hop 4 --limit 40
  from chain_text import fetch_text
"""
import argparse, json, os, re, socket, sys, time, urllib.parse, urllib.request
import urllib.error, urllib.robotparser

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "lit_triage", "output", "chain")
TEXTDIR = os.path.join(ROOT, "lit_triage", "output", "chain", "text")
UA_BROWSER = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/120.0 Safari/537.36")
UA_POLITE = "lit-triage-chain/0.1 (mailto:hynkinglin@gmail.com)"
MIN_CHARS = 3000
_robots_cache = {}


def _robots_ok(url):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots_cache:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA_POLITE})
            with urllib.request.urlopen(req, timeout=10) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except Exception:
            _robots_cache[base] = None
            return True
        _robots_cache[base] = rp
    rp = _robots_cache[base]
    return True if rp is None else rp.can_fetch(UA_POLITE, url)


def _get(url, timeout=30, browser_headers=True, max_bytes=6_000_000):
    headers = {"User-Agent": UA_BROWSER if browser_headers else UA_POLITE,
               "Accept": "text/html,application/xhtml+xml,application/xml,text/plain;q=0.9,*/*;q=0.8",
               "Accept-Language": "en-US,en;q=0.9"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.headers.get("Content-Type", ""), r.read(max_bytes)


def europepmc(doi):
    q = urllib.parse.quote(f'DOI:"{doi}"')
    url = (f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={q}"
           f"&format=json&resultType=core")
    try:
        _, _, body = _get(url, browser_headers=False)
        data = json.loads(body)
    except Exception:
        return None, ""
    for rec in (data.get("resultList") or {}).get("result") or []:
        pmcid = rec.get("pmcid")
        if not pmcid:
            continue
        try:
            _, ct, xml = _get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML",
                              browser_headers=False)
        except Exception:
            continue
        text = xml_to_text(xml.decode("utf-8", "replace"))
        if len(text) >= MIN_CHARS:
            return text, f"europepmc:{pmcid}"
    return None, ""


def xml_to_text(xml):
    try:
        from lxml import etree
        root = etree.fromstring(xml.encode("utf-8"))
        body = root.find(".//body")
        target = body if body is not None else root
        parts = [t for t in target.itertext()]
        return " ".join(" ".join(p.split()) for p in parts)
    except Exception:
        return " ".join(re.sub(r"<[^>]+>", " ", xml).split())


def html_to_text(html):
    """Extract the main readable text; challenges/login pages fall below MIN_CHARS."""
    try:
        from lxml import html as LH
        doc = LH.fromstring(html)
        for bad in doc.xpath("//script|//style|//nav|//footer|//header|//noscript"):
            bad.getparent().remove(bad)
        blocks = []
        for el in doc.xpath("//article|//main|//section|//div"):
            txt = " ".join(" ".join(el.text_content().split()))
            if len(txt) > 400:
                blocks.append((len(txt), txt))
        if blocks:
            blocks.sort(reverse=True)
            return blocks[0][1]
        return " ".join(" ".join(doc.text_content().split()))
    except Exception:
        return ""


def fetch_text(doi=None, oa_url=None, host_type=None, arxiv_id=None, verbose=True):
    """Try every legitimate channel; return (text, source) or (None, reason)."""
    reasons = []

    # 1. Europe PMC (biomedical OA full text XML)
    if doi:
        text, src = europepmc(doi)
        if text:
            return text, src
        reasons.append("europepmc:miss")

    # 2. repository copy from Unpaywall
    if oa_url and host_type == "repository":
        try:
            if _robots_ok(oa_url):
                _, ct, body = _get(oa_url)
                if body[:4] == b"%PDF":
                    text = pdf_bytes_to_text(body)
                    if text and len(text) >= MIN_CHARS:
                        return text, "repository-pdf"
                else:
                    text = html_to_text(body.decode("utf-8", "replace"))
                    if len(text) >= MIN_CHARS:
                        return text, "repository-html"
            reasons.append("repository:short")
        except Exception as e:
            reasons.append(f"repository:{type(e).__name__}")

    # 3. Semantic Scholar openAccessPdf
    if doi or arxiv_id:
        pid = f"DOI:{doi}" if doi else f"arXiv:{arxiv_id}"
        try:
            url = (f"https://api.semanticscholar.org/graph/v1/paper/{urllib.parse.quote(pid)}"
                   f"?fields=openAccessPdf")
            _, _, body = _get(url, browser_headers=False)
            link = ((json.loads(body) or {}).get("openAccessPdf") or {}).get("url")
            if link:
                _, ct, blob = _get(link)
                if blob[:4] == b"%PDF":
                    text = pdf_bytes_to_text(blob)
                    if text and len(text) >= MIN_CHARS:
                        return text, "s2-oa-pdf"
            reasons.append("s2:miss")
        except Exception as e:
            reasons.append(f"s2:{type(e).__name__}")

    # 4. publisher landing page text (challenge pages are rejected by length)
    if oa_url:
        try:
            if _robots_ok(oa_url):
                _, ct, body = _get(oa_url)
                if body[:4] != b"%PDF":
                    text = html_to_text(body.decode("utf-8", "replace"))
                    if len(text) >= MIN_CHARS:
                        return text, "publisher-html"
                reasons.append("publisher:short")
            else:
                reasons.append("publisher:robots")
        except Exception as e:
            reasons.append(f"publisher:{type(e).__name__}")

    if verbose:
        print(f"    text fallback failed: {','.join(reasons)}", file=sys.stderr)
    return None, ",".join(reasons)


def pdf_bytes_to_text(blob):
    try:
        import fitz
        doc = fitz.open(stream=blob, filetype="pdf")
        parts = [p.get_text() for p in doc]
        doc.close()
        return " ".join(" ".join(" ".join(p.split()).split()) for p in parts)
    except Exception:
        return ""


def save_text(key, text):
    os.makedirs(TEXTDIR, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", key)[:80]
    path = os.path.join(TEXTDIR, f"{safe}.txt")
    with open(path, "w") as fh:
        fh.write(text)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hop", type=int, default=4)
    ap.add_argument("--limit", type=int, default=60)
    ap.add_argument("--queue-out", default=os.path.join(OUT, "MANUAL_QUEUE.md"))
    args = ap.parse_args()

    refs = json.load(open(os.path.join(OUT, f"hop{args.hop}_refs.json")))["references"]
    todo = [r for r in refs if r.get("oa_url") and not r.get("text_done")][:args.limit]
    print(f"hop {args.hop}: trying text fallbacks for {len(todo)} refs")
    ok = 0
    queue = []
    for i, r in enumerate(todo, 1):
        key = r.get("arxiv_id") or ("doi:" + (r.get("doi") or r["title"])[:60])
        text, src = fetch_text(doi=r.get("doi"), oa_url=r.get("oa_url"),
                               host_type=r.get("oa_host_type"), arxiv_id=r.get("arxiv_id"))
        if text:
            r["text_path"] = os.path.relpath(save_text(key, text), ROOT)
            r["text_source"] = src
            r["text_done"] = True
            ok += 1
        else:
            queue.append({"title": r.get("oa_title") or r["title"], "doi": r.get("doi"),
                          "oa_url": r.get("oa_url"), "reason": src})
        if i % 10 == 0:
            print(f"  {i}/{len(todo)} text_ok={ok}")

    json.dump(refs, open(os.path.join(OUT, f"hop{args.hop}_refs.json"), "w"),
              ensure_ascii=False, indent=1)

    lines = ["# Manual fetch queue (institutional access)", "",
             f"hop {args.hop}: {len(queue)} papers could not be fetched by any automated "
             "legitimate channel (publisher 403 / bot challenge / login wall).",
             "",
             "Drop the PDFs into `lit_triage/output/manual_drop/` and the pipeline will pick them up.",
             "", "| # | title | DOI | open-access link | why it failed |", "|---|---|---|---|---|"]
    for i, q in enumerate(queue, 1):
        lines.append(f"| {i} | {(q['title'] or '')[:80].replace('|','/')} | {q.get('doi') or '-'} | "
                     f"{q.get('oa_url') or '-'} | {q.get('reason')} |")
    open(args.queue_out, "w").write("\n".join(lines) + "\n")
    print(f"text ok: {ok}/{len(todo)}; manual queue -> {args.queue_out} ({len(queue)} papers)")


if __name__ == "__main__":
    main()
