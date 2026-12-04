"""Ingest supported data documents into the persistent Chroma collection."""
from backend.injest.chunker import chunk_documents
from backend.injest.loader import load_documents
from backend.injest.vector_store import add_chunks


def main() -> None:
    documents = load_documents()
    print(f"Loaded {len(documents)} documents")

    total_chunks = 0
    for document in documents:
        chunks = chunk_documents(document)
        if chunks:
            add_chunks(chunks)
        total_chunks += len(chunks)
        print(f"{document['path']}: {len(chunks)} chunks")

    print(f"Finished: {total_chunks} chunks upserted into Chroma")


if __name__ == "__main__":
    main()
