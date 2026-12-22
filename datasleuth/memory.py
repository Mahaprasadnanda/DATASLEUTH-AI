"""Qdrant-backed semantic memory for recurring financial data incidents.

Local development uses embedded Qdrant storage. Hosted deployments should set
QDRANT_URL and QDRANT_API_KEY to use Qdrant Cloud or a managed Qdrant service.
FastEmbed creates embeddings locally; raw financial rows are never stored.
"""
from __future__ import annotations

from functools import lru_cache
from threading import RLock
import os
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from config import QDRANT_API_KEY, QDRANT_COLLECTION, QDRANT_ENABLED, QDRANT_PATH, QDRANT_URL
from datasleuth.models import Anomaly


class QdrantIncidentMemory:
    """Stores compact anomaly summaries and retrieves semantically similar findings."""

    def __init__(self, client=None):
        if client is not None:
            self.client = client
        else:
            from qdrant_client import QdrantClient

            if QDRANT_URL:
                self.client = QdrantClient(
                    url=QDRANT_URL,
                    api_key=QDRANT_API_KEY or None,
                    timeout=8,
                )
            else:
                self.client = QdrantClient(path=str(QDRANT_PATH))
        self.collection = QDRANT_COLLECTION
        self._lock = RLock()

    def check_connection(self) -> bool:
        """Check Qdrant API reachability without downloading the embedding model."""
        with self._lock:
            self.client.get_collections()
        return True

    @staticmethod
    def _document(anomaly: Anomaly) -> str:
        evidence = " ".join(anomaly.evidence[:4])
        return (
            f"Financial data anomaly. Category: {anomaly.category}. "
            f"Dataset: {anomaly.dataset}. Severity: {anomaly.severity.value}. "
            f"Finding: {anomaly.title}. Description: {anomaly.description}. "
            f"Metric: {anomaly.metric}. Observed: {anomaly.observed}. "
            f"Expected: {anomaly.expected}. Evidence: {evidence}"
        )

    def remember_anomalies(self, anomalies: list[Anomaly], incident_id: str = "unassigned") -> int:
        """Index compact anomaly evidence; never index raw transaction/customer records."""
        if not anomalies:
            return 0
        documents = [self._document(item) for item in anomalies]
        metadata = [
            {
                "incident_id": incident_id,
                "anomaly_id": item.anomaly_id,
                "category": item.category,
                "dataset": item.dataset,
                "severity": item.severity.value,
                "metric": item.metric,
            }
            for item in anomalies
        ]
        ids = [
            str(uuid5(NAMESPACE_URL, f"datasleuth:{incident_id}:{item.anomaly_id}"))
            for item in anomalies
        ]
        with self._lock:
            # QdrantClient.add creates the collection on first use and uses FastEmbed
            # to embed documents before uploading them to the remote/local Qdrant store.
            self.client.add(
                collection_name=self.collection,
                documents=documents,
                metadata=metadata,
                ids=ids,
            )
        return len(documents)

    def search_similar(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        """Return prior anomaly summaries ordered by Qdrant similarity score."""
        if not query.strip():
            return []
        with self._lock:
            # A brand-new Qdrant collection is created by the first memory write.
            # Treat it as an empty memory, not as a failed retrieval.
            collection_exists = getattr(self.client, "collection_exists", None)
            if collection_exists is not None and not collection_exists(self.collection):
                return []
            results = self.client.query(
                collection_name=self.collection,
                query_text=query,
                limit=max(1, min(limit, 10)),
            )
        matches: list[dict[str, Any]] = []
        for item in results:
            matches.append({
                "text": getattr(item, "document", None)
                or (getattr(item, "metadata", None) or {}).get("document", ""),
                "score": float(getattr(item, "score", 0.0) or 0.0),
                "metadata": getattr(item, "metadata", None) or {},
            })
        return matches


def is_qdrant_enabled() -> bool:
    configured = os.getenv("DATASLEUTH_QDRANT_ENABLED")
    return (
        configured.strip().lower() in {"1", "true", "yes"}
        if configured is not None
        else QDRANT_ENABLED
    )


@lru_cache(maxsize=1)
def get_incident_memory() -> QdrantIncidentMemory:
    """Reuse one client per process (important for long-running Render services)."""
    if not is_qdrant_enabled():
        raise RuntimeError("Qdrant incident memory is disabled by configuration.")
    return QdrantIncidentMemory()
