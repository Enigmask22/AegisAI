"""Document Management API — CRUD + file upload for the RAG knowledge base."""

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field

from app.core.access_control import AccessContext, require_chat_access
from app.core.dependencies import get_rag_service
from app.services.rag_service import RagService

logger = logging.getLogger(__name__)
router = APIRouter()

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB


class DocumentAddRequest(BaseModel):
    source_id: str = Field(..., min_length=1)
    content: str = Field(..., min_length=10)
    access_scope: str = Field(default="internal")
    source_version: str = Field(default="v1.0.0")
    pii_masked: bool = Field(default=False)


class DocumentAddResponse(BaseModel):
    indexed: int
    source_id: str
    checksum: str


class DocumentListResponse(BaseModel):
    total: int
    documents: list[dict]


class DocumentDeleteResponse(BaseModel):
    deleted: bool
    message: str


class DocumentUploadResponse(BaseModel):
    source_id: str
    filename: str
    extracted_chars: int
    checksum: str
    indexed: int


def _extract_text(file: UploadFile) -> str:
    filename = (file.filename or "untitled").lower()
    content_bytes = file.file.read()

    if filename.endswith(".txt") or filename.endswith(".md"):
        return content_bytes.decode("utf-8", errors="replace")

    if filename.endswith(".json"):
        import json
        return json.dumps(json.loads(content_bytes), ensure_ascii=False, indent=2)

    if filename.endswith(".pdf"):
        try:
            import io
            from PyPDF2 import PdfReader
            reader = PdfReader(io.BytesIO(content_bytes))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError:
            return f"[PDF] {filename} — install PyPDF2 for text extraction. Raw size: {len(content_bytes)} bytes."

    if filename.endswith(".csv"):
        return content_bytes.decode("utf-8", errors="replace")

    return content_bytes.decode("utf-8", errors="replace")


