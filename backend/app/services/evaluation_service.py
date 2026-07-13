import logging
import math
from collections import defaultdict
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Any, Protocol, cast
from uuid import UUID

from app.core.exceptions import EvaluationError
from app.domain.interfaces import EvaluationRepository
from app.schemas.evaluations import EvaluationRequest, EvaluationSample
from app.services.golden_dataset_service import GoldenDatasetService
from app.services.rag_service import RagService
from app.services.rag_system_factory import RagSystemFactory
from app.services.rag_system_service import get_rag_system

logger = logging.getLogger(__name__)
RAGAS_METRIC_NAMES = (
    "faithfulness",
    "response_relevancy",
    "context_precision",
    "context_recall",
)


class EvaluationCancelled(Exception):
    """Raised when a run is deleted while its worker is processing it."""


def normalize_scores(scores: Mapping[str, object]) -> dict[str, float | None]:
    """Convert evaluator values into JSON-safe finite floats or nulls."""
    normalized: dict[str, float | None] = {}
    for name, value in scores.items():
        if value is None:
            normalized[name] = None
            continue
        try:
            number = float(cast(Any, value))
        except (TypeError, ValueError):
            normalized[name] = None
            continue
        normalized[name] = number if math.isfinite(number) else None
    return normalized


def is_not_found_answer(answer: str) -> bool:
    """Match the explicit abstention response without rewarding extra prose."""
    return " ".join(answer.split()).upper() == "NOT FOUND"


def abstention_scores(answer: str) -> dict[str, float | None]:
    return {
        **{metric_name: None for metric_name in RAGAS_METRIC_NAMES},
        "abstention_accuracy": 1.0 if is_not_found_answer(answer) else 0.0,
    }


def context_outcome(
    answerable: bool,
    retrieved_context_count: int,
    context_precision: float | None,
) -> tuple[bool, str]:
    """Describe retrieval success explicitly so clients do not infer it from reference prose."""
    zero_relevant_context = retrieved_context_count == 0 or context_precision == 0
    if answerable:
        status = "missing_required" if zero_relevant_context else "retrieved_required"
    else:
        status = "expected_none" if zero_relevant_context else "retrieved_for_unanswerable"
    return zero_relevant_context, status


def average_collected_scores(
    collected: Mapping[str, list[float]],
) -> dict[str, float]:
    return {name: sum(values) / len(values) for name, values in collected.items() if values}


class RagasEvaluator(Protocol):
    def evaluate(
        self, question: str, answer: str, contexts: list[str], reference: str | None
    ) -> dict[str, float | None]: ...

    def evaluate_batch(
        self,
        samples: list[tuple[str, str, list[str], str | None]],
    ) -> list[dict[str, float | None]]: ...


