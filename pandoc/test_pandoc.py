import pypandoc


def md_to_pdf(md_file, pdf_file):
    try:
        output = pypandoc.convert_file(
            md_file,
            "pdf",
            outputfile=pdf_file,
            extra_args=["--pdf-engine=xelatex", "-V", 'CJKmainfont="SimSun"'],
        )
        print(f"转换成功！PDF 已保存为：{pdf_file}")
        return output
    except Exception as e:
        print(f"转换失败：{e}")
        return None


if __name__ == "__main__":
    md_to_pdf("example.md", "test_pandoc.pdf")