@router.post("/documents/upload", response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile = File(...),
    access_scope: str = Form(default="internal"),
    source_version: str = Form(default="v1.0.0"),
    pii_masked: bool = Form(default=False),
    rag_service: RagService = Depends(get_rag_service),
    access_context: AccessContext = Depends(require_chat_access),
) -> DocumentUploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    content_bytes = file.file.read()
    if len(content_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File too large. Max {MAX_UPLOAD_BYTES // 1024 // 1024} MB.")

    file.file.seek(0)
    text = _extract_text(file)
    if len(text.strip()) < 10:
        raise HTTPException(status_code=400, detail="Extracted text too short (< 10 chars). Cannot index.")

    from ai.rag.chunking.chunker import chunk_text
    from ai.rag.retriever.embedding_retriever import KnowledgeDocument

    stem = Path(file.filename).stem
    base_id = stem.replace(" ", "_").replace("/", "_")[:64]

    # Chunk long documents for precise retrieval; short texts stay as single doc
    text_content = text.strip()
    checksum = ""
    if len(text_content) > 1000:
        chunks = chunk_text(text_content, chunk_size=800, overlap=100)
        docs = []
        for idx, chunk in enumerate(chunks):
            docs.append(KnowledgeDocument(
                source_id=f"{base_id}_chunk_{idx}",
                content=chunk,
                access_scope=access_scope,
                tenant_id=access_context.tenant_id,
                source_version=source_version,
                pii_masked=pii_masked,
            ))
        count = rag_service.index_documents(docs)
        checksum = docs[0].content_checksum if docs else ""
        logger.info("Uploaded %s → %d chunks (%d chars total, %d indexed).", file.filename, len(chunks), len(text_content), count)
    else:
        doc = KnowledgeDocument(
            source_id=base_id,
            content=text_content,
            access_scope=access_scope,
            tenant_id=access_context.tenant_id,
            source_version=source_version,
            pii_masked=pii_masked,
        )
        count = rag_service.index_document(doc)
        checksum = doc.content_checksum
        logger.info("Uploaded %s → %s (%d chars, %d indexed).", file.filename, base_id, len(text_content), count)

    return DocumentUploadResponse(
        source_id=base_id,
        filename=file.filename,
        extracted_chars=len(text_content),
        checksum=checksum,
        indexed=count,
    )


@router.post("/documents", response_model=DocumentAddResponse)
def add_document(
    payload: DocumentAddRequest,
    rag_service: RagService = Depends(get_rag_service),
    access_context: AccessContext = Depends(require_chat_access),
) -> DocumentAddResponse:
    from ai.rag.chunking.chunker import chunk_text
    from ai.rag.retriever.embedding_retriever import KnowledgeDocument

    content = payload.content.strip()
    base_id = payload.source_id.strip()
    checksum = ""

    if len(content) > 1000:
        chunks = chunk_text(content, chunk_size=800, overlap=100)
        docs = []
        for idx, chunk in enumerate(chunks):
            docs.append(KnowledgeDocument(
                source_id=f"{base_id}_chunk_{idx}",
                content=chunk,
                access_scope=payload.access_scope,
                tenant_id=access_context.tenant_id,
                source_version=payload.source_version,
                pii_masked=payload.pii_masked,
            ))
        count = rag_service.index_documents(docs)
        checksum = docs[0].content_checksum if docs else ""
    else:
        doc = KnowledgeDocument(
            source_id=base_id,
            content=content,
            access_scope=payload.access_scope,
            tenant_id=access_context.tenant_id,
            source_version=payload.source_version,
            pii_masked=payload.pii_masked,
        )
        count = rag_service.index_document(doc)
        checksum = doc.content_checksum

    logger.info("Document %s added by tenant=%s (%d indexed).", base_id, access_context.tenant_id, count)
    return DocumentAddResponse(
        indexed=count,
        source_id=base_id,
        checksum=checksum,
    )


@router.get("/documents", response_model=DocumentListResponse)
def list_documents(
    rag_service: RagService = Depends(get_rag_service),
    access_context: AccessContext = Depends(require_chat_access),
) -> DocumentListResponse:
    from ai.rag.retriever.embedding_retriever import EmbeddingRetriever

    retriever = rag_service.retriever
    try:
        results = retriever._collection.get(include=["metadatas", "documents"])
    except Exception:
        return DocumentListResponse(total=0, documents=[])

    docs: list[dict] = []
    seen_bases: set[str] = set()
    if results["ids"]:
        for i, doc_id in enumerate(results["ids"]):
            meta = results["metadatas"][i] if results["metadatas"] else {}
            if meta.get("tenant_id", "global") not in ("global", access_context.tenant_id):
                continue
            stored_source = meta.get("source_id", doc_id)
            # Group chunks under their base document name
            base_id = stored_source.rsplit("_chunk_", 1)[0] if "_chunk_" in stored_source else stored_source
            if base_id in seen_bases:
                continue
            seen_bases.add(base_id)
            docs.append({
                "source_id": base_id,
                "tenant_id": meta.get("tenant_id", "global"),
                "access_scope": meta.get("access_scope", "internal"),
                "source_version": meta.get("source_version", ""),
                "pii_masked": meta.get("pii_masked", False),
                "checksum": meta.get("checksum", ""),
                "content_preview": (results["documents"][i][:120] + "...") if results["documents"] else "",
            })

    return DocumentListResponse(total=len(docs), documents=docs)


@router.delete("/documents/{source_id}", response_model=DocumentDeleteResponse)
def delete_document(
    source_id: str,
    rag_service: RagService = Depends(get_rag_service),
    access_context: AccessContext = Depends(require_chat_access),
) -> DocumentDeleteResponse:
    try:
        # Delete base doc + all chunks (source_id_chunk_N)
        results = rag_service.retriever._collection.get(include=["metadatas"])
        ids_to_delete = []
        if results["ids"]:
            for i, doc_id in enumerate(results["ids"]):
                meta = results["metadatas"][i] if results["metadatas"] else {}
                stored_source = meta.get("source_id", doc_id)
                # Match base source_id or chunked variants (source_id_chunk_0, source_id_chunk_1, ...)
                if stored_source == source_id or stored_source.startswith(f"{source_id}_chunk_"):
                    ids_to_delete.append(doc_id)

        if ids_to_delete:
            rag_service.retriever._collection.delete(ids=ids_to_delete)
            logger.info("Document %s + %d chunks deleted by tenant=%s.", source_id, len(ids_to_delete) - 1, access_context.tenant_id)
            return DocumentDeleteResponse(deleted=True, message=f"Document {source_id} + {len(ids_to_delete) - 1} chunks deleted.")
        else:
            return DocumentDeleteResponse(deleted=False, message=f"Document {source_id} not found.")
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"Cannot delete {source_id}: {exc}") from exc
