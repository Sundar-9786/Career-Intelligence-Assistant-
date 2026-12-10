import pymupdf

from app.services.document_parser import (
    extract_pdf_links,
    insert_links_into_markdown,
    render_pdf_pages_as_data_urls,
)


def test_insert_links_inline_and_fallback():
    md = "**LinkedIn GitHub Portfolio**\n\nSome content"
    links = [
        ("LinkedIn", "https://linkedin.com/in/demo"),
        ("GitHub", "https://github.com/demo"),
        ("HiddenBadge", "https://example.com/cert"),
    ]

    result = insert_links_into_markdown(md, links)

    assert "[LinkedIn](https://linkedin.com/in/demo)" in result
    assert "[GitHub](https://github.com/demo)" in result
    assert "### Extracted Hyperlinks" in result
    assert "- [HiddenBadge](https://example.com/cert)" in result


def test_insert_links_avoids_double_wrapping():
    md = "Check [GitHub](https://github.com/demo) here."
    links = [("GitHub", "https://github.com/demo")]

    result = insert_links_into_markdown(md, links)

    assert result == md


def test_extract_pdf_links_and_render_pngs(tmp_path):
    pdf_path = tmp_path / "sample.pdf"
    doc = pymupdf.open()
    for page_idx in range(4):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {page_idx + 1} - GitHub")
        if page_idx == 0:
            page.insert_link(
                {
                    "kind": pymupdf.LINK_URI,
                    "from": pymupdf.Rect(70, 60, 200, 85),
                    "uri": "https://github.com/example-user",
                }
            )
    doc.save(pdf_path)
    doc.close()

    links = extract_pdf_links(pdf_path)
    assert len(links) == 1
    assert links[0][1] == "https://github.com/example-user"

    urls = render_pdf_pages_as_data_urls(pdf_path, dpi=100, max_pages=3)
    assert len(urls) == 3
    assert all(u.startswith("data:image/png;base64,") for u in urls)
