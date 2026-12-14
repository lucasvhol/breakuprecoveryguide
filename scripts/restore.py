#!/usr/bin/env python3
"""Restore the static archive in place. Run from a clean checkout.

Original prose is retained; nonfunctional interactive controls are replaced
with localized archival explanations. Existing public HTML paths are stable.
"""
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, unquote, quote
import json
import re
import sys
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup, Comment, NavigableString
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://lucasvhol.github.io/breakuprecoveryguide/"
LANG = {
    "en": dict(lang="en", name="English", title="Breakup Recovery Guide", notice="Archive notice", credit="Preserved and restored by", archive="This is a preserved version of breakuprecoveryguide.com for educational purposes.", skip="Skip to content", navigation="Article navigation", languages="Languages", home="Home", topics="Topic list", previous="Previous topic", next="Next topic", unavailable="The original contact and submission service is no longer available. This archive does not collect messages or personal information.", comments="Archived comments", partial="Only the comments recovered in this snapshot are available here.", snapshot="Historical snapshot — these search terms were recorded by the original website in 2017. This page does not show live visitors or update automatically.", about="About this page", search="Filter available comments", noresults="No matching archived comments.", missing="This resource was not recovered.", historical="Original historical text; references to live services no longer apply."),
    "es": dict(lang="es", name="Español", title="Guía de recuperación tras una ruptura", notice="Aviso de archivo", credit="Preservación y restauración por", archive="Esta es una versión preservada de breakuprecoveryguide.com con fines educativos.", skip="Ir al contenido", navigation="Navegación de artículos", languages="Idiomas", home="Inicio", topics="Lista de temas", previous="Tema anterior", next="Tema siguiente", unavailable="El servicio original de contacto y envío ya no está disponible. Este archivo no recoge mensajes ni información personal.", comments="Comentarios archivados", partial="Aquí solo están disponibles los comentarios recuperados en esta captura.", snapshot="Captura histórica: estos términos de búsqueda fueron registrados por el sitio original en 2017. Esta página no muestra visitantes en directo ni se actualiza automáticamente.", about="Acerca de esta página", search="Filtrar comentarios disponibles", noresults="No hay comentarios archivados que coincidan.", missing="Este recurso no se ha recuperado.", historical="Texto histórico original; las referencias a servicios en directo ya no son aplicables."),
    "pt": dict(lang="pt-BR", name="Português", title="Guia de recuperação após o término", notice="Aviso de preservação", credit="Preservação e restauração por", archive="Esta é uma versão preservada de breakuprecoveryguide.com para fins educacionais.", skip="Ir para o conteúdo", navigation="Navegação de artigos", languages="Idiomas", home="Início", topics="Lista de tópicos", previous="Tópico anterior", next="Próximo tópico", unavailable="O serviço original de contato e envio não está mais disponível. Este arquivo não coleta mensagens nem informações pessoais.", comments="Comentários arquivados", partial="Apenas os comentários recuperados nesta captura estão disponíveis aqui.", snapshot="Registro histórico: estes termos de busca foram registrados pelo site original em 2017. Esta página não mostra visitantes em tempo real nem se atualiza automaticamente.", about="Sobre esta página", search="Filtrar comentários disponíveis", noresults="Nenhum comentário arquivado corresponde à busca.", missing="Este recurso não foi recuperado.", historical="Texto histórico original; referências a serviços em tempo real não se aplicam mais."),
}
PAGES = [ROOT / "index.html"] + sorted(p for k in LANG for p in (ROOT/k).glob("*.html"))
REPORT = []

def tag(soup, element, text=None, **attrs):
    el = soup.new_tag(element, attrs=attrs)
    if text is not None:
        el.string = text
    return el

def notice(soup, text):
    return tag(soup, "p", text, **{"class": "archive-message"})

def set_meta(soup, key, value, prop="name"):
    for el in soup.find_all("meta", attrs={prop:key}):
        el.decompose()
    soup.head.append(tag(soup, "meta", **{prop:key, "content":value}))

def href_for(page):
    return BASE + page.relative_to(ROOT).as_posix()

def resolve_local(page, url):
    try:
        p = urlsplit(url)
    except ValueError:
        return None
    if p.scheme or p.netloc or not p.path:
        return None
    if p.path.startswith("/web/"):
        return False
    target = (page.parent / unquote(p.path)).resolve() if not p.path.startswith("/") else (ROOT / unquote(p.path).lstrip("/")).resolve()
    if target.is_dir():
        target = target / "index.html"
    return target

