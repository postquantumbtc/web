"""Render the blog index, article pages and downloadable JSON-LD."""
import json
from datetime import datetime
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urljoin, urlsplit

from layout.sync import SITES, site_layout

BLOG_DIR = Path(__file__).resolve().parent


def render_post(post, template, header, footer):
    post_url = post["url"]
    post_path = urlsplit(post_url).path
    data_path = post_path.rstrip("/") + ".jsonld"
    headline = escape(post["headline"])
    description = escape(post["description"])
    published = datetime.fromisoformat(post["datePublished"])
    byline = (
        f'<p class="blog-meta">{escape(post["author"]["name"])} · '
        f'<time datetime="{escape(post["datePublished"])}">'
        f'{published:%B} {published.day}, {published.year}</time></p>'
    )

    entry = f"""      <article class="blog-entry">
        {byline}
        <h2><a href="{escape(post_path)}">{headline}</a></h2>
        <p>{description}</p>
      </article>"""

    sections = []
    body = [post["description"]]
    for part in post["hasPart"]:
        body.extend([part["name"], part["text"]])
        paragraphs = "\n".join(f"<p>{escape(p)}</p>" for p in part["text"].split("\n\n"))
        sources = " · ".join(
            f'<a href="{escape(source["url"])}">{escape(source["name"])}</a>' for source in part["citation"]
        )
        sections.append(f'<section><h2>{escape(part["name"])}</h2>\n{paragraphs}\n'
                        f'<p class="blog-sources">{sources}</p></section>')
    post["mainEntityOfPage"] = {"@type": "WebPage", "@id": post_url}
    post["articleBody"] = "\n\n".join(body)
    jsonld = json.dumps(post, ensure_ascii=False, indent=2)
    metadata = (f'<link rel="alternate" type="application/ld+json" href="{escape(data_path)}">\n'
                '<script type="application/ld+json">' + jsonld.replace("<", "\\u003c") + "</script>")
    article = f"""      <a class="blog-back" href="/blog/">All articles</a>
      <article>
        <h1>{headline}</h1>
        {byline}
        <p class="blog-lead">{description}</p>
        {"".join(sections)}
      </article>"""
    article_page = template.substitute(
        title=f"{headline} — QBitcoin", description=description, canonical=escape(post_url),
        metadata=metadata, header=header, footer=footer, content=article,
    )
    return entry, {
        post_path: (article_page, "text/html"),
        data_path: (jsonld, "application/ld+json"),
    }


def blog_documents():
    template = Template((BLOG_DIR / "page.html").read_text(encoding="utf-8"))
    header, footer = site_layout("web", home_page=False)
    posts = [json.loads(path.read_text(encoding="utf-8")) for path in BLOG_DIR.glob("*.jsonld")]
    posts.sort(key=lambda post: datetime.fromisoformat(post["datePublished"]), reverse=True)

    entries = []
    articles = {}
    for post in posts:
        entry, pages = render_post(post, template, header, footer)
        entries.append(entry)
        articles.update(pages)

    blog_index = template.substitute(
        title="Blog — QBitcoin", description="Articles from QBitcoin on mining, post-quantum signatures and QBIT.",
        canonical=escape(urljoin(SITES["web"][2], "/blog/")), metadata="", header=header, footer=footer,
        content="\n".join(["      <h1>Blog</h1>", *entries]),
    )
    return {"/blog/": (blog_index, "text/html"), **articles}
