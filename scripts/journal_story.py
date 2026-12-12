"""Render the shared layout for verified, full-length JOURNAL articles."""

from html import escape
from pathlib import Path
import re
from string import Template


TEMPLATE = Path(__file__).with_name("journal_story.html.tmpl")
SEO_BLOCK = re.compile(r"<!-- TOHESAR SEO:BEGIN -->.*?<!-- TOHESAR SEO:END -->\n?", re.S)
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")


def link(url, label):
    return f'<a href="{escape(url, quote=True)}" rel="noopener noreferrer">{escape(label)}</a>'


def story_date(label, value):
    return f'{label} <time datetime="{value}">{value.replace("-", ".")}</time>'


def validate_story(row, root, require, canonical_source, checked_date):
    slug = row["id"]
    announced = checked_date(row.get("announcement_date"), f"{slug}.announcement_date")
    require(announced <= checked_date(row["published_at"], f"{slug}.published_at"),
            f"{slug}: announcement follows publication")
    references = row.get("references")
    require(isinstance(references, dict) and references, f"{slug}: article needs references")
    for ref in references.values():
        require(isinstance(ref, dict) and isinstance(ref.get("label"), str) and ref["label"].strip(),
                f"{slug}: missing source label")
        canonical_source(ref.get("url"))

    sections = row.get("body_sections")
    require(isinstance(sections, list) and len(sections) >= 2, f"{slug}: incomplete article body")
    has_reporting = False
    has_analysis = False
    for section in sections:
        require(isinstance(section, dict) and section.get("kind") in {"reporting", "analysis"}
                and isinstance(section.get("heading"), str) and section["heading"].strip()
                and isinstance(section.get("text"), str) and section["text"].strip(),
                f"{slug}: incomplete article section")
        ids = section.get("sources")
        require(isinstance(ids, list) and ids and all(isinstance(ref, str) and ref in references for ref in ids),
                f"{slug}: article section needs valid references")
        has_reporting |= section["kind"] == "reporting"
        has_analysis |= section["kind"] == "analysis"
    require(has_reporting and has_analysis, f"{slug}: include reporting and an editorial observation")

    validate_visual(row, slug, root, require, canonical_source)
    for section in sections:
        if "cover_detail" in section:
            detail = section["cover_detail"]
            require(section["kind"] == "analysis" and row.get("image")
                    and isinstance(detail, dict) and "plate" not in section
                    and isinstance(detail.get("caption"), str) and detail["caption"].strip()
                    and all(type(detail.get(key)) is int and 0 <= detail[key] <= 100 for key in ("x", "y"))
                    and type(detail.get("zoom")) in (int, float) and 1 < detail["zoom"] <= 3,
                    f"{slug}: invalid editorial detail or missing local photograph")
        if "plate" in section:
            plate = section["plate"]
            require(isinstance(plate, dict) and plate.get("image"), f"{slug}: invalid section photo")
            validate_visual(plate, slug, root, require, canonical_source)


def validate_visual(row, slug, root, require, canonical_source):
    cover = row.get("story_cover")
    require(isinstance(cover, dict) and isinstance(cover.get("caption"), str) and cover["caption"].strip(),
            f"{slug}: article needs an attributed cover")
    links = cover.get("links", [])
    require(isinstance(links, list), f"{slug}: cover links must be a list")
    for detail in links:
        require(isinstance(detail, dict) and isinstance(detail.get("label"), str) and detail["label"].strip(),
                f"{slug}: missing cover link label")
        canonical_source(detail.get("url"))

    if row.get("image"):
        image = row["image"]
        prefix = f"/journal/news/{slug}/"
        require(isinstance(image, str) and image.startswith(prefix)
                and re.fullmatch(r"[a-zA-Z0-9_-]+\.(?:webp|avif|jpe?g|png)", image[len(prefix):])
                and (root / image.lstrip("/")).is_file(), f"{slug}: cover image does not exist in the article")
        require(isinstance(cover.get("alt"), str) and cover["alt"].strip()
                and isinstance(cover.get("credit"), str) and cover["credit"].strip()
                and isinstance(cover.get("licence_label"), str) and cover["licence_label"].strip()
                and isinstance(cover.get("changes", ""), str)
                and all(type(cover.get(key)) is int and cover[key] > 0 for key in ("width", "height")),
                f"{slug}: cover image needs dimensions, alt text and credit")
        canonical_source(row.get("image_source"))
        canonical_source(row.get("image_licence"))
    else:
        require(isinstance(cover.get("youtube"), str) and VIDEO_ID.fullmatch(cover["youtube"]),
                f"{slug}: supply a verified local cover or official YouTube video")


