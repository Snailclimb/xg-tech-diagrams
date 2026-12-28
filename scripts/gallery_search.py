"""Build the three public collection pages. No network access or deployment credentials."""
from html import escape
import json
import re
from urllib.parse import urlunsplit
from xml.etree import ElementTree as ET

SITE = urlunsplit(("https", "draw.javaguide.cn", "/", "", ""))
SCHEMA = urlunsplit(("https", "schema.org", "", "", ""))
MAP_NS = urlunsplit(("http", "www" + ".sitemaps.org", "/schemas/sitemap/0.9", "", ""))
IMAGE_NS = urlunsplit(("http", "www" + ".google.com", "/schemas/sitemap-image/1.1", "", ""))
PAGES = {
    "all": ("", "技术配图风格库", "AI 插图与技术文章配图",
            "按架构设计、流程和原理讲解挑选 AI 插图风格。同一道缓存读取或工具调用流程可以对比多种画法，预览正文效果，复制配图提示词。"),
    "svg": ("svg.html", "SVG 技术图", "可编辑的架构图与原理图",
            "浏览分库分表、布隆过滤器、Redis 发布订阅和缓存读取等技术图解。按图中关键词检索，预览并下载可编辑的 SVG 源文件。"),
    "drawio": ("drawio.html", "draw.io 图表", "流程图、时序图与系统架构图模板",
               "通过订单生命周期、支付重试和 AgentInvest 架构等案例学习绘图。下载可编辑的 draw.io 源文件，查看流程图、时序图、状态图和 ER 图。"),
}


def verification(config, emit):
    if config is None:
        return ""
    values = json.loads(config.read_text(encoding="utf-8"))
    tags = []
    for field, name, pattern in (("google", "google-site-verification", r"[\w-]{20,128}"),
                                 ("bing", "msvalidate.01", r"[a-fA-F0-9]{32}")):
        value = values[field]
        if not re.fullmatch(pattern, value, re.ASCII):
            raise ValueError(f"Invalid {field} verification")
        tags.append(f'<meta name="{name}" content="{value}">')
    key = values["indexnow"]
    if not re.fullmatch("[a-f0-9]{48}", key):
        raise ValueError("Invalid IndexNow key")
    emit(key + ".txt", key.encode("ascii"))
    return "\n".join(tags)


def web_pages(data, emit, config):
    proof = verification(config, emit)
    libraries = data["libraries"]
    libraries["pages"] = {}
    sitemap = ET.Element("urlset", {"xmlns": MAP_NS, "xmlns:image": IMAGE_NS})
    navigation = " · ".join(f'<a href="{path or "./"}">{label}</a>'
                            for path, label, *_ in PAGES.values())
    pages = []
    for kind, (path, label, subtitle, description) in PAGES.items():
        url = SITE + path
        title = f"{label} · {subtitle} | XG Tech Diagrams"
        libraries["pages"][kind] = {"href": path or "./", "title": title}
        node = ET.SubElement(sitemap, "url")
        ET.SubElement(node, "loc").text = url
        items = libraries[kind] if kind != "all" else [
            dict(pic, title=style["name"] + " · " + pic["title"],
                 caption=pic.get("brief") or style["brief"], download=pic["original"])
            for style in data["styles"] for pic in style["images"]
        ]
        # Real links and previews are usable without JS. The interactive grid replaces them.
        cards = [f'<nav aria-label="图集目录" style="grid-column:1/-1">{navigation}<p>{description}</p></nav>']
        images = []
        for item in items:
            src = SITE + item.get("original", item["src"])
            image = ET.SubElement(node, "image:image")
            ET.SubElement(image, "image:loc").text = src
            images.append({"@type": "ImageObject", "name": item["title"], "contentUrl": src,
                           "caption": item["caption"]})
            cards.append(
                f'<article class="card"><div class="art"><a class="view" href="{escape(item["src"])}">'
                f'<img loading="lazy" src="{escape(item.get("thumb", item["src"]))}" '
                f'width="{item["width"]}" height="{item["height"]}" alt="{escape(item["alt"])}"></a></div>'
                f'<div class="info"><h2><a href="{escape(item["download"])}">{escape(item["title"])}</a></h2>'
                f'<p>{escape(item["caption"])}</p></div></article>'
            )
        graph = [{"@type": "ImageGallery", "url": url, "name": label,
                  "inLanguage": "zh-CN", "description": description, "image": images}]
        if not path:
            graph.append({"@type": "WebSite", "url": SITE, "name": label, "alternateName": "XG Tech Diagrams"})
        schema = json.dumps({"@context": SCHEMA, "@graph": graph}, ensure_ascii=False,
                            separators=(",", ":")).replace("<", r"\u003c")
        meta = [
            f'<title>{title}</title>', f'<meta name="description" content="{description}">',
            f'<link rel="canonical" href="{url}">', '<link rel="sitemap" href="sitemap.xml">',
            '<meta name="robots" content="max-image-preview:large">',
            '<meta property="og:type" content="website">',
            f'<meta property="og:url" content="{url}">', f'<meta property="og:title" content="{title}">',
            f'<meta property="og:description" content="{description}">',
            f'<script type="application/ld+json">{schema}</script>',
        ]
        if items:
            meta.append(f'<meta property="og:image" content="{SITE + items[0]["src"]}">')
        if not path and proof:
            meta.append(proof)
        pages.append((path or "index.html", dict(meta="\n".join(meta), heading=label, cards="".join(cards))))
    emit("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n".encode())
    emit("sitemap.xml", ET.tostring(sitemap, encoding="utf-8", xml_declaration=True))
    return pages
