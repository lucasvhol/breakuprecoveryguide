#!/usr/bin/env python3
"""Normalize visual semantics without changing article prose or image assets."""
from pathlib import Path
import argparse
import re
from bs4 import BeautifulSoup, Tag
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = [ROOT / "index.html"] + sorted(
    p for lang in ("en", "es", "pt") for p in (ROOT / lang).glob("*.html")
)

def standalone_image(node):
    """Only move a genuinely standalone, uncaptioned trailing illustration."""
    if not isinstance(node, Tag):
        return None
    if node.name == "img" and "columnCenterImg" in node.get("class", []):
        return node
    if node.name == "p" and not node.get_text(strip=True):
        children = node.find_all(True, recursive=False)
        if len(children) == 1 and children[0].name == "img" and "columnCenterImg" in children[0].get("class", []):
            return children[0]
    return None

UNRECOVERED_IMAGES = [
    "interpreting_contact_from_ex.jpg",
    "user_image_860687297411272.jpg",
    "user_image_86491373043342267.jpg",
    "user_image_92543.jpg",
    "user_image_31597.jpg"
]
IMAGE_NOTICES = {
    "en": "Original illustration unavailable in the archive",
    "es": "Ilustración original no disponible en el archivo",
    "pt-BR": "Ilustração original indisponível no arquivo",
}

def original_image_source(img):
    return img.get("data-original-src", img.get("src", ""))

def repair_archival_images(soup, main):
    # These files are archived HTML error/redirect responses, not JPEGs.
    # Retain the original reference and show an explicit, neutral placeholder.
    for img in main.find_all("img"):
        original = original_image_source(img)
        filename = Path(urlsplit(original).path).name
        if filename not in UNRECOVERED_IMAGES:
            continue
        img["data-original-src"] = original
        is_comment = filename.startswith("user_image_")
        img["src"] = "../images/archived-avatar-unavailable.svg" if is_comment else "../images/archived-illustration-unavailable.svg"
        img["alt"] = "" if is_comment else IMAGE_NOTICES.get(soup.html.get("lang"), IMAGE_NOTICES["en"])
        if is_comment:
            img["width"], img["height"] = "120", "120"
        else:
            img["width"], img["height"] = "360", "160"
        classes = list(img.get("class", []))
        if "archive-image-placeholder" not in classes:
            img["class"] = classes + ["archive-image-placeholder"]

def repair_lists(soup, main):
    # Standalone artwork is not a list item. Split the list around the image
    # without reordering prose, adding a fake bullet, or changing list text.
    for lst in list(main.find_all("ul")):
        for img in list(lst.find_all("img", recursive=False)):
            parent = img.parent
            following = list(img.next_siblings)
            second = soup.new_tag("ul", attrs=dict(parent.attrs))
            second.attrs.pop("id", None)
            for node in following:
                second.append(node.extract())
            parent.insert_after(img.extract())
            if second.find("li", recursive=False):
                img.insert_after(second)
            if not parent.find("li", recursive=False):
                parent.decompose()

def normalize(soup):
    main = soup.find("main")
    if not main:
        return
    repair_archival_images(soup, main)
    repair_lists(soup, main)
    # Keep the old heading level as a class for styling and auditability,
    # but expose a continuous, meaningful hierarchy to assistive technology.
    previous = 0
    for h in main.find_all(re.compile(r"^h[1-6]$")):
        old = int(h.name[1])
        if h.has_attr("data-original-heading"):
            level = old
        else:
            if old == 1:
                level = 1
            elif h.find_parent("section") and h.find_parent("section").parent == main:
                level = 2
            elif old >= 4:
                level = old - 2
            else:
                level = old
            level = max(2, min(level, previous + 1)) if old != 1 else 1
            if level != old:
                h["data-original-heading"] = h.name
                h.name = f"h{level}"
        previous = level
        if h.name != "h1":
            classes = list(h.get("class", []))
            if "archive-heading" not in classes:
                h["class"] = classes + ["archive-heading"]
    for panel in main.select("article .multiColumn"):
        if panel.select_one(":scope > .article-illustration"):
            continue
        blocks = [c for c in panel.children if isinstance(c, Tag)]
        if not blocks:
            continue
        img = standalone_image(blocks[-1])
        # Do not move illustrations that are embedded mid-sentence, linked,
        # captioned, or interleaved with other illustrations.
        if img and len(panel.find_all("img")) == 1 and len(blocks) >= 3 and len(panel.get_text(strip=True)) >= 220:
            figure = soup.new_tag("figure", attrs={"class":"article-illustration"})
            img.extract()
            if blocks[-1] is not img:
                blocks[-1].decompose()
            figure.append(img)
            panel.insert(0, figure)
    # Improve a few clearly identified English-only illustration alternatives
    # in translated articles; retain every other original alt verbatim.
    translations = {
        "es": {
            "woman just broken up with": "Ilustración de una mujer tras una ruptura",
            "man just broken up with": "Ilustración de un hombre tras una ruptura",
        },
        "pt-BR": {
            "woman just broken up with": "Ilustração de uma mulher após um término",
            "man just broken up with": "Ilustração de um homem após um término",
        },
    }
    for img in main.find_all("img"):
        alt = img.get("alt", "")
        translated = translations.get(soup.html.get("lang"), {}).get(alt)
        if translated:
            img["alt"] = translated

def update(page, check=False):
    raw = page.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw, "html5lib")
    if not soup.find("meta", attrs={"name":"generator","content":"Static archive restoration"}):
        raise ValueError(f"Run scripts/restore.py before refining {page}")
    main = soup.find("main")
    original_text = list(main.stripped_strings) if main else []
    original_images = sorted(original_image_source(i) for i in soup.find_all("img"))
    before = str(soup)
    normalize(soup)
    if main and list(main.stripped_strings) != original_text:
        raise ValueError(f"Article text changed in {page}")
    if sorted(original_image_source(i) for i in soup.find_all("img")) != original_images:
        raise ValueError(f"Image inventory changed in {page}")
    after = str(soup)
    if before == after:
        return False
    if not check:
        page.write_text(after + "\n", encoding="utf-8")
    return True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="Fail if committed pages still need visual normalization")
    args = parser.parse_args()
    changed = [p.relative_to(ROOT).as_posix() for p in PAGES if update(p, args.check)]
    print(f"Visual refinement: {len(PAGES)} pages checked; {len(changed)} {'require normalization' if args.check else 'updated'}.")
    if args.check and changed:
        print("\n".join(changed))
        raise SystemExit(1)

if __name__ == "__main__":
    main()
