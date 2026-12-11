"""Build a topic's evidence from the source lists the products found.

    python tasks/research-gold/pack.py new tasks/research-gold/<topic>      folders + PROMPT-sources.txt from TOPIC.md
    python tasks/research-gold/pack.py links tasks/research-gold/<topic>    merge 1-links/<product>.txt into 1-links/links.csv
    python tasks/research-gold/pack.py fetch tasks/research-gold/<topic>    fetch every link once into 2-sources/fetched/

A product's file is 1-links/<product>.txt, or <product>-<n>.txt for a second run of the same product. Files starting with
_ are ignored. Fetching reuses the grader's snapshot (text only, cached by address), so a second run fetches nothing again.
"""
import csv, re, sys, threading, time, urllib.parse as U
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness.compare.report import snapshot  # noqa: E402

URL = re.compile(r"https?://[^\s<>\)\]\|\"`]+")


def norm(u: str) -> str:
    p = U.urlsplit(u.rstrip(".,;:*'"))
    q = [(k, v) for k, v in U.parse_qsl(p.query) if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    return U.urlunsplit((p.scheme.lower(), p.netloc.lower().removeprefix("www."), p.path.rstrip("/") or "/", U.urlencode(q), ""))


SOURCE_PROMPT = """I am building a reference library on the topic below, as of today. Find the primary sources a careful expert would rely on: the texts of laws and regulations, court decisions and dockets, official guidance and regulator pages, official statistics and datasets, company filings, drug labels, and peer-reviewed papers.

Include what changed in the last 12 months, anything proposed but not yet in force, earlier versions that have since been replaced, and sources that disagree with each other.

Do not write an analysis or a summary. List the sources under each heading below: as many as you can find, with no upper limit. Do not stop at a round number; keep searching until you stop finding new primary sources. One source per line, in this form:
title | issuing body or authors | date | direct URL

After the headings, you may add secondary sources (news, law-firm notes, blogs) under a final heading "Secondary".

Topic: {scope}

Headings:
{facets}
"""
FOLDERS = ("1-links", "2-sources/manual", "2-sources/fetched", "3-pack/evidence", "3-pack/negative", "4-facts", "5-map", "6-question", "7-checks")


def new(topic: Path) -> None:
    """Folders for a topic, and its source-finding prompt built from TOPIC.md (scope paragraph + numbered facets)."""
    text = (topic / "TOPIC.md").read_text()
    scope = text.split("\n\n")[1].strip()
    facets = "\n".join(l for l in text.split("## Facets")[1].strip().splitlines() if re.match(r"\d+\. ", l))
    for f in FOLDERS:
        (topic / f).mkdir(parents=True, exist_ok=True)
    index = topic / "2-sources/manual/INDEX.csv"
    if not index.exists():
        index.write_text("file,url,title,issuing_body,document_date,date_saved,note\n")
    (topic / "PROMPT-sources.txt").write_text(SOURCE_PROMPT.format(scope=scope, facets=facets))
    print(f"{topic.name}: {len(facets.splitlines())} facets")


def links(topic: Path) -> None:
    rows: dict[str, dict] = {}
    for f in sorted((topic / "1-links").glob("[!_]*.txt")):
        product = f.stem.split("-")[0]
        for line in f.read_text(errors="ignore").splitlines():
            for u in URL.findall(line):
                n = norm(u)
                r = rows.setdefault(n, {"url": n, "title": "", "found_by": set(), "runs": set(), "marked_secondary": False})
                r["found_by"].add(product)
                r["runs"].add(f.stem)
                r["marked_secondary"] |= bool(re.search(r"\bsecondary\b", line, re.I))
                title = re.sub(r"^\s*(?:[-*]|\d+\.|\[\d+\])\s*|\[E\d+(?:\.\d+)?\]", "", line.split(" | ")[0]).strip()
                if not r["title"] and title and not title.startswith("http"):
                    r["title"] = title[:200]
    out = topic / "1-links" / "links.csv"
    with out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["url", "title", "found_by", "n_products", "runs", "marked_secondary"])
        for r in sorted(rows.values(), key=lambda r: (-len(r["found_by"]), r["url"])):
            w.writerow([r["url"], r["title"], ";".join(sorted(r["found_by"])), len(r["found_by"]), ";".join(sorted(r["runs"])), int(r["marked_secondary"])])
    per = Counter(p for r in rows.values() for p in r["found_by"])
    print(f"{topic.name}: {len(rows)} unique links -> {out}")
    print("  per product:", dict(per))
    print("  found by n products:", dict(sorted(Counter(len(r["found_by"]) for r in rows.values()).items())))


