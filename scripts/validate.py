#!/usr/bin/env python3
"""Validate the restored static site without contacting external services."""
from pathlib import Path
from urllib.parse import urlsplit, unquote
import re
import sys
from bs4 import BeautifulSoup
import html5lib
from collections import Counter
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
LANG={"en":"en","es":"es","pt":"pt-BR"}
pages=[ROOT/"index.html"]+sorted(p for k in LANG for p in (ROOT/k).glob("*.html"))
errors=[]
warnings=[]
checked_images=set()
def fail(p,message):errors.append(f"{p.relative_to(ROOT)}: {message}")
def warn(p,message):warnings.append(f"{p.relative_to(ROOT)}: {message}")
def check_url(p, value, soup=None):
    if not value:return
    try:u=urlsplit(value)
    except ValueError:
        fail(p,f"invalid URL {value}");return
    if value.startswith(("/web/","javascript:","vbscript:")):fail(p,f"obsolete URL {value}");return
    if u.scheme or u.netloc:return
    if not u.path:
        if u.fragment and soup and not soup.find(id=unquote(u.fragment)) and not soup.find(attrs={"name":unquote(u.fragment)}):
            warn(p,f"missing fragment {value}")
        return
    target=(p.parent/unquote(u.path)).resolve() if not u.path.startswith("/") else (ROOT/unquote(u.path).lstrip("/")).resolve()
    if target.is_dir():target=target/"index.html"
    if not target.is_relative_to(ROOT) or not target.is_file():
        fail(p,f"missing resource {value}")
        return
    if target.suffix.lower() in (".jpg",".jpeg",".png",".gif",".webp") and target not in checked_images:
        checked_images.add(target)
        try:
            with Image.open(target) as im:im.verify()
        except (OSError, ValueError) as exc:
            fail(p,f"invalid image file {value}: {exc}")

for p in pages:
    raw=p.read_text(encoding="utf-8")
    soup=BeautifulSoup(raw,"html5lib")
    if not raw.lstrip().lower().startswith("<!doctype html>"):fail(p,"missing leading HTML5 doctype")
    if soup.html.get("lang")!=LANG.get(p.parent.name,"en"):fail(p,"incorrect page language")
    if len(soup.select("h1"))!=1:fail(p,"expected exactly one h1")
    if len(soup.select("main"))!=1:fail(p,"expected exactly one main landmark")
    last_heading=0
    for heading in soup.select("main h1,main h2,main h3,main h4,main h5,main h6"):
        level=int(heading.name[1])
        if level>last_heading+1:fail(p,f"skipped heading level: h{last_heading} to h{level}")
        last_heading=level
    if len(soup.select('link[rel=canonical]'))!=1:fail(p,"missing or duplicate canonical")
    if len(soup.select('meta[name=description]'))!=1:fail(p,"missing or duplicate description")
    if len(soup.select('meta[name=viewport]'))!=1:fail(p,"missing or duplicate viewport")
    for ident,n in Counter(e["id"] for e in soup.select("[id]")).items():
        if n>1:fail(p,f"duplicate id {ident}")
    for lst in soup.select("ul,ol"):
        for child in lst.find_all(True, recursive=False):
            if child.name not in ("li","script","template"):
                fail(p,f"invalid direct list child: {child.name}")
    for e in soup.select("img"):
        if not e.has_attr("alt"):fail(p,"image missing alt")
    for e in soup.find_all(True):
        for a in ("href","src","action"):
            if e.has_attr(a):check_url(p,e[a],soup)
        if e.has_attr("srcset"):
            for item in e["srcset"].split(","):check_url(p,item.strip().split()[0],soup)
        if any(a.lower().startswith("on") for a in e.attrs):fail(p,"inline event handler")
    if soup.select("form,iframe,object,embed"):fail(p,"obsolete dynamic element")
    if re.search(r"new\s+Braizas|mpf\.php|eval\s*\(",raw):fail(p,"obsolete active script")
    for sc in soup.find_all("script"):
        if sc.get("type")!="application/ld+json" and sc.get("src")!="../js/archive.js":
            fail(p,"unexpected script")
    parser=html5lib.HTMLParser(strict=False)
    parser.parse(raw)
    for pos,code,data in parser.errors:
        warn(p,f"HTML parser {pos}: {code}")
    if p.parent.name in LANG:
        for k,lang in LANG.items():
            if not soup.select_one(f'link[rel=alternate][hreflang="{lang}"]'):fail(p,f"missing alternate {lang}")
        for k in LANG:
            if not (ROOT/k/p.name).exists():fail(p,f"missing translated page {k}/{p.name}")
for css in (ROOT/"css").glob("*.css"):
    # Check static stylesheets actually loaded by restored pages.
    if css.name not in ("fonts.css","archive.css","BURecov_style.css"):continue
    for m in re.finditer(r"url\(\s*(['\"]?)([^)'\"\s]+)\1\s*\)",css.read_text(encoding="utf-8")):
        check_url(css,m.group(2))
for asset in ("404.html","robots.txt","sitemap.xml","images/favicon.svg"):
    if not (ROOT/asset).is_file():errors.append(f"missing {asset}")
print(f"Validated {len(pages)} pages: {len(errors)} errors, {len(warnings)} parser/anchor advisories.")
for w in warnings[:50]:print("ADVISORY",w)
if len(warnings)>50:print(f"... {len(warnings)-50} additional advisories")
for e in errors:print("ERROR",e)
sys.exit(bool(errors))
