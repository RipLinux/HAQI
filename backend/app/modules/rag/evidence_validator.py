
"""Validate evidence references and build trusted answer citations."""

import re
from dataclasses import dataclass

from app.contracts.answers import Answer, Citation
from app.modules.rag.context_builder import ContextBuildResult


EVIDENCE_PATTERN = re.compile(r"\[E(\d+)\]")


@dataclass(frozen=True, slots=True)
class EvidenceValidationResult:
    """Result of validating an LLM-generated answer."""

    answer: Answer
    valid: bool
    invalid_evidence_ids: tuple[str, ...] = ()


class EvidenceValidator:
    """Validate evidence IDs against the exact context sent to the LLM."""

    def validate(
        self,
        answer_text: str,
        context: ContextBuildResult,
    ) -> EvidenceValidationResult:
        """Validate references and construct citations from trusted chunks."""

        if not answer_text or not answer_text.strip():
            return self._abstain("The generated answer is empty.")

        # Reject malformed evidence references instead of silently ignoring them.
        evidence_tokens = re.findall(r"\[E[^\]]*\]", answer_text)

        malformed_references = [
            token
            for token in evidence_tokens
            if not EVIDENCE_PATTERN.fullmatch(token)
        ]

        if malformed_references:
            return self._abstain(
                "The answer contains malformed evidence references.",
                invalid_ids=tuple(
                    token[1:-1] for token in malformed_references
                ),
            )

        evidence_ids = EVIDENCE_PATTERN.findall(answer_text)

        if not evidence_ids:
            return self._abstain(
                "The answer contains no verifiable evidence references."
            )

        raw_segments = [
            segment.strip()
            for segment in re.split(r"(?<=[.!?\u061f\u06d4])\s+|\n+", answer_text)
            if segment.strip()
        ]
        # Attach standalone trailing citation tags (e.g. "جملة. [E1]") to their preceding sentence
        # without relaxing the requirement that every sentence must carry a valid [E#] citation.
        sentences: list[str] = []
        for segment in raw_segments:
            if sentences and re.fullmatch(r"(?:\[E\d+\]\s*)+", segment):
                sentences[-1] = f"{sentences[-1]} {segment}"
            else:
                sentences.append(segment)
        # Ignore pure structural markdown headings / section labels (e.g. "### المستندات المطلوبة:")
        # while strictly requiring EVERY factual sentence to carry a valid [E#] citation.
        factual_sentences = [
            s
            for s in sentences
            if not (
                s.startswith("#")
                or (len(s) <= 45 and s.rstrip("*").endswith(":"))
            )
        ]
        if not factual_sentences or any(
            not EVIDENCE_PATTERN.search(sentence) for sentence in factual_sentences
        ):
            return self._abstain(
                "Every answer sentence must include a verifiable evidence reference."
            )

        unique_ids = list(dict.fromkeys(evidence_ids))

        if not context.chunks:
            return self._abstain("No evidence is available.")

        if len(unique_ids) > len(context.chunks):
            return self._abstain(
                "The answer contains references that cannot be verified."
            )

        citations: list[Citation] = []

        for evidence_id in unique_ids:
            index = int(evidence_id) - 1

            if index < 0 or index >= len(context.chunks):
                return self._abstain(
                    "The answer contains references that cannot be verified.",
                    invalid_ids=(f"E{evidence_id}",),
                )

            chunk = context.chunks[index]

            citations.append(
                Citation(
                    chunk_id=chunk.chunk_id,
                    source_url=chunk.source_url,
                    label=f"E{evidence_id}",
                )
            )

        return EvidenceValidationResult(
            answer=Answer(
                text=answer_text.strip(),
                citations=citations,
                abstained=False,
            ),
            valid=True,
        )

    @staticmethod
    def _abstain(
        reason: str,
        invalid_ids: tuple[str, ...] = (),
    ) -> EvidenceValidationResult:
        return EvidenceValidationResult(
            answer=Answer(
                text="I cannot provide a reliable answer based on the available evidence.",
                citations=[],
                abstained=True,
                abstention_reason=reason,
            ),
            valid=False,
            invalid_evidence_ids=invalid_ids,
        )
