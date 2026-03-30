import os
from pathlib import Path
from md2pdf.core import md2pdf
import markdown
from pymdownx import superfences, emoji

# 文件路径
md_file = Path("example.md")
pdf_file = Path("test_md2pdf_full.pdf")
css_file = Path("github-markdown.css")  # 确保已删除 :has()

with open(md_file, "r", encoding="utf-8") as f:
    markdown_content = f.read()

# 使用 pymdown-extensions 的扩展列表
extras = [
    "tables",
    "fenced_code",
    "codehilite",
    "nl2br",
    "sane_lists",
    "attr_list",
    "footnotes",
    "def_list",
    "del_ins",
    "abbr",
    "meta",
    "headerid",
    # 以下为 pymdown 扩展
    "pymdownx.tasklist",  # 任务列表
    "pymdownx.emoji",  # Emoji 简码
    "pymdownx.magiclink",  # 自动链接
    "pymdownx.caret",  # ^^上标^^
    "pymdownx.mark",  # ==高亮==
    "pymdownx.tilde",  # ~~删除线~~ 和 ~下标~
    "pymdownx.superfences",  # 围栏代码块（增强）
]

# 扩展配置
extras_config = {
    "codehilite": {
        "css_class": "codehilite",
        "linenums": False,
    },
    "headerid": {
        "level": 2,
        "forceid": True,
    },
    "pymdownx.tasklist": {
        "clickable_checkbox": False,  # PDF 中不可点击
    },
    "pymdownx.emoji": {
        "emoji_index": emoji.gemoji,  # 使用 GitHub 风格
        "emoji_generator": emoji.to_alt,
    },
    "pymdownx.superfences": {
        "custom_fences": [
            {
                "name": "mermaid",
                "class": "mermaid",
                "format": superfences.fence_div_format,
            }
        ]
    },
}

# 注意：md2pdf 内部会调用 markdown.Markdown，但需要传入 extensions 参数。
# 如果 md2pdf 不支持 pymdown 扩展，可改为直接生成 HTML 再用 weasyprint，但为简化，先尝试。
# 这里我们假设 md2pdf 支持传入这些扩展名称（实际它传递给了 Python-Markdown，而 pymdown 是兼容的）。
try:
    md2pdf(
        pdf=pdf_file,
        raw=markdown_content,
        css=css_file,
        base_url=md_file.parent,
        extras=extras,
        extras_config=extras_config,
    )
    print(f"✅ 成功将 {md_file} 转换为 {pdf_file}")
except Exception as e:
    print(f"❌ 转换失败: {e}")
