
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph
from fastapi import HTTPException
from pypdf import PdfReader


def extract_document(file_path: Path) -> dict:
    extension = file_path.suffix.lower()

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Document not found.")

    pages = []

    try:
        if extension == ".pdf":
            reader = PdfReader(str(file_path))

            if reader.is_encrypted:
                raise HTTPException(
                    status_code=400,
                    detail="Encrypted PDFs are not supported yet.",
                )

            for page_number, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()

                pages.append({
                    "page_number": page_number,
                    "text": text,
                })

        elif extension == ".docx":
            document = Document(str(file_path))

            parts = []
            for block in document.iter_inner_content():
                if isinstance(block, Paragraph):
                    text = block.text.strip()
                    if text:
                        style = block.style.name if block.style else ""
                        prefix = "# " if style.startswith("Heading") else "- " if style.startswith("List") else ""
                        parts.append(prefix + text)
                else:
                    for row in block.rows:
                        parts.append(" | ".join(cell.text.strip().replace("\n", " ") for cell in row.cells))

            pages.append({
                "page_number": None,
                "text": "\n".join(parts),
            })

        elif extension == ".txt":
            text = file_path.read_text(
                encoding="utf-8",
                errors="replace",
            ).strip()

            pages.append({
                "page_number": 1,
                "text": text,
            })

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document format.",
            )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from this document.",
        ) from exc

    total_characters = sum(len(page["text"]) for page in pages)

    return {
        "filename": file_path.name,
        "page_count": len(pages),
        "total_characters": total_characters,
        "pages": pages,
    }