def clean_link(page, soup, el, attr, loc):
    value = el.get(attr, "").strip()
    if not value:
        return
    if page.parent.name == "pt" and value == "PainOfRejectionIsReal_en.html":
        value = "PainOfRejectionIsReal.html"
        el[attr] = value
    if value.startswith("/web/"):
        # Wayback replay paths are not hosted by GitHub Pages.
        if el.name == "a":
            el[attr] = "https://web.archive.org" + value
        elif el.name == "img":
            name = value.rsplit("/",1)[-1]
            if (ROOT/"images"/name).is_file():
                el[attr] = "../images/" + name
            else:
                REPORT.append((str(page.relative_to(ROOT)), value, "missing archived image"))
                el.replace_with(tag(soup, "span", loc["missing"], **{"class":"missing-resource"}))
        else:
            el.decompose()
        return
    if value.lower().startswith(("javascript:", "vbscript:")):
        if el.name == "a":
            el.name = "span"
            el.attrs.pop(attr, None)
        else:
            el.decompose()
        return
    target = resolve_local(page,value)
    if target is None or target is False or target.is_file():
        return
    # Repair case and extension errors without changing the public URL scheme.
    candidates = [target.with_suffix(".html")] if not target.suffix else []
    if target.parent.is_dir():
        candidates += [p for p in target.parent.iterdir() if p.name.lower()==target.name.lower()]
    if target.name.lower().endswith(".html"):
        candidates += [p for p in page.parent.glob("*.html") if p.stem.lower()==target.stem.lower()]
    for candidate in candidates:
        if candidate.is_file() and candidate.is_relative_to(ROOT):
            import os
            parts=urlsplit(value)
            el[attr]=urlunsplit(("", "", Path(os.path.relpath(candidate,page.parent)).as_posix(),parts.query,parts.fragment))
            return
    REPORT.append((str(page.relative_to(ROOT)),value,"missing local resource"))
    if el.name == "a":
        el.name="span"
        el.attrs.pop(attr,None)
        el["class"]=list(el.get("class",[]))+["missing-resource"]
        el["title"]=loc["missing"]
    elif el.name=="img":
        alt=el.get("alt","").strip()
        el.replace_with(tag(soup,"span",alt or loc["missing"],**{"class":"missing-resource"}))
    else:
        el.decompose()

