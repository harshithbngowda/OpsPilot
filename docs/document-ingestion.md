# Document Ingestion Pipeline

## Supported Formats & Validation
- **Allowed extensions**: `.md` (`text/markdown`), `.txt` (`text/plain`).
- **Size limit**: 5 MB max per upload.
- **Security**: Filenames are sanitized against path traversal (`sanitize_filename`), UTF-8 decoding is enforced, and uploaded content is never executed.

## Idempotency & Lifecycle
1. **Upload (`POST /api/v1/documents/upload`)**: Computes SHA-256 `content_hash` of normalized text. If an `indexed` document with the same hash exists, returns `duplicate: true` without creating duplicate chunks.
2. **Re-index (`POST /api/v1/documents/{id}/reindex`)**: Atomically deletes old `document_chunks` and inserts newly chunked/embedded rows inside one PostgreSQL transaction.
3. **Delete (`DELETE /api/v1/documents/{id}`)**: Removes the `Document` row and cascades to `document_chunks`.
