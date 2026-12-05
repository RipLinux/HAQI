"""Provider-neutral embedding retrieval evaluation with language-group reporting."""

import json
import math
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from app.modules.retrieval.embeddings.base import EmbeddingProvider

LanguageGroup = Literal[
    "msa_arabic",
    "egyptian_arabic",
    "english",
    "cross_language",
]

LANGUAGE_GROUPS = frozenset(
    {"msa_arabic", "egyptian_arabic", "english", "cross_language"}
)
TEXT_LANGUAGES = frozenset({"msa_arabic", "egyptian_arabic", "english"})
DATASET_SPLITS = frozenset({"development", "validation", "test"})


@dataclass(frozen=True, slots=True)
class EmbeddingEvaluationCandidate:
    document_id: str
    chunk_id: str
    text: str
    text_language: str
    page_number: int | None
    source_version: str
    source_fingerprint: str


@dataclass(frozen=True, slots=True)
class EmbeddingEvaluationCase:
    case_id: str
    query: str
    language_group: LanguageGroup
    split: str
    candidates: tuple[EmbeddingEvaluationCandidate, ...]
    relevant_chunk_ids: frozenset[str]


@dataclass(frozen=True, slots=True)
class EmbeddingEvaluationDataset:
    dataset_version: str
    corpus_snapshot: str
    annotation_protocol_version: str
    cases: tuple[EmbeddingEvaluationCase, ...]


@dataclass(frozen=True, slots=True)
class EmbeddingEvaluationReport:
    model_id: str
    dimension: int
    dataset_version: str
    corpus_snapshot: str
    case_count: int
    recall_at_k: float
    mrr: float
    by_language_group: dict[str, dict[str, float | int]]


def load_embedding_evaluation_dataset(path: str | Path) -> EmbeddingEvaluationDataset:
    """Load a frozen, labeled dataset and reject malformed or unverified records."""

    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Could not read the embedding evaluation dataset") from exc
    if not isinstance(raw, dict):
        raise ValueError("Dataset must be a JSON object")

    version = _required_string(raw, "dataset_version")
    corpus_snapshot = _required_string(raw, "corpus_snapshot")
    protocol_version = _required_string(raw, "annotation_protocol_version")
    raw_cases = raw.get("cases")
    if not isinstance(raw_cases, list):
        raise ValueError("Dataset cases must be an array")

    cases: list[EmbeddingEvaluationCase] = []
    seen_case_ids: set[str] = set()
    for raw_case in raw_cases:
        if not isinstance(raw_case, dict):
            raise ValueError("Dataset cases must be objects")
        case_id = _required_string(raw_case, "case_id")
        query = _required_string(raw_case, "query")
        language_group = _required_string(raw_case, "query_language_group")
        split = _required_string(raw_case, "split")
        if case_id in seen_case_ids:
            raise ValueError("Dataset case IDs must be unique")
        if language_group not in LANGUAGE_GROUPS:
            raise ValueError(f"Unsupported language group: {language_group}")
        if split not in DATASET_SPLITS:
            raise ValueError(f"Unsupported dataset split: {split}")

        raw_candidates = raw_case.get("candidate_chunks")
        raw_relevant_ids = raw_case.get("relevant_chunk_ids")
        if not isinstance(raw_candidates, list) or not raw_candidates:
            raise ValueError("Each case requires candidate_chunks")
        if not isinstance(raw_relevant_ids, list) or not raw_relevant_ids:
            raise ValueError("Each case requires relevant_chunk_ids")

        candidates = tuple(_parse_candidate(item) for item in raw_candidates)
        candidate_ids = {candidate.chunk_id for candidate in candidates}
        relevant_ids = frozenset(
            item for item in raw_relevant_ids if isinstance(item, str) and item
        )
        if len(candidate_ids) != len(candidates):
            raise ValueError("Candidate chunk IDs must be unique within each case")
        if len(relevant_ids) != len(raw_relevant_ids) or not relevant_ids <= candidate_ids:
            raise ValueError("Relevant chunk IDs must refer to candidate chunks")

        cases.append(
            EmbeddingEvaluationCase(
                case_id=case_id,
                query=query,
                language_group=cast(LanguageGroup, language_group),
                split=split,
                candidates=candidates,
                relevant_chunk_ids=relevant_ids,
            )
        )
        seen_case_ids.add(case_id)

    return EmbeddingEvaluationDataset(
        dataset_version=version,
        corpus_snapshot=corpus_snapshot,
        annotation_protocol_version=protocol_version,
        cases=tuple(cases),
    )