def restore(page):
    raw=page.read_text(encoding="utf-8-sig",errors="strict")
    # Strip the extraction preamble before parsing; it contains no article text.
    match=re.search(r"<!doctype\s+html\s*>",raw,re.I)
    if match:
        raw=raw[match.start():]
    soup=BeautifulSoup(raw,"html5lib")
    key=page.parent.name if page.parent.name in LANG else "en"
    loc=LANG[key]
    is_root=page==ROOT/"index.html"
    if soup.find("meta",attrs={"name":"generator","content":"Static archive restoration"}):
        return
    soup.html["lang"]=loc["lang"]
    for el in list(soup.find_all(["script","iframe","object","embed","form","input","textarea","select","button"])):
        if el.parent is not None:
            el.decompose()
    for el in list(soup.find_all(["link","meta"])):
        if el.parent is None: continue
        if el.name=="link" and (str(el.get("href","")).startswith("/web/") or any(s in str(el.get("href","")) for s in ("banner-styles.css","iconochive.css","fonts.googleapis.com"))):
            el.decompose()
        elif el.name=="meta" and (str(el.get("http-equiv","")).lower() in ("refresh","content-type") or el.has_attr("charset")):
            el.decompose()
    for el in list(soup.find_all(string=lambda x:isinstance(x,Comment))):
        # Retain capture provenance, remove browser compatibility and replay timings.
        if re.search(r"FILE ARCHIVED ON|ALL OTHER CONTENT",str(el),re.I) and "FILE ARCHIVED ON" in str(el):
            el.replace_with(Comment(str(el).replace("JAVASCRIPT APPENDED BY WAYBACK MACHINE, COPYRIGHT INTERNET ARCHIVE.","")))
        else:
            el.extract()
    for el in soup.find_all(True):
        if el.parent is None or el.attrs is None: continue
        for attr in list(el.attrs):
            if attr.lower().startswith("on") or not re.fullmatch(r"[A-Za-z_:][A-Za-z0-9_.:-]*",attr):
                del el[attr]
        if el.get("id")=="jw":
            el.decompose()
    # Shared, local styles. Primary stylesheet retains original visual language.
    for link in list(soup.find_all("link",rel="stylesheet")):
        link.decompose()
    prefix="" if is_root else "../"
    for sheet in ("css/fonts.css","css/BURecov_style.css","css/archive.css"):
        if is_root and sheet=="css/BURecov_style.css": continue
        soup.head.append(tag(soup,"link",rel="stylesheet",href=prefix+sheet))
    if is_root:
        for st in soup.find_all("style"):
            st.string=(st.string or "").replace("assets/images/","images/").replace("line-height: 1em","line-height: 1.5")
        container=soup.select_one(".container")
        if container:
            container.name="main"
            container["id"]="main-content"
        for link in soup.select(".language-link"):
            dest=str(link.get("href","")).split("/")[0]
            if dest in LANG: link["lang"]=LANG[dest]["lang"]; link["hreflang"]=LANG[dest]["lang"]
        footer=soup.select_one(".footer")
        if footer: footer.name="footer"
    else:
        for st in soup.find_all("style"):
            # The historical visualization is rebuilt from its existing DOM.
            if page.name in ("YouAreNotAlone.html","Comments.html"):
                st.decompose()
        main=soup.select_one("div.main, main")
        if main:
            main.name="main"
            main["id"]="main-content"
        header=soup.header
        if header:
            logo=header.select_one("#LogoMiddle")
            if logo:
                logo.clear()
                a=tag(soup,"a",href="index.html",**{"class":"home-logo"})
                pic=tag(soup,"picture")
                suffix={"en":"","es":"_es","pt":"_pt"}[key]
                pic.append(tag(soup,"source",media="(max-width: 480px)",srcset="../images/logoMobile"+suffix+".png"))
                pic.append(tag(soup,"img",src="../images/logo"+suffix+".png",alt=loc["title"]))
                a.append(pic);logo.append(a)
            langs=header.select_one("#languages")
            if langs:
                nav=tag(soup,"nav",**{"aria-label":loc["languages"],"class":"language-navigation"})
                langs.wrap(nav)
                for li in langs.find_all("li"):
                    dest={"tab_english":"en","tab_espanol":"es","tab_portugues":"pt"}.get(li.get("id"))
                    link=li.find("a")
                    if dest and link:
                        link.string=LANG[dest]["name"]
                        link["lang"]=LANG[dest]["lang"];link["hreflang"]=LANG[dest]["lang"]
                        link["href"]=(page.name if dest==key else "../"+dest+"/"+page.name)
                        if dest==key:link["aria-current"]="page"
        old=soup.find(id="archive-notice")
        if old: old.decompose()
        banner=tag(soup,"aside",id="archive-notice")
        banner.append(tag(soup,"strong",loc["notice"]+": "))
        banner.append(NavigableString(loc["archive"]+" "))
        banner.append(NavigableString(loc["credit"]+" "))
        banner.append(tag(soup,"a","@lucasvhol",href="https://github.com/lucasvhol"))
        soup.body.insert(0,banner)
        bottom=soup.find(id="bottomNav")
        if bottom:
            bottom.name="nav";bottom["aria-label"]=loc["navigation"]
            for ident,label in (("home","home"),("topicList","topics"),("previous","previous"),("next","next")):
                link=bottom.select_one("#"+ident+" a")
                if link:link.string=loc[label]
        for el in soup.find_all(id="sectionTitle_line"):
            del el["id"];el["class"]=list(el.get("class",[]))+["sectionTitle_line"]
            if el.name=="div": el.name="span"
        if main:
            first=main.find(["h1","h2"])
            if first:
                first.name="h1";first["class"]=list(first.get("class",[]))+["page-title"]
            else:
                main.insert(0,tag(soup,"h1",loc["title"],**{"class":"page-title"}))
        if page.name=="Comments.html":
            # Preserve recovered comments and original introductory text; clearly
            # mark historical service descriptions rather than silently rewriting them.
            intro=soup.find(id="CommentsContact")
            if intro:
                intro.insert(1,notice(soup,loc["historical"]))
            for ident in ("commentDescHeader","paginationArticle","paginationWrapper","aFormDescArt","ContactForm"):
                el=soup.find(id=ident)
                if el:el.decompose()
            for el in soup.select(".pagination,.commentBtn,.modal"):
                el.decompose()
            comments=soup.find(id="Comments")
            box=tag(soup,"section",**{"class":"archive-panel","aria-label":loc["comments"]})
            box.append(tag(soup,"h2",loc["comments"]))
            box.append(notice(soup,loc["unavailable"]+" "+loc["partial"]))
            if intro: intro.insert_after(box)
            elif main:main.insert(0,box)
            if comments and comments.select(".comment"):
                for h in comments.find_all(["h2","h3","h4"],recursive=False):
                    h.decompose()
                label=tag(soup,"label",loc["search"],**{"for":"archive-comment-filter"})
                box.append(label)
                box.append(tag(soup,"input",id="archive-comment-filter",type="search",autocomplete="off",**{"aria-controls":"Comments"}))
                box.append(tag(soup,"p","",id="archive-comment-status",role="status",**{"data-empty":loc["noresults"]}))
        if page.name=="YouAreNotAlone.html":
            chart=soup.find(id="srTW")
            if chart:
                entries=[]
                for text in chart.select(".mnT"):
                    card=text.find_parent(class_="inT")
                    if not card:continue
                    date=card.find("time");country=card.select_one(".icnt");device=card.select_one(".idt")
                    entries.append((text.get_text(" ",strip=True),date.get("datetime","") if date else "",country.get_text(" ",strip=True) if country else "",device.get_text(" ",strip=True) if device else ""))
                chart.clear();chart["class"]=["archive-panel"]
                chart.append(notice(soup,loc["snapshot"]))
                grid=tag(soup,"ul",**{"class":"historical-searches"})
                for phrase,date,country,device in entries:
                    item=tag(soup,"li")
                    item.append(tag(soup,"p",phrase,**{"class":"historical-query"}))
                    details=tag(soup,"p",**{"class":"historical-details"})
                    details.append(NavigableString(" · ".join(filter(None,[country,device]))))
                    if date:
                        details.append(NavigableString(" · "))
                        details.append(tag(soup,"time",date[:10],datetime=date))
                    item.append(details);grid.append(item)
                chart.append(grid)
                REPORT.append((str(page.relative_to(ROOT)),str(len(entries)),"historical search entries preserved"))
            for el in soup.select(".aboutJump"):
                el["href"]="#notAloneAbout"
            about=soup.find(id="notAloneAbout")
            if about:about.insert(0,notice(soup,loc["historical"]))
            top=soup.find(id="notAlone")
            if top:top.insert(1,notice(soup,loc["snapshot"]))
    # Remove dead bot traps, fix links and improve image metadata.
    for el in list(soup.find_all("a")):
        if el.parent is None:continue
        if "pleasedontopenthispage" in el.get("href",""):
            el.decompose();continue
        if not el.get("href"):
            el.name="span"
        if el.get("target")=="_blank":
            el["rel"]=sorted(set(el.get("rel",[])+["noopener","noreferrer"]))
    for el in list(soup.find_all(["a","img","link"])):
        if el.parent is None:continue
        attr="src" if el.name=="img" else "href"
        clean_link(page,soup,el,attr,loc)
    for el in soup.find_all("img"):
        if not el.has_attr("alt"):el["alt"]=""
        target=resolve_local(page,el.get("src",""))
        if target and target.is_file():
            try:
                with Image.open(target) as im:el["width"],el["height"]=map(str,im.size)
            except OSError:pass
        el["decoding"]="async"
        if not el.find_parent(id="Logo"):el["loading"]="lazy"
    # Ensure duplicate IDs cannot undermine anchors or CSS selectors.
    seen=set()
    for el in soup.find_all(id=True):
        ident=el["id"]
        if ident in seen:del el["id"]
        else:seen.add(ident)
    # Add stable landmarks and metadata.
    skip=tag(soup,"a",loc["skip"],href="#main-content",**{"class":"skip-link"})
    if soup.find(id="main-content"):soup.body.insert(0,skip)
    soup.head.insert(0,tag(soup,"meta",charset="utf-8"))
    for el in soup.find_all("meta",attrs={"name":"viewport"}):el.decompose()
    soup.head.append(tag(soup,"meta",name="viewport",content="width=device-width, initial-scale=1"))
    soup.head.append(tag(soup,"meta",id="archive-restoration-v2",name="generator",content="Static archive restoration"))
    for el in soup.head.find_all("link",rel=["canonical","alternate","icon","shortcut icon"]):
        el.decompose()
    soup.head.append(tag(soup,"link",rel="canonical",href=href_for(page)))
    soup.head.append(tag(soup,"link",rel="icon",href=prefix+"images/favicon.svg",type="image/svg+xml"))
    for language, labels in LANG.items():
        other=ROOT/language/("index.html" if is_root else page.name)
        if other.is_file():soup.head.append(tag(soup,"link",rel="alternate",hreflang=labels["lang"],href=href_for(other)))
    default=ROOT/"index.html" if is_root else ROOT/"en"/page.name
    soup.head.append(tag(soup,"link",rel="alternate",hreflang="x-default",href=href_for(default)))
    heading=soup.find("h1")
    title=heading.get_text(" ",strip=True) if heading else loc["title"]
    if soup.title:soup.title.string=title if loc["title"].lower() in title.lower() else title+" | "+loc["title"]
    else:soup.head.append(tag(soup,"title",title))
    desc=soup.find("meta",attrs={"name":"description"})
    if not desc or not desc.get("content") or key!="en":
        first=soup.select_one("main article p:not(.archive-message), main .description")
        summary=" ".join(first.get_text(" ",strip=True).split())[:155] if first else loc["archive"]
        set_meta(soup,"description",summary)
    else:
        set_meta(soup,"description",desc["content"])
    set_meta(soup,"og:title",soup.title.get_text(),"property")
    set_meta(soup,"og:description",soup.head.find("meta",attrs={"name":"description"})["content"],"property")
    set_meta(soup,"og:url",href_for(page),"property")
    set_meta(soup,"og:image",BASE+"images/t_f1.jpg","property")
    set_meta(soup,"og:type","website" if page.name in ("index.html","Topics.html") else "article","property")
    set_meta(soup,"referrer","no-referrer")
    schema={"@context":"https://schema.org","@type":"WebSite" if page.name=="index.html" else "Article" if page.name!="Topics.html" else "CollectionPage","name":title,"url":href_for(page),"inLanguage":loc["lang"],"description":soup.head.find("meta",attrs={"name":"description"})["content"]}
    schema_el=tag(soup,"script",type="application/ld+json");schema_el.string=json.dumps(schema,ensure_ascii=False).replace("<","\\u003c");soup.head.append(schema_el)
    if soup.find(id="archive-comment-filter"):
        soup.body.append(tag(soup,"script",src=prefix+"js/archive.js",defer=""))
    # html5lib repairs malformed source tags and parser nesting; no prettify
    # because adding spaces inside inline drop caps can change original words.
    out=str(soup)
    if not out.lower().startswith("<!doctype html>"):out="<!DOCTYPE html>\n"+out
    page.write_text(out+"\n",encoding="utf-8")

