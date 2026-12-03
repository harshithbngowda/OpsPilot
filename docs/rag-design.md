# OpsPilot RAG System Design

## How Text Becomes Embeddings & Semantic Search Works

1. **Chunking**: Technical runbooks (`.md`, `.txt`) are split into overlapping text chunks (`chunk_size=800`, `chunk_overlap=120`) while preserving Markdown section headings (`section_title`).
2. **Local Embeddings**: Each chunk is sent to local Ollama (`nomic-embed-text` at `127.0.0.1:11434/api/embed`), which converts text into a **768-dimensional** floating-point vector representing its semantic meaning.
3. **Vector Storage**: Vectors are stored in PostgreSQL `document_chunks.embedding` (`pgvector` `Vector(768)`), linked to `documents`.
4. **Semantic Retrieval**: When a user or AI agent searches for runbooks, the query is embedded with `nomic-embed-text`, and PostgreSQL computes cosine similarity (`1 - cosine_distance`) to rank and filter relevant passages.

```mermaid
flowchart LR
    DOC[Markdown / TXT Runbooks] --> CHUNK[Heading-Aware Chunker]
    CHUNK --> EMB[Ollama nomic-embed-text<br/>768-d Vectors]
    EMB --> PG[(PostgreSQL + pgvector<br/>documents & document_chunks)]
    Q[User / AI Query] --> EMB
    PG -->|Top-K Cosine Similarity| SR[search_runbooks Tool]
    SR -->|"<tool_output untrusted_data='true'>"| LLM[Qwen 2.5 3B + Citations]
```