def evaluate_embedding_provider(
    provider: EmbeddingProvider,
    dataset: EmbeddingEvaluationDataset,
    *,
    k: int = 5,
) -> EmbeddingEvaluationReport:
    """Measure Recall@K and MRR without selecting a model or inventing a dataset."""

    if k < 1:
        raise ValueError("k must be positive")

    dimension = provider.get_embedding_dimension()
    if isinstance(dimension, bool) or dimension < 1:
        raise ValueError("Embedding provider reported an invalid dimension")

    grouped_scores: dict[str, list[tuple[float, float]]] = defaultdict(list)

    for case in dataset.cases:
        query_vector = _validate_vector(provider.embed_query(case.query), dimension)
        candidate_vectors = [
            _validate_vector(vector, dimension)
            for vector in provider.embed_documents(
                [candidate.text for candidate in case.candidates]
            )
        ]
        if len(candidate_vectors) != len(case.candidates):
            raise ValueError("Embedding provider returned the wrong number of vectors")

        ranked_indices = sorted(
            range(len(candidate_vectors)),
            key=lambda index: _cosine_similarity(
                query_vector, candidate_vectors[index]
            ),
            reverse=True,
        )
        top_indices = ranked_indices[:k]
        top_chunk_ids = {
            case.candidates[index].chunk_id for index in top_indices
        }
        hits = len(top_chunk_ids & case.relevant_chunk_ids)
        recall = hits / len(case.relevant_chunk_ids)
        first_relevant_rank = next(
            (
                rank
                for rank, index in enumerate(ranked_indices, start=1)
                if case.candidates[index].chunk_id in case.relevant_chunk_ids
            ),
            None,
        )
        reciprocal_rank = 1 / first_relevant_rank if first_relevant_rank else 0.0
        grouped_scores[case.language_group].append((recall, reciprocal_rank))

    def average(values: list[float]) -> float:
        return sum(values) / len(values) if values else 0.0

    by_language_group = {
        group: {
            "recall_at_k": round(average([score[0] for score in scores]), 4),
            "mrr": round(average([score[1] for score in scores]), 4),
            "case_count": len(scores),
        }
        for group, scores in sorted(grouped_scores.items())
    }
    all_scores = [score for scores in grouped_scores.values() for score in scores]

    return EmbeddingEvaluationReport(
        model_id=provider.model_id,
        dimension=dimension,
        dataset_version=dataset.dataset_version,
        corpus_snapshot=dataset.corpus_snapshot,
        case_count=len(all_scores),
        recall_at_k=round(average([score[0] for score in all_scores]), 4),
        mrr=round(average([score[1] for score in all_scores]), 4),
        by_language_group=by_language_group,
    )


def _required_string(value: dict, key: str) -> str:
    result = value.get(key)
    if not isinstance(result, str) or not result.strip():
        raise ValueError(f"Dataset field '{key}' must be a non-empty string")
    return result.strip()


def _parse_candidate(value: object) -> EmbeddingEvaluationCandidate:
    if not isinstance(value, dict):
        raise ValueError("Candidate chunks must be objects")
    document_id = _required_string(value, "document_id")
    chunk_id = _required_string(value, "chunk_id")
    text = _required_string(value, "text")
    text_language = _required_string(value, "text_language")
    source_version = _required_string(value, "source_version")
    source_fingerprint = _required_string(value, "source_fingerprint")
    if text_language not in TEXT_LANGUAGES:
        raise ValueError(f"Unsupported candidate text language: {text_language}")
    if not re.fullmatch(r"[a-f0-9]{64}", source_fingerprint):
        raise ValueError("Candidate source_fingerprint must be a SHA-256 hex digest")
    if value.get("verification_status") != "verified":
        raise ValueError("Evaluation candidates must be verified sources")
    page_number = value.get("page_number")
    if page_number is not None and (
        isinstance(page_number, bool) or not isinstance(page_number, int) or page_number < 1
    ):
        raise ValueError("Candidate page_number must be a positive integer or null")
    return EmbeddingEvaluationCandidate(
        document_id=document_id,
        chunk_id=chunk_id,
        text=text,
        text_language=text_language,
        page_number=page_number,
        source_version=source_version,
        source_fingerprint=source_fingerprint,
    )


def _validate_vector(vector: list[float], dimension: int) -> list[float]:
    if len(vector) != dimension or any(not math.isfinite(value) for value in vector):
        raise ValueError("Embedding vector has invalid dimensions or values")
    if sum(value * value for value in vector) == 0:
        raise ValueError("Embedding vectors must not be zero vectors")
    return vector


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    return sum(a * b for a, b in zip(left, right, strict=True)) / (
        left_norm * right_norm
    )
