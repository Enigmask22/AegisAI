
"""Embedding Retriever dùng Sentence-Transformers + FAISS/ChromaDB.

Kiến trúc:
- Model embedding: all-MiniLM-L6-v2 (384-dim, nhẹ, nhanh).
- Vector store: ChromaDB (persistent) với FAISS backend.
- Indexing: Thêm document vào store theo batch (enforces governance metadata contract).
- Retrieval: Tìm kiếm semantic top-k + filter theo metadata (access_scope, tenant_id).
"""

from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import torch

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
DEFAULT_EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
DEFAULT_COLLECTION_NAME: str = "aegisai_knowledge"
DEFAULT_PERSIST_DIR: str = "./data/chroma_db"


@dataclass
class EmbeddingRetrieverConfig:
    """Cấu hình cho Embedding Retriever."""

    model_name: str = DEFAULT_EMBEDDING_MODEL
    collection_name: str = DEFAULT_COLLECTION_NAME
    persist_directory: str = DEFAULT_PERSIST_DIR
    batch_size: int = 64
    distance_metric: str = "cosine"


# ---------------------------------------------------------------------------
# Schema cho document (governance metadata contract)
# ---------------------------------------------------------------------------
REQUIRED_GOVERNANCE_FIELDS = frozenset({"source_id", "content", "tenant_id", "access_scope"})


@dataclass
class KnowledgeDocument:
    """Document trong knowledge base — governance metadata contract."""

    source_id: str
    content: str
    access_scope: str = "internal"
    tenant_id: str = "global"
    source_version: str = ""
    pii_masked: bool = False
    content_checksum: str = ""
    ingested_at: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.content_checksum:
            self.content_checksum = hashlib.sha256(
                self.content.encode("utf-8")
            ).hexdigest()[:16]
        if self.ingested_at <= 0:
            self.ingested_at = time.time()


