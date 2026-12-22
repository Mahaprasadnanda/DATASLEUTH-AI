from datasleuth.memory import QdrantIncidentMemory
from datasleuth.models import Anomaly, Severity


class FakeQueryResult:
    def __init__(self, document, metadata, score):
        self.document = document
        self.metadata = metadata
        self.score = score


class FakeQdrant:
    def __init__(self):
        self.added = None

    def add(self, **kwargs):
        self.added = kwargs
        return kwargs["ids"]

    def query(self, **kwargs):
        return [FakeQueryResult(
            "Prior volume anomaly in transaction ingestion.",
            {"incident_id": "prior-1", "category": "volume"},
            0.91,
        )]


def test_qdrant_memory_indexes_compact_anomaly_text():
    client = FakeQdrant()
    memory = QdrantIncidentMemory(client=client)
    anomaly = Anomaly(
        category="volume",
        title="Transaction volume dropped",
        description="Latest transaction batch is below baseline.",
        severity=Severity.HIGH,
        dataset="transactions",
        metric="volume_drop",
        evidence=["Batch count below historical median"],
    )

    stored = memory.remember_anomalies([anomaly], incident_id="incident-1")

    assert stored == 1
    assert client.added["collection_name"] == "datasleuth_incident_memory"
    assert "Transaction volume dropped" in client.added["documents"][0]
    assert client.added["metadata"][0]["incident_id"] == "incident-1"


def test_qdrant_memory_returns_ranked_similar_findings():
    memory = QdrantIncidentMemory(client=FakeQdrant())

    results = memory.search_similar("transaction volume anomaly", limit=3)

    assert results[0]["score"] == 0.91
    assert results[0]["metadata"]["incident_id"] == "prior-1"
