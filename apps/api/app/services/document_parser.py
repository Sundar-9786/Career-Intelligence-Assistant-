import base64
from pathlib import Path

from langchain_pymupdf4llm import PyMuPDF4LLMLoader
import pymupdf


def extract_pdf_links(pdf_path: str | Path) -> list[tuple[str, str]]:
    """Extract unique (anchor_label, uri) hyperlinks from PDF annotations."""
    doc = pymupdf.open(str(pdf_path))
    links: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()

    try:
        for page in doc:
            for link in page.get_links():
                uri = link.get("uri")
                if not uri:
                    continue
                label = " ".join(page.get_textbox(link["from"]).split()).strip()
                if (label, uri) not in seen:
                    seen.add((label, uri))
                    links.append((label, uri))
    finally:
        doc.close()

    return links


def insert_links_into_markdown(markdown_text: str, links: list[tuple[str, str]]) -> str:
    """Insert extracted PDF hyperlinks inline into Markdown or append unmatched ones."""
    unmatched: list[str] = []

    for label, uri in links:
        if label and label in markdown_text and f"[{label}]({uri})" not in markdown_text:
            markdown_text = markdown_text.replace(label, f"[{label}]({uri})", 1)
        elif uri not in markdown_text:
            unmatched.append(f"- [{label or uri}]({uri})")

    if unmatched:
        markdown_text += "\n\n### Extracted Hyperlinks\n" + "\n".join(unmatched)

    return markdown_text


def extract_markdown_with_links(pdf_path: str | Path) -> str:
    """Parse PDF to Markdown via PyMuPDF4LLMLoader and inject annotation URLs."""
    loader = PyMuPDF4LLMLoader(file_path=str(pdf_path), mode="single")
    docs = loader.load()
    raw_md = docs[0].page_content.strip() if docs else ""
    links = extract_pdf_links(pdf_path)
    return insert_links_into_markdown(raw_md, links)


def render_pdf_pages_as_data_urls(
    pdf_path: str | Path,
    dpi: int = 200,
    max_pages: int = 3,
) -> list[str]:
    """Render up to max_pages PDF pages to PNG in memory and return base64 data URLs."""
    doc = pymupdf.open(str(pdf_path))
    data_urls: list[str] = []

    try:
        for page in list(doc)[:max_pages]:
            pix = page.get_pixmap(dpi=dpi)
            png_bytes = pix.tobytes("png")
            b64 = base64.b64encode(png_bytes).decode("utf-8")
            data_urls.append(f"data:image/png;base64,{b64}")
    finally:
        doc.close()

    return data_urls
