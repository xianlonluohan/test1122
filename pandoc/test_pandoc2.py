import os
import re
import pypandoc
import emoji  # 安装：pip install emoji
from bs4 import BeautifulSoup
from weasyprint import HTML
from unidecode import unidecode


# ---------------------------
# 辅助函数
# ---------------------------
def slugify(text, separator="-"):
    """将文本转换为适合作为 HTML id 的 slug"""
    text = unidecode(text).lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", separator, text)
    return text.strip(separator)


def convert_emoji_shortcodes(text):
    """将 :emoji: 短码转换为 Unicode 表情"""
    return emoji.emojize(text, language="alias")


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


def postprocess_html(html_body, base_dir):
    """对 Pandoc 生成的 HTML 进行后处理，修复各种兼容性问题"""
    # 1. 转换 :emoji: 短码（先处理，因为可能出现在文本中）
    html_body = convert_emoji_shortcodes(html_body)

    soup = BeautifulSoup(html_body, "html.parser")

    # 2. 将 <font color="..."> 转为 <span style="color: ...">
    for font in soup.find_all("font", color=True):
        color = font["color"]
        font.name = "span"
        font["style"] = f"color: {color};"

    # 3. 为没有 id 的标题添加 slug id（便于目录跳转）
    for header in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        if not header.get("id"):
            header_id = slugify(header.get_text())
            header["id"] = header_id

    # 4. 修复手动目录链接（如 [标题](#custom-id)）
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("#") and len(href) > 1:
            target = href[1:]
            if not soup.find(id=target):
                slug_target = slugify(target)
                if soup.find(id=slug_target):
                    a["href"] = f"#{slug_target}"

    # 5. 处理图片内联宽高：将 width/height 属性转为 style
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

    # 6. 处理 iframe 视频：替换为带预览图的链接（PDF 中无法播放 iframe）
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

    # 7. 确保任务列表复选框的样式（CSS 中已处理）
    return str(soup)


# ---------------------------
# 主转换函数
# ---------------------------
def md_to_github_pdf(md_file, pdf_file, css_file="github-markdown.css", savehtml=False):
    """
    将 Markdown 文件转换为 GitHub 风格的 PDF
    """
    # 切换到 Markdown 文件所在目录，使相对路径图片生效
    md_dir = os.path.dirname(os.path.abspath(md_file))
    original_dir = os.getcwd()
    os.chdir(md_dir)

    try:
        # 第一步：使用 pandoc 将 Markdown 转为 HTML5 字符串
        # 不使用 --emoji，改为后处理转换，避免版本兼容问题
        html_output = pypandoc.convert_file(
            md_file,
            "html5",
            outputfile=None,
            extra_args=[
                "--standalone",  # 生成完整 HTML
                "--embed-resources",  # 嵌入图片等资源
                "--css",
                css_file,  # 应用自定义 CSS
                "--highlight-style",
                "pygments",  # 代码高亮（旧版参数）
                "--metadata",
                "pagetitle=Markdown to PDF",
            ],
        )

        # 第二步：后处理 HTML（包括 emoji 转换、标签修复等）
        processed_html = postprocess_html(html_output, md_dir)

        # 可选：保存中间 HTML 用于调试
        if savehtml:
            html_path = md_file.replace(".md", "_debug.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(processed_html)
            print(f"中间 HTML 已保存: {html_path}")

        # 第三步：使用 weasyprint 将 HTML 转为 PDF
        HTML(string=processed_html, base_url=md_dir).write_pdf(pdf_file)

        print(f"✅ 转换成功！PDF 已保存为：{pdf_file}")
        return True

    except Exception as e:
        print(f"❌ 转换失败：{e}")
        return False
    finally:
        os.chdir(original_dir)


if __name__ == "__main__":
    md_to_github_pdf(
        "example.md", "test_pandoc.pdf", "github-markdown.css", savehtml=True
    )
