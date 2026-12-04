"""Load supported document formats from data/."""
import csv
import json
from pathlib import Path


SUPPORTED_EXTENSIONS = {".csv", ".docx", ".json", ".md", ".pdf", ".txt", ".xlsx"}


def _read_document(path: Path) -> tuple[str, str]:
    extension = path.suffix.lower()

    if extension in {".md", ".txt"}:
        return extension[1:], path.read_text(encoding="utf-8")

    if extension == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list) and data and isinstance(data[0], dict) and "user" in data[0]:
            text = "\n".join(
                f"{message.get('user', 'unknown')}: {message.get('text', '')}"
                for message in data
            )
            return "slack_transcript", text
        return "json", json.dumps(data, indent=2, ensure_ascii=False)

    if extension == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as file:
            text = "\n".join(" | ".join(row) for row in csv.reader(file))
        return "csv", text

    if extension == ".pdf":
        import pymupdf

        with pymupdf.open(path) as document:
            text = "\n".join(page.get_text() for page in document)
        return "pdf", text

    if extension == ".docx":
        from docx import Document

        document = Document(path)
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
        for table in document.tables:
            parts.extend(
                " | ".join(cell.text for cell in row.cells)
                for row in table.rows
            )
        return "docx", "\n".join(parts)

    if extension == ".xlsx":
        from openpyxl import load_workbook

        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            sheets = []
            for sheet in workbook.worksheets:
                rows = [
                    " | ".join(str(value) for value in row if value is not None)
                    for row in sheet.iter_rows(values_only=True)
                ]
                sheets.append(f"Sheet: {sheet.title}\n" + "\n".join(rows))
            return "xlsx", "\n\n".join(sheets)
        finally:
            workbook.close()

    raise ValueError(f"Unsupported document format: {path}")


def load_documents(data_dir: str = "data") -> list[dict]:
    """Return supported documents as {path, type, text} records."""
    root = Path(data_dir)
    docs = []

    for path in sorted(root.rglob("*")):
        if (
            not path.is_file()
            or path.suffix.lower() not in SUPPORTED_EXTENSIONS
            or "chroma_db" in path.parts
        ):
            continue

        doc_type, text = _read_document(path)
        if text.strip():
            docs.append({
                "path": str(path),
                "type": doc_type,
                "text": text,
            })

    return docs


if __name__ == "__main__":
    docs = load_documents()
    print(f"Loaded {len(docs)} documents")
    for document in docs[:3]:
        print(f"{document['path']} ({document['type']})")