def fetch(topic: Path, workers: int = 8, gap: float = 1.0) -> None:
    urls = [r["url"] for r in csv.DictReader((topic / "1-links" / "links.csv").open())]
    cache, last, lock = topic / "2-sources" / "fetched", {}, threading.Lock()

    def one(url):
        host = U.urlsplit(url).netloc
        with lock:  # at most one request per host every `gap` seconds
            wait = last.get(host, 0) + gap - time.time()
            last[host] = max(time.time(), last.get(host, 0) + gap)
        if wait > 0:
            time.sleep(wait)
        s = snapshot(url, cache)
        return s["access"]

    with ThreadPoolExecutor(max_workers=workers) as pool:
        got = list(pool.map(one, urls))
    print(f"{topic.name}: fetched {len(urls)} links:", dict(Counter(got)))


ELI_TYPE = {"dir": "L", "reg": "R", "reg_del": "R", "reg_impl": "R", "dec": "D", "dec_impl": "D"}
NO_RETRY = ("sec.gov",)  # the SEC asks automated clients to declare a contact address: decided separately


def alternates(url: str) -> list[str]:
    """Official or archived copies of the same document, in the order to try."""
    p = U.urlsplit(url)
    if "eur-lex.europa.eu" in p.netloc:  # EUR-Lex serves a script page; the Publications Office serves the text by CELEX number
        celex = re.search(r"CELEX[:%3A]+([0-9A-Z()%]+)", url, re.I)
        m = re.search(r"/eli/([a-z_]+)/(\d{4})/(\d+)(?:/(\d{4}-\d{2}-\d{2}))?", p.path)
        if celex:
            return [f"http://publications.europa.eu/resource/celex/{U.unquote(celex.group(1))}"]
        if m and m.group(1) in ELI_TYPE:
            base = f"{m.group(2)}{ELI_TYPE[m.group(1)]}{int(m.group(3)):04d}"
            return ([f"http://publications.europa.eu/resource/celex/0{base}-{m.group(4).replace('-', '')}"] if m.group(4) else []) + \
                   [f"http://publications.europa.eu/resource/celex/3{base}"]
        return []
    if "legislation.gov.uk" in p.netloc:
        return [f"https://www.legislation.gov.uk{p.path.replace('/contents', '')}/data.xml"]
    return [f"wayback:{url}"]


def _get_text(url: str) -> tuple[str, str]:
    """(text, address read) for one alternate, or ("", reason)."""
    from harness.compare.report import _html_text, _pdf_text
    import tempfile, urllib.request, json as J
    if url.startswith("wayback:"):
        orig = url[8:]
        q = J.loads(urllib.request.urlopen(f"http://archive.org/wayback/available?url={U.quote(orig, safe='')}", timeout=30).read())
        snap = (q.get("archived_snapshots") or {}).get("closest") or {}
        if not snap.get("available"):
            return "", "no archive copy"
        url = re.sub(r"/web/(\d+)/", r"/web/\1id_/", snap["url"])  # id_ = the page as captured, without the archive's toolbar
    for attempt in range(3):
        req = urllib.request.Request(url, headers={"User-Agent": "eval-research-client/1.0", "Accept-Language": "eng",
                                                   "Accept": "application/xhtml+xml, text/html;q=0.9, application/xml;q=0.8, */*;q=0.5"})
        with urllib.request.urlopen(req, timeout=90) as r:
            raw, ctype, status = r.read(40_000_000), r.headers.get("content-type", "").lower(), r.status
        if status != 202:  # legislation.gov.uk answers 202 while it builds the file
            break
        time.sleep(8)
    if raw[:5] == b"%PDF-":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(raw); f.flush()
            return _pdf_text(Path(f.name)), url
    return _html_text(raw.decode("utf-8", "replace")), url


def retry(topic: Path) -> None:
    """Second route for every link the first fetch could not read; results replace the cached entry, with read_url recorded."""
    import json as J
    from harness.util import sha256_bytes
    cache = topic / "2-sources" / "fetched"
    todo = []
    for f in cache.glob("*.json"):
        m = J.loads(f.read_text())
        if m["access"] != "ok" and not any(h in m["url"] for h in NO_RETRY):
            todo.append(m)

    def one(m):
        for alt in alternates(m["url"]):
            try:
                text, read = _get_text(alt)
            except Exception as e:
                text, read = "", f"{type(e).__name__}"
            if len(text.strip()) > 200:
                key = sha256_bytes(m["url"].encode())[:20]
                (cache / f"{key}.txt").write_text(text)
                (cache / f"{key}.json").write_text(J.dumps({**m, "access": "ok", "read_url": read, "first_try": m["access"], "chars": len(text)}, indent=2))
                return "recovered"
        return "still failing"

    with ThreadPoolExecutor(max_workers=6) as pool:
        got = list(pool.map(one, todo))
    print(f"{topic.name}: retried {len(todo)} (SEC left out):", dict(Counter(got)))


if __name__ == "__main__":
    {"new": new, "links": links, "fetch": fetch, "retry": retry}[sys.argv[1]](Path(sys.argv[2]))