class EvaluationService:
    def __init__(
        self,
        rag: RagService,
        evaluator: RagasEvaluator,
        repository: EvaluationRepository,
        golden_dataset: GoldenDatasetService | None = None,
        rag_system_factory: RagSystemFactory | None = None,
        max_workers: int = 6,
        supported_chat_models: list[str] | None = None,
    ) -> None:
        self.rag, self.evaluator, self.repository = rag, evaluator, repository
        self.golden_dataset, self.rag_system_factory = golden_dataset, rag_system_factory
        self.max_workers = max_workers
        self.supported_chat_models = supported_chat_models or ["gpt-4o-mini", "gpt-4.1-nano"]

    def enqueue(self, request: EvaluationRequest) -> UUID:
        if not self.golden_dataset:
            raise EvaluationError("The golden evaluation dataset is not configured.")
        samples = self.golden_dataset.load()
        unsupported = sorted(set(request.chat_models).difference(self.supported_chat_models))
        if unsupported:
            raise EvaluationError(f"Unsupported evaluation answer models: {', '.join(unsupported)}.")
        configuration = {
            "top_k": request.top_k,
            "rag_system_ids": request.rag_system_ids,
            "embedding_model": request.embedding_model,
            "chat_models": request.chat_models,
            "chunk_size_tokens": request.chunk_size_tokens,
            "chunk_overlap_tokens": request.chunk_overlap_tokens,
            "use_golden_dataset": True,
            "samples": [sample.model_dump(mode="json") for sample in samples],
        }
        return self.repository.create_run(
            name=request.name,
            status="pending",
            sample_count=len(samples),
            total_work_items=len(samples) * len(request.rag_system_ids) * len(request.chat_models),
            configuration=configuration,
        )

    def run(self, request: EvaluationRequest) -> UUID:
        run_id = self.enqueue(request)
        run = self.repository.get_run(run_id)
        if run is None:
            raise EvaluationError("The evaluation run could not be loaded.")
        self.repository.update_run(run_id, status="running")
        self.process_run(run)
        return run_id

    def process_next(self) -> bool:
        run = self.repository.claim_next_pending()
        if run is None:
            return False
        self.process_run(run)
        return True

    def process_run(self, run: dict[str, Any]) -> None:
        run_id = UUID(str(run["id"]))
        configuration = cast(dict[str, Any], run.get("configuration") or {})
        samples = [EvaluationSample.model_validate(item) for item in configuration.get("samples", [])]
        system_ids = list(configuration.get("rag_system_ids") or ["v1-large-1536"])
        chat_models = list(configuration.get("chat_models") or ["gpt-4o-mini"])
        embedding_model = str(configuration.get("embedding_model") or "text-embedding-3-large")
        chunk_size = int(configuration.get("chunk_size_tokens", 900))
        chunk_overlap = int(configuration.get("chunk_overlap_tokens", 150))
        top_k = int(configuration.get("top_k", 5))
        aggregate_by_system: dict[str, dict[str, float]] = {}
        aggregate_by_answerability: dict[str, dict[str, dict[str, float]]] = {}
        aggregate_by_question_type: dict[str, dict[str, dict[str, float]]] = {}
        aggregate_by_difficulty: dict[str, dict[str, dict[str, float]]] = {}
        processed = 0
        try:
            unsupported = sorted(set(chat_models).difference(self.supported_chat_models))
            if unsupported:
                raise EvaluationError(
                    f"Evaluation stopped because its answer models are no longer allowed: {', '.join(unsupported)}."
                )
            for system_id in system_ids:
                system = get_rag_system(system_id)
                for chat_model in chat_models:
                    self._ensure_run_active(run_id)
                    result_key = f"{system_id}::{embedding_model}::{chat_model}"
                    rag = (
                        self.rag_system_factory.create(
                            system,
                            chat_model,
                            embedding_model,
                            chunk_size,
                            chunk_overlap,
                        )
                        if self.rag_system_factory
                        else self.rag
                    )

                    def answer_sample(sample: EvaluationSample, rag_service: RagService = rag) -> Any:
                        self._ensure_run_active(run_id)
                        return rag_service.answer(
                            sample.question,
                            sample.document_ids,
                            top_k,
                            persist_query=False,
                        )

                    responses: list[Any] = []
                    with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                        for start in range(0, len(samples), self.max_workers):
                            self._ensure_run_active(run_id)
                            batch = samples[start : start + self.max_workers]
                            responses.extend(executor.map(answer_sample, batch))
                    self._ensure_run_active(run_id)
                    answerable_positions: list[int] = []
                    evaluation_inputs: list[tuple[str, str, list[str], str | None]] = []
                    scores_by_sample: list[dict[str, float | None]] = [
                        abstention_scores(response.answer) if not sample.answerable else {}
                        for sample, response in zip(samples, responses, strict=True)
                    ]
                    for position, (sample, response) in enumerate(
                        zip(samples, responses, strict=True)
                    ):
                        if not sample.answerable:
                            continue
                        answerable_positions.append(position)
                        evaluation_inputs.append(
                            (
                                sample.question,
                                response.answer,
                                [source.text_preview for source in response.sources],
                                sample.reference_answer,
                            )
                        )
                    answerable_scores = (
                        self.evaluator.evaluate_batch(evaluation_inputs) if evaluation_inputs else []
                    )
                    if len(answerable_scores) != len(answerable_positions):
                        raise EvaluationError("The evaluator returned an unexpected number of results.")
                    for position, raw_scores in zip(
                        answerable_positions, answerable_scores, strict=True
                    ):
                        scores_by_sample[position] = raw_scores
                    self._ensure_run_active(run_id)
                    collected: defaultdict[str, list[float]] = defaultdict(list)
                    answerability_scores: defaultdict[str, defaultdict[str, list[float]]] = defaultdict(
                        lambda: defaultdict(list)
                    )
                    question_type_scores: defaultdict[str, defaultdict[str, list[float]]] = defaultdict(
                        lambda: defaultdict(list)
                    )
                    difficulty_scores: defaultdict[str, defaultdict[str, list[float]]] = defaultdict(
                        lambda: defaultdict(list)
                    )
                    for sample, response, raw_scores in zip(samples, responses, scores_by_sample, strict=True):
                        self._ensure_run_active(run_id)
                        scores = normalize_scores(raw_scores)
                        for name, value in scores.items():
                            if value is not None:
                                collected[name].append(value)
                                answerability_scores["answerable" if sample.answerable else "unanswerable"][
                                    name
                                ].append(value)
                                question_type_scores[sample.question_type][name].append(value)
                                difficulty_scores[sample.difficulty][name].append(value)
                        context_records = [
                            {
                                "rank": source.rank,
                                "text": source.text_preview,
                                "filename": source.filename,
                                "page_number": source.page_number,
                                "similarity_score": source.similarity_score,
                                "used_for_answer": source.used_for_answer,
                            }
                            for source in response.sources
                        ]
                        if sample.answerable:
                            zero_relevant_context, context_status = context_outcome(
                                True,
                                len(context_records),
                                scores.get("context_precision"),
                            )
                        else:
                            zero_relevant_context, context_status = True, "expected_none"
                        self.repository.add_result(
                            evaluation_run_id=run_id,
                            rag_system_id=result_key,
                            question_id=sample.question_id,
                            golden_document_id=sample.document_id,
                            document_title=sample.document_title,
                            question=sample.question,
                            generated_answer=response.answer,
                            reference_answer=sample.reference_answer,
                            answerable=sample.answerable,
                            context_expected=sample.answerable,
                            question_type=sample.question_type,
                            difficulty=sample.difficulty,
                            supporting_pages=sample.supporting_pages,
                            supporting_section=sample.supporting_section,
                            evidence_text=sample.evidence_text,
                            expected_citation=sample.expected_citation,
                            evaluation_notes=sample.evaluation_notes,
                            retrieved_contexts=context_records,
                            retrieved_context_count=len(context_records),
                            zero_relevant_context=zero_relevant_context,
                            context_status=context_status,
                            scores=scores,
                            latency_ms=response.latency_ms,
                        )
                        processed += 1
                        self.repository.update_run(run_id, processed_count=processed)
                    aggregate_by_system[result_key] = average_collected_scores(collected)
                    aggregate_by_answerability[result_key] = {
                        cohort: average_collected_scores(values) for cohort, values in answerability_scores.items()
                    }
                    aggregate_by_question_type[result_key] = {
                        cohort: average_collected_scores(values) for cohort, values in question_type_scores.items()
                    }
                    aggregate_by_difficulty[result_key] = {
                        cohort: average_collected_scores(values) for cohort, values in difficulty_scores.items()
                    }
            self.repository.update_run(
                run_id,
                status="completed",
                processed_count=processed,
                aggregate_metrics={
                    "systems": aggregate_by_system,
                    "by_answerability": aggregate_by_answerability,
                    "by_question_type": aggregate_by_question_type,
                    "by_difficulty": aggregate_by_difficulty,
                },
                completed_at=datetime.now(UTC).isoformat(),
            )
        except EvaluationCancelled:
            logger.info("Evaluation run was deleted; worker stopped", extra={"evaluation_run_id": str(run_id)})
            return
        except Exception as exc:
            if not self.repository.is_run_active(run_id):
                logger.info(
                    "Evaluation run disappeared during processing; treating it as cancelled",
                    extra={"evaluation_run_id": str(run_id)},
                )
                return
            logger.exception("Evaluation run failed", extra={"evaluation_run_id": str(run_id)})
            self.repository.update_run(
                run_id,
                status="failed",
                error_message="Evaluation failed safely.",
                completed_at=datetime.now(UTC).isoformat(),
            )
            if isinstance(exc, EvaluationError):
                return
            raise EvaluationError("Evaluation failed.") from exc

    def _ensure_run_active(self, run_id: UUID) -> None:
        if not self.repository.is_run_active(run_id):
            raise EvaluationCancelled


