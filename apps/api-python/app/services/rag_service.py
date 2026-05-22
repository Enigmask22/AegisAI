"""RAG Service – Cập nhật sử dụng EmbeddingRetriever với ChromaDB vector store.

So với phiên bản cũ:
- Thay thế hard-coded list bằng ChromaDB persistent vector store.
- Sử dụng sentence-transformers embedding thay vì keyword overlap.
- Tự động seed document mẫu khi khởi tạo lần đầu.
"""

from __future__ import annotations

import logging
from time import perf_counter
from typing import TYPE_CHECKING

from ai.rag.prompting.templates import trim_quote
from app.schemas.chat import Citation

if TYPE_CHECKING:
    from ai.rag.retriever.embedding_retriever import (
        EmbeddingRetriever,
        EmbeddingRetrieverConfig,
        KnowledgeDocument,
    )

logger = logging.getLogger(__name__)


def _apply_reranker(
    query: str, results: list[dict[str, object]]
) -> list[dict[str, object]]:
    """Apply cross-encoder reranker with lexical fallback."""
    if len(results) <= 1:
        return results
    try:
        from ai.rag.reranker.reranker import rerank_chunks
        return rerank_chunks(query, results, len(results))
    except Exception:
        logger.debug("Reranker unavailable, using raw retrieval scores.")
        return results


class RagService:
    """Service quản lý truy xuất tri thức với embedding + vector search."""

    def __init__(self, config: EmbeddingRetrieverConfig | None = None) -> None:
        """
        Khởi tạo RagService.

        Input:
            config: EmbeddingRetrieverConfig | None - Cấu hình retriever.

        Flow:
            1. Khởi tạo EmbeddingRetriever với ChromaDB.
            2. Nếu collection trống, tự động seed dữ liệu mẫu.
        """
        from ai.rag.retriever.embedding_retriever import (
            EmbeddingRetriever as _Retriever,
        )
        from ai.rag.retriever.embedding_retriever import (
            EmbeddingRetrieverConfig as _Config,
        )
        from ai.rag.retriever.embedding_retriever import (
            get_seed_documents,
        )

        if config is None:
            from app.core.config import get_settings
            settings = get_settings()
            config = _Config(model_name=settings.embedding_model)

        self._retriever = _Retriever(config)

        # Auto-seed nếu collection trống
        if self._retriever.collection_size == 0:
            logger.info("🌱 Collection trống, đang seed %d documents mẫu...", len(get_seed_documents()))
            self._retriever.index(get_seed_documents())
        else:
            logger.info("📂 Collection đã có %d documents.", self._retriever.collection_size)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def retriever(self) -> EmbeddingRetriever:  # type: ignore[name-defined]
        """Trả về instance của EmbeddingRetriever."""
        return self._retriever

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------
    def retrieve_context(
        self,
        query: str,
        context_scope: str,
        tenant_id: str,
        top_k: int = 3,
    ) -> list[Citation]:  # type: ignore[name-defined]
        """
        Truy xuất context từ knowledge base.

        Input:
            query: str - Câu truy vấn của người dùng.
            context_scope: str - Phạm vi truy cập (internal, confidential, ...).
            tenant_id: str - ID tenant để lọc dữ liệu riêng.
            top_k: int - Số lượng kết quả tối đa.

        Output:
            list[Citation] - Danh sách citation có điểm số tương đồng.

        Flow:
            1. Chuyển context_scope thành filter truy vấn.
            2. Gọi EmbeddingRetriever.retrieve() với query embedding.
            3. Map kết quả sang Citation schema.
        """
        # Xác định access_scope filter
        # "internal" scope có thể xem "internal" và "global"; "confidential" xem được tất cả
        if context_scope == "confidential":
            access_filter = None  # không filter scope
            tenant_filter = tenant_id
        else:
            access_filter = "internal"
            tenant_filter = tenant_id

        # Query vector store — fetch more than needed for post-filtering
        t0 = perf_counter()
        results = self._retriever.retrieve(
            query=query,
            top_k=max(top_k * 2, 8),
            access_scope=access_filter,
            tenant_id=tenant_filter,
        )
        logger.info("⏱️  EmbeddingRetriever.retrieve: %.2fs (embed + chroma query)", perf_counter() - t0)

        # Rerank results with cross-encoder + lexical fallback for better precision
        t0 = perf_counter()
        reranked = _apply_reranker(query, results[:top_k * 2])
        logger.info("⏱️  Reranker: %.2fs", perf_counter() - t0)

        # Map to citations, filter by relevance threshold
        citations: list[Citation] = []
        for r in reranked:
            if len(citations) >= top_k:
                break
            if r["score"] < 0.15:  # minimum similarity threshold
                continue
            citations.append(
                Citation(
                    source_id=r["source_id"],
                    quote=trim_quote(r["content"], max_chars=800),
                    score=r["score"],
                )
            )

        logger.info("RAG retrieved %d citations (from %d results) for query: %.60s...",
                     len(citations), len(results), query)
        return citations

    # ------------------------------------------------------------------
    # Maintenance
    # ------------------------------------------------------------------
    def index_document(self, document: KnowledgeDocument) -> int:  # type: ignore[name-defined]
        """
        Thêm một document vào knowledge base.

        Input:
            document: KnowledgeDocument - Document cần thêm.

        Output:
            int - Số lượng document đã index (thường là 1).
        """
        count = self._retriever.index([document])
        logger.info("Indexed document %s (%d added).", document.source_id, count)
        return count

    def index_documents(self, documents: list[KnowledgeDocument]) -> int:  # type: ignore[name-defined]
        """
        Thêm nhiều documents vào knowledge base.

        Input:
            documents: list[KnowledgeDocument] - Danh sách document.

        Output:
            int - Số lượng document đã thêm.
        """
        return self._retriever.index(documents)

    def reset_knowledge_base(self) -> None:
        """Xóa toàn bộ knowledge base và seed lại."""
        from ai.rag.retriever.embedding_retriever import get_seed_documents

        self._retriever.clear()
        self._retriever.index(get_seed_documents())
        logger.info("🔄 Knowledge base đã được reset và seed lại.")
