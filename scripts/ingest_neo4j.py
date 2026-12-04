"""Ingest supported data documents and extracted facts into Neo4j only."""
import time
from pathlib import Path

from backend.graph.extractor import extract_facts
from backend.graph.writer import write_document, write_extraction
from backend.injest.chunker import chunk_documents
from backend.injest.loader import load_documents


def should_extract_to_graph(path: str) -> bool:
    return "hr" not in Path(path).parts


def infer_team(path: str) -> str:
    parts = Path(path).parts
    if any(part in parts for part in ("proposals", "pricing", "clients", "case_studies")):
        return "Pre-Sales"
    if "support" in parts:
        return "Support"
    if any(part in parts for part in ("slack", "delivery", "adr", "post_mortems")):
        return "Delivery"
    return ""


def main() -> None:
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")

    for document in documents:
        source = document["path"]
        write_document(source, {
            "title": Path(source).name,
            "type": document["type"],
            "team": infer_team(source),
        })
        print(f"{source}: Document node written")

        if not should_extract_to_graph(source):
            print("  Skipping fact extraction for HR document")
            continue

        chunks = chunk_documents(document)
        for chunk in chunks:
            facts = extract_facts(chunk["text"])
            if facts.get("confidence", 0) >= 0.5:
                write_extraction(chunk["source"], facts)
            time.sleep(1.5)

        print(f"  Processed {len(chunks)} chunks for Neo4j")


if __name__ == "__main__":
    main()