class CurrentRagasEvaluator:
    def __init__(
        self,
        api_key: str,
        base_url: str | None,
        evaluator_model: str,
        embedding_model: str,
        embedding_dimension: int,
        max_workers: int = 16,
        batch_size: int = 12,
    ) -> None:
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings

        self.llm = ChatOpenAI(
            api_key=api_key,
            base_url=base_url,
            model=evaluator_model,
        )
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=api_key,
            openai_api_base=base_url,
            model=embedding_model,
            dimensions=embedding_dimension,
        )
        self.max_workers, self.batch_size = max_workers, batch_size

    def evaluate(
        self, question: str, answer: str, contexts: list[str], reference: str | None
    ) -> dict[str, float | None]:
        return self.evaluate_batch([(question, answer, contexts, reference)])[0]

    def evaluate_batch(
        self,
        samples: list[tuple[str, str, list[str], str | None]],
    ) -> list[dict[str, float | None]]:
        try:
            from ragas import EvaluationDataset, SingleTurnSample, evaluate
            from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
            from ragas.run_config import RunConfig

            dataset = EvaluationDataset(
                samples=[
                    SingleTurnSample(
                        user_input=question,
                        response=answer,
                        retrieved_contexts=contexts,
                        reference=reference,
                    )
                    for question, answer, contexts, reference in samples
                ]
            )
            metrics: list[Any] = [faithfulness, answer_relevancy, context_precision, context_recall]
            result = evaluate(
                dataset=dataset,
                metrics=metrics,
                llm=self.llm,
                embeddings=self.embeddings,
                raise_exceptions=True,
                show_progress=False,
                run_config=RunConfig(max_workers=self.max_workers),
                batch_size=self.batch_size,
            )
            rows = cast(Any, result).to_pandas().to_dict(orient="records")
            return [
                {
                    "faithfulness": row.get("faithfulness"),
                    "response_relevancy": row.get("answer_relevancy"),
                    "context_precision": row.get("context_precision"),
                    "context_recall": row.get("context_recall"),
                }
                for row in rows
            ]
        except Exception as exc:
            raise EvaluationError("Ragas could not evaluate the sample.") from exc
