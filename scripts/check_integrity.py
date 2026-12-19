#!/usr/bin/env python3
"""Check the reviewed editorial and asset inventories without external requests."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import sys

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
LOCALES = ("en", "es", "pt")
ASSET_DIRS = ("assets", "css", "images", "js")


def normalized(text):
    """Normalize layout whitespace, not words, punctuation, accents or case."""
    return re.sub(r"\s+", " ", text).strip()


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse(path):
    return html.parse(str(path), parser=html.HTMLParser(encoding="utf-8"))


def by_class(name):
    return f'contains(concat(" ",normalize-space(@class)," ")," {name} ")'


def unique(nodes, description):
    if len(nodes) != 1:
        raise ValueError(f"expected one {description}, got {len(nodes)}")
    return nodes[0]


def article_text(article):
    # Restoration notices are separately identified; they are not historical prose.
    for notice in article.xpath(f'.//*[{by_class("archive-message")}]'):
        notice.drop_tree()
    return normalized(article.text_content())


def scopes(path, source=False):
    """Produce named editorial scopes; comments are hashed separately in order."""
    tree = parse(path)
    result = {}
    name = path.name
    if name in ("index.html", "Topics.html"):
        region = unique(tree.xpath('//div[@class="main"]' if source else '//main'), "page content")
        for card in region.xpath('./section[@id]'):
            key = f'card:{card.get("id")}'
            if key in result:
                raise ValueError(f"duplicate {key}")
            result[key] = normalized(card.text_content())
        if name == "Topics.html":
            result["title"] = normalized(unique(region.xpath("./h2" if source else "./h1"), "topics title").text_content())
    elif name == "Comments.html":
        intro = unique(tree.xpath('//*[@id="commentIntro"]'), "comment introduction")
        message = normalized(intro.text_content())
        if source and path.parent.name == "en":
            # The obsolete submission link text was removed during restoration.
            if message.count(" leave comment") != 1:
                raise ValueError("unexpected English comment-introduction source")
            message = message.replace(" leave comment", "", 1)
        result["introduction"] = message
        texts = tree.xpath(f'//*[{by_class("commentText")}]')
        for i, entry in enumerate(texts, 1):
            # Candidate archives use spaces between HTML text nodes.
            result[f"comment:{i:03d}"] = normalized(" ".join(entry.itertext()))
    else:
        for article in tree.xpath('//article[@id]'):
            ident = article.get("id")
            if ident == "srTW" and source:
                # The live-search widget is not historical article prose.
                continue
            key = f"article:{ident}"
            if key in result:
                raise ValueError(f"duplicate {key}")
            result[key] = article_text(article)
    if not result:
        raise ValueError("no editorial scope")
    return result


def editorial(root, baseline):
    failures = []
    actual_paths = {
        f"{lang}/{p.name}" for lang in LOCALES for p in (root / lang).glob("*.html")
    }
    expected = baseline["pages"]
    if actual_paths != set(expected):
        failures.append(f"editorial page inventory changed: missing {sorted(set(expected)-actual_paths)}, new {sorted(actual_paths-set(expected))}")
    for path in sorted(actual_paths & set(expected)):
        try:
            actual = {k: digest(v) for k, v in scopes(root / path).items()}
            reference = expected[path]["text_sha256"]
            changed = sorted(k for k in actual.keys() | reference.keys() if actual.get(k) != reference.get(k))
            if changed:
                failures.append(f"{path}: editorial text changed: {', '.join(changed)}")
            if path.endswith("/Comments.html"):
                comment_hashes = [v for k, v in actual.items() if k.startswith("comment:")]
                if any(count > 1 for count in Counter(comment_hashes).values()):
                    failures.append(f"{path}: duplicate comment text")
        except (ValueError, OSError, html.etree.ParserError) as exc:
            failures.append(f"{path}: {exc}")
    return failures


def git_blob_sha1(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def resources(root, inventory):
    failures = []
    actual = {
        str(p.relative_to(root)) for directory in ASSET_DIRS
        for p in (root / directory).rglob("*") if p.is_file()
    }
    expected = {item["path"]: item for item in inventory["resources"]}
    if actual != set(expected):
        failures.append(f"asset inventory changed: missing {sorted(set(expected)-actual)}, new {sorted(actual-set(expected))}")
    for path in sorted(actual & set(expected)):
        data = (root / path).read_bytes()
        item = expected[path]
        if len(data) != item["bytes"] or git_blob_sha1(data) != item["git_blob_sha1"]:
            failures.append(f"{path}: size or Git blob identity changed")
        if item.get("sha256") and hashlib.sha256(data).hexdigest() != item["sha256"]:
            failures.append(f"{path}: SHA-256 changed")
    return failures


def main():
    baseline = json.loads((ROOT / "docs/editorial-baseline.json").read_text(encoding="utf-8"))
    inventory = json.loads((ROOT / "docs/resource-inventory.json").read_text(encoding="utf-8"))
    errors = editorial(ROOT, baseline) + resources(ROOT, inventory)
    print(f"Integrity: {len(baseline['pages'])} localized pages, {len(inventory['resources'])} asset files, {len(errors)} errors")
    for error in errors:
        print("ERROR", error)
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
