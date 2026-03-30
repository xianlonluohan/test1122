import os
from pathlib import Path
from md2pdf.core import md2pdf

# # 设置 WeasyPrint DLL 目录（根据你的 MSYS2 实际安装路径）
# os.environ["WEASYPRINT_DLL_DIRECTORIES"] = r"C:\msys64\mingw64\bin"

# 显式以 UTF-8 编码读取 Markdown 文件内容
md_file = Path("AI小智和MD40驱动板结合\example.md")
with open(md_file, "r", encoding="utf-8") as f:
    markdown_content = f.read()

# 使用 raw 参数传入内容，md 参数设为 None
md2pdf(
    pdf=Path("md2pdf/test_md2pdf.pdf"),
    raw=markdown_content,  # 直接传递字符串
    md=None,  # 不使用文件路径
    css=None,
    base_url=None,
)
print("PDF 已成功生成！")