def cover_picture(row, *, lazy=False, detail_alt=None):
    """Share image dimensions and loading priorities across the archive and reader."""
    cover = row["story_cover"]
    loading = 'loading="lazy" decoding="async"' if lazy else 'fetchpriority="high"'
    if row.get("image"):
        return (f'<img src="{escape(row["image"], quote=True)}" width="{cover["width"]}" '
                f'height="{cover["height"]}" alt="{escape(detail_alt or cover["alt"], quote=True)}" {loading}>')
    video = cover["youtube"]
    return (f'<img src="https://i.ytimg.com/vi/{video}/hqdefault.jpg" width="480" height="360" '
            f'alt="{escape(cover["caption"], quote=True)}" {loading}>')


def render_cover(row, *, inset=False):
    cover = row["story_cover"]
    picture = cover_picture(row, lazy=inset)
    if row.get("image"):
        picture = f'<a class="story-print" aria-label="{escape(cover["alt"], quote=True)} · 사진 크게 보기" href="{escape(row["image"], quote=True)}">{picture}</a>'
        credits = [link(row["image_source"], cover["credit"]), link(row["image_licence"], cover["licence_label"])]
        if cover.get("changes"):
            credits.append(escape(cover["changes"]))
        note = f'<span class="story-credit">{" · ".join(credits)}</span>'
    else:
        video = cover["youtube"]
        picture = (f'<a class="story-video-link" href="https://www.youtube.com/watch?v={video}" '
                   f'rel="noopener noreferrer">{picture}<span>공식 영상 보기 ↗</span></a>')
        note = ""
    links = "".join(link(item["url"], item["label"]) for item in cover.get("links", []))
    style = "story-visual story-inset" if inset else "story-visual"
    return (f'<figure class="{style}">{picture}<figcaption><div>{escape(cover["caption"])}'
            f'{note}</div>{links}</figcaption></figure>')


def render_detail(row, detail):
    """Centre a chosen point of the original within the frame, without exposing an edge."""
    zoom = detail["zoom"]

    def origin(percent):
        coordinate = (percent * zoom - 50) / (zoom - 1)
        return max(0, min(100, coordinate))

    x, y = origin(detail["x"]), origin(detail["y"])
    cover = row["story_cover"]
    credit = link(row["image_source"], cover["credit"])
    licence = link(row["image_licence"], cover["licence_label"])
    return (
        f'<figure class="story-detail" style="--focus:{x:.2f}% {y:.2f}%;--zoom:{zoom}">'
        f'<div>{cover_picture(row, lazy=True, detail_alt=detail["caption"])}</div>'
        f'<figcaption>{escape(detail["caption"])}'
        f'<span>대표 사진 부분 확대 · {credit} · {licence}</span></figcaption></figure>'
    )


def next_story(row):
    if not row:
        return ""
    return (
        f'<a class="story-next" href="/journal/news/{escape(row["id"])}/">'
        f'<span class="next-print">{cover_picture(row, lazy=True)}</span>'
        f'<span class="next-copy"><small>이어서 읽기 <span aria-hidden="true">↗</span></small>'
        f'<strong>{escape(row["title"])}</strong></span></a>'
    )


def render_story(row, current="", *, following=None):
    sections = []
    for section in row["body_sections"]:
        supporting = [row["references"][ref] for ref in section["sources"]]
        citations = [link(ref["url"], ref["label"]) for ref in supporting]
        label = '<span class="story-perspective">저널의 시선</span>' if section["kind"] == "analysis" else ""
        detail = render_detail(row, section["cover_detail"]) if "cover_detail" in section else ""
        paragraphs = "".join(f"<p>{escape(part)}</p>" for part in section["text"].split("\n\n"))
        sections.append(
            f'<section data-kind="{section["kind"]}">{label}<h2>{escape(section["heading"])}</h2>'
            f'{detail}{paragraphs}<details class="story-sources"><summary>출처 {len(citations)}</summary>'
            f'<ul>{"".join(f"<li>{cite}</li>" for cite in citations)}</ul></details></section>'
        )
        if "plate" in section:
            sections.append(render_cover(section["plate"], inset=True))
    existing_seo = SEO_BLOCK.search(current)
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        navigation=(TEMPLATE.parents[1] / "journal/partials/reading-navigation.html").read_text(encoding="utf-8").strip(),
        slug=escape(row["id"]),
        tone=escape(row.get("topic", "design")),
        following=next_story(following),
        title=escape(row["title"]),
        brand=escape(row["manufacturer"]),
        summary=escape(row["summary"]),
        dates=f'{story_date("발표", row["announcement_date"])} · {story_date("게시", row["published_at"])}',
        cover=render_cover(row),
        sections="\n".join(sections),
        seo=existing_seo[0] if existing_seo else "",
    )
