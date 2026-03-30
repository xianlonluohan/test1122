import os
import re
from markdown import markdown
from pymdownx import superfences
from pymdownx.emoji import gemoji, to_alt
from weasyprint import HTML
from bs4 import BeautifulSoup
from unidecode import unidecode


def slugify(text, separator="-"):
    text = unidecode(text).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", separator, text)
    return text.strip(separator)


def preprocess_font_tags(text):
    pattern = r'<font\s+color=(["\']?)([^"\'>\s]+)\1[^>]*>(.*?)</font>'

    def replacer(match):
        color = match.group(2)
        content = match.group(3)
        return f'<span style="color: {color};">{content}</span>'

    return re.sub(pattern, replacer, text, flags=re.IGNORECASE | re.DOTALL)


def get_video_preview_url(link_url):
    """
    从视频链接 URL 中提取视频 ID 并返回可用的预览图 URL。
    支持 YouTube 和 Bilibili（Bilibili 返回占位图）。
    """
    # YouTube
    yt_match = re.search(
        r"(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})", link_url
    )
    if yt_match:
        video_id = yt_match.group(1)
        return f"https://img.youtube.com/vi/{video_id}/0.jpg"
    # Bilibili
    bv_match = re.search(r"BV\w+", link_url)
    if bv_match:
        return 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"%3E%3Crect width="100" height="100" fill="%23ddd"/%3E%3Ctext x="50" y="50" text-anchor="middle" dy=".3em" fill="%23999"%3EB站视频%3C/text%3E%3C/svg%3E'
    return None


def markdown2pdf(input, output="test.pdf", encoding="utf-8", savehtml=False):
    with open(input, encoding=encoding) as f:
        text = f.read()

    text = preprocess_font_tags(text)

    extensions = [
        "toc",
        "extra",
        "mdx_math",
        "markdown_checklist.extension",
        "pymdownx.magiclink",
        "pymdownx.caret",
        "pymdownx.superfences",
        "pymdownx.betterem",
        "pymdownx.mark",
        "pymdownx.highlight",
        "pymdownx.tasklist",
        "pymdownx.tilde",
        "pymdownx.emoji",
    ]
    extension_configs = {
        "mdx_math": {"enable_dollar_delimiter": True},
        "pymdownx.superfences": {
            "custom_fences": [
                {
                    "name": "mermaid",
                    "class": "mermaid",
                    "format": superfences.fence_div_format,
                }
            ]
        },
        "pymdownx.highlight": {
            "linenums": False,
            "noclasses": True,
        },
        "pymdownx.tasklist": {"clickable_checkbox": True},
        "pymdownx.emoji": {
            "emoji_index": gemoji,
            "emoji_generator": to_alt,
        },
        "toc": {
            "slugify": slugify,
            "permalink": "",
        },
    }

    html_body = markdown(
        text,
        output_format="html",
        extensions=extensions,
        extension_configs=extension_configs,
    )

    soup = BeautifulSoup(html_body, "html.parser")

    # 为没有 id 的标题添加 id
    for header in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if not header.get("id"):
            header_id = slugify(header.get_text())
            header["id"] = header_id

    # 修复手动目录链接
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("#") and len(href) > 1:
            target = href[1:]
            if not soup.find(id=target):
                slug_target = slugify(target)
                if soup.find(id=slug_target):
                    a["href"] = f"#{slug_target}"

    # 图片尺寸转换
    for img in soup.find_all("img"):
        style_parts = []
        if img.get("width"):
            style_parts.append(f"width: {img['width']}px;")
            del img["width"]
        if img.get("height"):
            style_parts.append(f"height: {img['height']}px;")
            del img["height"]
        if style_parts:
            existing_style = img.get("style", "")
            img["style"] = existing_style + " " + " ".join(style_parts)

    # 任务列表复选框
    for checkbox in soup.find_all("input", attrs={"type": "checkbox"}):
        if checkbox.get("checked") is not None:
            checkbox["checked"] = "checked"

    # 处理 <iframe> 标签：转换为 <a><img></a>，并尝试生成预览图
    for iframe in soup.find_all("iframe"):
        src = iframe.get("src")
        if src:
            preview_url = get_video_preview_url(src)
            if not preview_url:
                preview_url = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"%3E%3Crect width="100" height="100" fill="%23ddd"/%3E%3Ctext x="50" y="50" text-anchor="middle" dy=".3em" fill="%23999"%3E视频%3C/text%3E%3C/svg%3E'
            a = soup.new_tag("a", href=src)
            img = soup.new_tag("img", src=preview_url, alt="视频预览")
            a.append(img)
            iframe.replace_with(a)
        else:
            iframe.decompose()

    html_body = str(soup)

    # 读取 CSS 内容并内嵌
    css_path = os.path.join(os.path.dirname(__file__), "markdown.css")
    with open(css_path, encoding="utf-8") as f:
        css_content = f.read()

    title = ".".join(os.path.basename(input).split(".")[:-1])

    extra_style = """
        body, .markdown-body {
            font-family: "Arial", "Helvetica", "DejaVu Sans", sans-serif;
        }
        strong, b {
            font-weight: bold !important;
        }
        em, i {
            font-style: italic !important;
        }
        .markdown-body img {
            max-width: 100%;
            height: auto;
        }
        a img {
            border: none;
            display: inline-block;
        }
        .markdown-body blockquote {
            border-left-color: #0366d6 !important;
        }
        @page {
            margin: 2cm;
        }
        @media print {
            body {
                margin: 0;
                padding: 0;
            }
            a {
                text-decoration: none;
                color: #0366d6;
            }
        }
    """

    full_html = f"""<!DOCTYPE html>
<head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        {css_content}
        {extra_style}
    </style>
</head>
<body>
    <article class="markdown-body">
        {html_body}
    </article>
</body>
</html>"""

    if savehtml:
        html_path = input.replace(".md", ".html")
        with open(html_path, "w", encoding=encoding) as f:
            f.write(full_html)
        print(f"中间 HTML 已保存: {html_path}")

    try:
        base_url = os.path.dirname(os.path.abspath(input))
        HTML(string=full_html, base_url=base_url).write_pdf(output)
        print(f"PDF 生成成功: {output}")
    except Exception as e:
        print(f"PDF 生成失败: {e}")
        raise


if __name__ == "__main__":
    markdown2pdf("example.md", "test_markdown2_3_fixed.pdf", savehtml=True)
    print("完成")