def main():
    # Preserve the primary legacy stylesheet, normalize selectors and eliminate
    # the obsolete focus suppression. The new shared layer handles layout.
    style=ROOT/"css"/"BURecov_style.css"
    css=style.read_text(encoding="utf-8-sig")
    css=css.replace("#sectionTitle_line",".sectionTitle_line").replace("a {outline: 0;}","")
    css=re.sub(r"background-color:\s*(?:#none|none)\s*;", "background-color: transparent;", css)
    css=re.sub(r"(?<=:)\s*all\s+(?=[0-9.]+s)", " background-color ", css)
    style.write_text(css,encoding="utf-8")
    for p in PAGES:restore(p)
    # Keep fresh restorations consistent with the committed visual refinement.
    from refine import update as refine_page
    for p in PAGES:refine_page(p)
    # Historical source remains available in Git history; remove dead runtime
    # assets only after every restored page has ceased to reference them.
    all_html="\n".join(p.read_text(encoding="utf-8") for p in PAGES)
    for rel in ("assets/BURecov_style.css","assets/Braizas.js","js/Braizas.js","js/ruffle.js","js/wombat.js","js/bundle-playback.js","js/fg_captcha_validator.js","js/gen_validatorv31.js","js/typ.min.js","js/tm.min.js","js/athena.js","css/banner-styles.css","css/iconochive.css","images/show-captcha.php","assets/pixel.gif"):
        path=ROOT/rel
        if path.is_file() and rel not in all_html and (path.name not in all_html or rel=="assets/BURecov_style.css"):
            path.unlink()

    ns="http://www.sitemaps.org/schemas/sitemap/0.9"
    ET.register_namespace("",ns)
    sm=ET.Element("{"+ns+"}urlset")
    for p in PAGES:
        u=ET.SubElement(sm,"{"+ns+"}url");ET.SubElement(u,"{"+ns+"}loc").text=href_for(p)
    ET.ElementTree(sm).write(ROOT/"sitemap.xml",encoding="utf-8",xml_declaration=True)
    (ROOT/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: "+BASE+"sitemap.xml\n",encoding="utf-8")
    if REPORT:
        (ROOT/"docs").mkdir(exist_ok=True)
        (ROOT/"docs"/"restoration-report.json").write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f"Restored {len(PAGES)} HTML pages; {len(REPORT)} archival resource notes.")
if __name__=="__main__":main()
