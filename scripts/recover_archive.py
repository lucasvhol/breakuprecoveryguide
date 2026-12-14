#!/usr/bin/env python3
"""Retrieve bounded, public Wayback candidates for human review; never deploy."""
import argparse
import hashlib
import io
import json
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlencode, unquote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from bs4 import BeautifulSoup
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WAYBACK = "https://web.archive.org"
LIMIT = 12 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 25_000_000
UA = "BreakupRecoveryGuideArchive/1.0 (public historical preservation)"
ORIGINAL_HOSTS = {"breakuprecoveryguide.com", "www.breakuprecoveryguide.com"}

class ArchiveOnlyRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urlsplit(newurl)
        if parts.scheme != "https" or parts.hostname not in {"web.archive.org", "archive.org"}:
            raise ValueError("Redirect outside the archive service")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

OPENER = build_opener(ArchiveOnlyRedirect())

def get(url, timeout=15):
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname not in {"web.archive.org", "archive.org"}:
        raise ValueError("Unapproved network destination")
    request = Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
    with OPENER.open(request, timeout=timeout) as response:
        raw = response.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Response exceeds byte limit")
        return raw, response.geturl(), response.headers.get("Content-Type", "")

def same_original(a, b):
    x, y = urlsplit(a), urlsplit(b)
    return (x.scheme in {"http", "https"} and y.scheme in {"http", "https"}
            and x.hostname in ORIGINAL_HOSTS and y.hostname in ORIGINAL_HOSTS
            and unquote(x.path) == unquote(y.path) and x.query == y.query)

def replay_identity(url, original):
    p = urlsplit(url)
    if p.hostname != "web.archive.org" or p.scheme != "https":
        raise ValueError("Not a Wayback replay URL")
    match = re.match(r"^/web/(\d{14})(?:id_|im_|if_)?/(https?://.+)$", p.path)
    if not match:
        raise ValueError("No explicit capture timestamp")
    actual = unquote(match.group(2)) + ("?" + p.query if p.query else "")
    if not same_original(actual, original):
        raise ValueError("Capture redirects to a different original resource")
    return match.group(1), actual

def lookup(target):
    query = urlencode({"url": target["url"], "timestamp": target["capture_hint"]})
    raw, _, _ = get("https://archive.org/wayback/available?" + query)
    closest = json.loads(raw).get("archived_snapshots", {}).get("closest", {})
    if not closest.get("available") or str(closest.get("status")) != "200":
        return None
    ts = closest.get("timestamp", "")
    if not re.fullmatch(r"\d{14}", ts):
        raise ValueError("Invalid capture timestamp")
    # Verify the availability result identifies the exact original URL.
    url = closest.get("url", "").replace("http://web.archive.org/", WAYBACK + "/", 1)
    replay_identity(url, target["url"])
    return ts

def verify_image(raw, content_type):
    if not content_type.lower().startswith("image/"):
        raise ValueError("Replay did not return an image MIME type")
    with Image.open(io.BytesIO(raw)) as im:
        fmt, size = im.format, im.size
        if fmt not in {"JPEG", "PNG", "GIF", "WEBP"}:
            raise ValueError("Unapproved raster format")
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
    return fmt, size

def normalized_text(node):
    return "\n".join(line.strip() for line in node.get_text("\n").splitlines() if line.strip())

def public_comments(raw, content_type, lang):
    if "html" not in content_type.lower():
        raise ValueError("Replay did not return HTML")
    soup = BeautifulSoup(raw, "html5lib")
    container = soup.select_one("article#Comments")
    if container is None:
        raise ValueError("No captured public comment container (possibly dynamic page)")
    heading = container.find(["h1", "h2", "h3", "h4"])
    page_label = heading.get_text(" ", strip=True) if heading else ""
    results = []
    for entry in container.select(".comment"):
        body = entry.select_one(".commentText")
        if not body:
            continue
        for element in body.select("script,style,form,input,textarea,iframe,object,embed"):
            element.decompose()
        identity = entry.select_one(".commenterID")
        message = normalized_text(body)
        if not message:
            continue
        # The candidate is plain text, not executable replay HTML.
        results.append({"display_identity": normalized_text(identity) if identity else "",
                        "text": message, "lang": lang,
                        "sha256": hashlib.sha256(message.encode()).hexdigest()})
    if not results:
        raise ValueError("No readable public comments in capture")
    return page_label, results

def recover(target, out):
    result = {"id": target["id"], "kind": target["kind"], "original_url": target["url"],
              "page": target["page"], "status": "unavailable"}
    try:
        timestamp = lookup(target)
        if timestamp is None:
            result["reason"] = "Availability API returned no HTTP 200 capture"
            return result
        replay = f"{WAYBACK}/web/{timestamp}id_/{target['url']}"
        result["requested_capture"] = timestamp
        raw, final, mime = get(replay)
        actual_ts, actual_original = replay_identity(final, target["url"])
        result.update(capture_timestamp=actual_ts, capture_url=final,
                      original_url=actual_original, content_type=mime,
                      source_sha256=hashlib.sha256(raw).hexdigest(), source_bytes=len(raw))
        if target["kind"] == "image":
            fmt, size = verify_image(raw, mime)
            ext = {"JPEG": "jpg", "PNG": "png", "GIF": "gif", "WEBP": "webp"}[fmt]
            path = out / "candidates" / f"{target['id']}.{ext}"
            path.write_bytes(raw)
            result.update(width=size[0], height=size[1])
        else:
            label, records = public_comments(raw, mime, target["lang"])
            expected_page = int(target["id"].rsplit("-", 1)[1])
            if expected_page > 1:
                # Prevent silently mistaking a replay of page 1 for another page.
                match = re.search(r"(?:página|pagina|page)\s*(\d+)\s*(?:de|of)", label, re.I)
                if not match or int(match.group(1)) != expected_page:
                    raise ValueError("Captured pagination label does not match requested page")
            path = out / "candidates" / f"{target['id']}.json"
            path.write_text(json.dumps({"page_label": label, "records": records}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            result["comment_count"] = len(records)
        result.update(status="candidate", candidate=path.relative_to(out).as_posix(),
                      candidate_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
        result["reason"] = str(exc)[:300]
        if isinstance(exc, (HTTPError, URLError, TimeoutError)):
            result["status"] = "retrieval_error"
    return result

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=44)
    ap.add_argument("--kind", choices=["all", "image", "comments"], default="all")
    args = ap.parse_args()
    manifest = json.loads((ROOT / "docs/recovery-targets.json").read_text(encoding="utf-8"))
    targets = [t for t in manifest["targets"] if args.kind in {"all", t["kind"]}]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "candidates").mkdir(exist_ok=True)
    results = []
    consecutive_errors = 0
    for target in targets[:max(0, args.limit)]:
        if consecutive_errors >= 3:
            results.append({"id": target["id"], "kind": target["kind"], "original_url": target["url"],
                            "status": "not_attempted", "reason": "Three consecutive archive network failures; bounded retry on a later run"})
            continue
        result = recover(target, args.out)
        results.append(result)
        consecutive_errors = consecutive_errors + 1 if result["status"] == "retrieval_error" else 0
        print(target["id"], result["status"], flush=True)
        time.sleep(1)
    counts = {s: sum(r["status"] == s for r in results) for s in sorted({r["status"] for r in results})}
    report = {"source_commit": manifest["source_commit"], "summary": counts, "results": results,
              "publication": "Review candidates and provenance before any public integration."}
    (args.out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Recovery summary:", json.dumps(counts, sort_keys=True))
    # Unavailable archival content is an expected outcome, not a software error.

if __name__ == "__main__":
    main()
