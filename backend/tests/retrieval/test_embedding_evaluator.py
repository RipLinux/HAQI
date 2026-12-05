import json
from collections.abc import Sequence

import pytest

from app.evaluation.embedding_evaluator import (
    EmbeddingEvaluationCandidate,
    EmbeddingEvaluationCase,
    EmbeddingEvaluationDataset,
    evaluate_embedding_provider,
    load_embedding_evaluation_dataset,
)


class FixtureEmbeddingProvider:
    model_id = "synthetic-evaluation-v1"

    def __init__(self, vectors: dict[str, list[float]], dimension: int = 2) -> None:
        self.vectors = vectors
        self.dimension = dimension

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self.vectors[text] for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.vectors[text]

    def get_embedding_dimension(self) -> int:
        return self.dimension


def test_embedding_evaluation_reports_metrics_by_language_group() -> None:
    provider = FixtureEmbeddingProvider(
        {
            "english query": [1.0, 0.0],
            "irrelevant": [0.0, 1.0],
            "cross-language match": [1.0, 0.0],
        }
    )
    candidates = (
        EmbeddingEvaluationCandidate(
            document_id="synthetic-document-1",
            chunk_id="synthetic-chunk-1",
            text="irrelevant",
            text_language="english",
            page_number=1,
            source_version="fixture-v1",
            source_fingerprint="a" * 64,
        ),
        EmbeddingEvaluationCandidate(
            document_id="synthetic-document-2",
            chunk_id="synthetic-chunk-2",
            text="cross-language match",
            text_language="msa_arabic",
            page_number=2,
            source_version="fixture-v1",
            source_fingerprint="b" * 64,
        ),
    )
    dataset = EmbeddingEvaluationDataset(
        dataset_version="synthetic-test-v1",
        corpus_snapshot="synthetic-corpus-v1",
        annotation_protocol_version="test-protocol-v1",
        cases=(
            EmbeddingEvaluationCase(
                case_id="synthetic-case-1",
                query="english query",
                language_group="english",
                split="test",
                candidates=candidates,
                relevant_chunk_ids=frozenset({"synthetic-chunk-2"}),
            ),
        ),
    )

    report = evaluate_embedding_provider(provider, dataset, k=1)

    assert report.model_id == provider.model_id
    assert report.dimension == 2
    assert report.dataset_version == dataset.dataset_version
    assert report.corpus_snapshot == dataset.corpus_snapshot
    assert report.case_count == 1
    assert report.recall_at_k == 1.0
    assert report.mrr == 1.0
    assert report.by_language_group["english"] == {
        "recall_at_k": 1.0,
        "mrr": 1.0,
        "case_count": 1.0,
    }


def test_embedding_evaluation_rejects_vectors_with_wrong_dimensions() -> None:
    provider = FixtureEmbeddingProvider(
        {"query": [1.0, 0.0], "candidate": [1.0]},
    )
    case = EmbeddingEvaluationCase(
        case_id="synthetic-case-1",
        query="query",
        language_group="msa_arabic",
        split="test",
        candidates=(
            EmbeddingEvaluationCandidate(
                document_id="synthetic-document",
                chunk_id="synthetic-chunk",
                text="candidate",
                text_language="msa_arabic",
                page_number=None,
                source_version="fixture-v1",
                source_fingerprint="a" * 64,
            ),
        ),
        relevant_chunk_ids=frozenset({"synthetic-chunk"}),
    )
    dataset = EmbeddingEvaluationDataset(
        dataset_version="synthetic-test-v1",
        corpus_snapshot="synthetic-corpus-v1",
        annotation_protocol_version="test-protocol-v1",
        cases=(case,),
    )

    with pytest.raises(ValueError, match="invalid dimensions"):
        evaluate_embedding_provider(provider, dataset)


def test_dataset_loader_preserves_chunk_labels_and_rejects_unverified_sources(
    tmp_path,
) -> None:
    record = {
        "dataset_version": "synthetic-v1",
        "corpus_snapshot": "synthetic-snapshot-v1",
        "annotation_protocol_version": "synthetic-protocol-v1",
        "cases": [
            {
                "case_id": "synthetic-case-1",
                "query": "synthetic question",
                "query_language_group": "cross_language",
                "split": "test",
                "candidate_chunks": [
                    {
                        "document_id": "synthetic-document",
                        "chunk_id": "synthetic-chunk",
                        "text": "synthetic candidate passage",
                        "text_language": "english",
                        "page_number": 4,
                        "source_version": "fixture-v1",
                        "source_fingerprint": "c" * 64,
                        "verification_status": "verified",
                    }
                ],
                "relevant_chunk_ids": ["synthetic-chunk"],
            }
        ],
    }
    dataset_path = tmp_path / "embedding-eval.json"
    dataset_path.write_text(json.dumps(record), encoding="utf-8")

    dataset = load_embedding_evaluation_dataset(dataset_path)

    assert dataset.dataset_version == "synthetic-v1"
    candidate = dataset.cases[0].candidates[0]
    assert candidate.document_id == "synthetic-document"
    assert candidate.chunk_id == "synthetic-chunk"
    assert candidate.page_number == 4
    assert dataset.cases[0].relevant_chunk_ids == frozenset({"synthetic-chunk"})

    record["cases"][0]["candidate_chunks"][0]["verification_status"] = "pending_review"
    dataset_path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="must be verified"):
        load_embedding_evaluation_dataset(dataset_path)