# ---------------------------------------------------------------------------
# Retriever
# ---------------------------------------------------------------------------
class EmbeddingRetriever:
    """Retriever sử dụng embedding model + ChromaDB vector store."""

    def __init__(self, config: EmbeddingRetrieverConfig | None = None) -> None:
        """
        Khởi tạo retriever.

        Input:
            config: EmbeddingRetrieverConfig | None - Cấu hình. None => dùng mặc định.

        Flow:
            1. Load embedding model.
            2. Khởi tạo ChromaDB client (persistent).
            3. Get hoặc create collection.
        """
        import chromadb as _chromadb
        from chromadb.config import Settings as _ChromaSettings
        from sentence_transformers import SentenceTransformer as _SentenceTransformer

        self._config = config or EmbeddingRetrieverConfig()

        # Load embedding model (GPU if available, else CPU)
        logger.info("Đang load embedding model: %s", self._config.model_name)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        self._embedding_model = _SentenceTransformer(self._config.model_name, device=device)
        self._embedding_dim = self._embedding_model.get_embedding_dimension()
        logger.info("✅ Embedding model loaded on %s. Dim=%d", device, self._embedding_dim)

        # Khởi tạo ChromaDB
        persist_path = Path(self._config.persist_directory)
        persist_path.mkdir(parents=True, exist_ok=True)

        self._chroma_client = _chromadb.PersistentClient(
            path=str(persist_path),
            settings=_ChromaSettings(anonymized_telemetry=False),
        )

        # Get hoặc create collection
        try:
            self._collection = self._chroma_client.get_collection(
                name=self._config.collection_name,
            )
            logger.info("📂 Collection '%s' đã tồn tại (%d docs).",
                        self._config.collection_name,
                        self._collection.count())
        except Exception:
            self._collection = self._chroma_client.create_collection(
                name=self._config.collection_name,
                metadata={"hnsw:space": self._config.distance_metric},
            )
            logger.info("📂 Đã tạo collection mới: %s", self._config.collection_name)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
    @property
    def collection_size(self) -> int:
        """Số lượng document trong collection."""
        return self._collection.count()

    @property
    def embedding_dim(self) -> int:
        """Số chiều của vector embedding."""
        return self._embedding_dim

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------
    def index(self, documents: list[KnowledgeDocument]) -> int:
        """
        Thêm documents vào vector store.

        Input:
            documents: list[KnowledgeDocument] - Danh sách document cần index.

        Output:
            int - Số lượng document đã thêm thành công.

        Raises:
            ValueError: Nếu document thiếu governance fields bắt buộc.

        Flow:
            1. Validate governance metadata contract.
            2. Tạo embedding cho từng document content.
            3. Thêm vào ChromaDB với đầy đủ metadata.
        """
        if not documents:
            return 0

        # Validate governance metadata contract
        for doc in documents:
            missing = REQUIRED_GOVERNANCE_FIELDS - {
                k for k, v in doc.__dict__.items() if v
            }
            if missing:
                raise ValueError(
                    f"Document {doc.source_id} missing required governance fields: {missing}. "
                    f"Required: source_id, content, tenant_id, access_scope."
                )

        # Chuẩn bị dữ liệu
        ids: list[str] = []
        contents: list[str] = []
        metadatas: list[dict[str, Any]] = []

        for doc in documents:
            ids.append(doc.source_id)
            contents.append(doc.content)
            metadatas.append({
                "source_id": doc.source_id,
                "access_scope": doc.access_scope,
                "tenant_id": doc.tenant_id,
                "source_version": doc.source_version,
                "pii_masked": doc.pii_masked,
                "checksum": doc.content_checksum,
                "ingested_at": doc.ingested_at,
                **doc.metadata,
            })

        # Tạo embeddings
        logger.info("Đang tạo embedding cho %d documents...", len(contents))
        embeddings = self._embedding_model.encode(
            contents,
            batch_size=self._config.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
        ).tolist()

        # Thêm vào collection
        self._collection.add(
            ids=ids,
            embeddings=embeddings,  # type: ignore[arg-type]
            documents=contents,
            metadatas=metadatas,  # type: ignore[arg-type]
        )

        logger.info("✅ Indexed %d documents.", len(documents))
        return len(documents)

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        access_scope: str | None = None,
        tenant_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Tìm kiếm top-k document tương đồng nhất với query.

        Input:
            query: str - Câu truy vấn.
            top_k: int - Số lượng kết quả trả về.
            access_scope: str | None - Lọc theo phạm vi truy cập.
            tenant_id: str | None - Lọc theo tenant.

        Output:
            list[dict] - Danh sách kết quả với keys: source_id, content, score, metadata.

        Flow:
            1. Embed query.
            2. Query ChromaDB với metadata filter.
            3. Trả về kết quả đã sắp xếp.
        """
        # Xây dựng filter (ChromaDB where chỉ nhận 1 operator hoặc $and/$or)
        conditions: list[dict[str, Any]] = []
        if access_scope:
            conditions.append({"access_scope": access_scope})
        if tenant_id:
            conditions.append({"tenant_id": {"$in": ["global", tenant_id]}})

        where_clause: dict[str, Any] | None = None
        if len(conditions) == 1:
            where_clause = conditions[0]
        elif len(conditions) > 1:
            where_clause = {"$and": conditions}

        # Embed query
        t0 = time.time()
        query_embedding = self._embedding_model.encode(
            [query],
            convert_to_numpy=True,
        ).tolist()[0]
        encode_ms = (time.time() - t0) * 1000

        # Query
        t0 = time.time()
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_clause,
            include=["documents", "metadatas", "distances"],
        )
        query_ms = (time.time() - t0) * 1000
        logger.info("⏱️  encode: %.0fms | chroma query: %.0fms | top_k=%d", encode_ms, query_ms, top_k)

        # Format kết quả
        formatted: list[dict[str, Any]] = []
        if results["ids"] and results["ids"][0]:
            for idx, doc_id in enumerate(results["ids"][0]):
                distance = results["distances"][0][idx] if results["distances"] else 0.0
                score = 1.0 / (1.0 + distance)  # cosine distance -> similarity
                metadata = results["metadatas"][0][idx] if results["metadatas"] else {}

                formatted.append({
                    "source_id": metadata.get("source_id", doc_id),
                    "content": results["documents"][0][idx] if results["documents"] else "",
                    "score": round(score, 4),
                    "metadata": metadata,
                })

        logger.debug("Retrieved %d docs for query: %.50s...", len(formatted), query)
        return formatted

    # ------------------------------------------------------------------
    # Maintenance
    # ------------------------------------------------------------------
    def clear(self) -> None:
        """Xóa toàn bộ dữ liệu trong collection và tạo lại."""
        self._chroma_client.delete_collection(self._config.collection_name)
        self._collection = self._chroma_client.create_collection(
            name=self._config.collection_name,
            metadata={"hnsw:space": self._config.distance_metric},
        )
        logger.info("🧹 Collection '%s' đã được reset.", self._config.collection_name)

    def get_count(self) -> int:
        """Trả về số lượng document hiện tại."""
        return self._collection.count()


# ---------------------------------------------------------------------------
# Seed data helper
# ---------------------------------------------------------------------------
def get_seed_documents() -> list[KnowledgeDocument]:
    """Trả về danh sách document mẫu để khởi tạo knowledge base."""
    return [
        KnowledgeDocument(
            source_id="policy-security-001",
            content=(
                "Mọi truy vấn dữ liệu nhạy cảm phải có kiểm tra RBAC và audit log đầy đủ. "
                "Hệ thống ghi nhận mọi thao tác truy xuất dữ liệu của người dùng."
            ),
            access_scope="internal",
            tenant_id="global",
            source_version="v1.0.0",
            pii_masked=True,
        ),
        KnowledgeDocument(
            source_id="sop-support-015",
            content=(
                "Khi sự cố mức nghiêm trọng cao (P1), phải tạo ticket escalation trong 15 phút "
                "và thông báo cho đội ngũ trực ban. SLA phản hồi tối đa 30 phút."
            ),
            access_scope="internal",
            tenant_id="global",
            source_version="v1.0.0",
            pii_masked=True,
        ),
        KnowledgeDocument(
            source_id="contract-template-2026",
            content=(
                "Điều khoản gia hạn tự động có thể hủy trước 30 ngày nếu có thông báo bằng văn bản. "
                "Khách hàng cần gửi yêu cầu qua email chính thức."
            ),
            access_scope="confidential",
            tenant_id="tenant_alpha",
            source_version="v2026.1",
            pii_masked=False,
        ),
        KnowledgeDocument(
            source_id="product-faq-analytics",
            content=(
                "Gói analytics nâng cao gồm dashboard churn prediction và account health scoring. "
                "Tích hợp được với CRM và data warehouse."
            ),
            access_scope="internal",
            tenant_id="global",
            source_version="v1.2.0",
            pii_masked=True,
        ),
        KnowledgeDocument(
            source_id="compliance-gdpr-2026",
            content=(
                "Dữ liệu cá nhân của khách hàng EU phải được lưu trữ trong region châu Âu. "
                "Quyền được xóa (right to erasure) phải được xử lý trong 30 ngày."
            ),
            access_scope="internal",
            tenant_id="global",
            source_version="v2026.1",
            pii_masked=True,
        ),
        KnowledgeDocument(
            source_id="onboarding-guide-v2",
            content=(
                "Quy trình onboarding khách hàng mới gồm 3 bước: KYC verification, "
                "contract signing, và account activation. Thời gian trung bình 2 ngày làm việc."
            ),
            access_scope="internal",
            tenant_id="global",
            source_version="v2.0.0",
            pii_masked=True,
        ),
        KnowledgeDocument(
            source_id="api-rate-limit-policy",
            content=(
                "Rate limit mặc định là 100 requests/phút cho mỗi API key. "
                "Có thể nâng lên 1000 requests/phút cho gói enterprise theo thỏa thuận riêng."
            ),
            access_scope="internal",
            tenant_id="global",
            source_version="v1.0.0",
            pii_masked=True,
        ),
    ]