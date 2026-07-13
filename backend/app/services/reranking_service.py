import re

from app.domain.interfaces import ChatProvider
from app.domain.models import RetrievedContext


class OpenAIReranker:
    def __init__(self, provider: ChatProvider) -> None:
        self.provider = provider

    def rerank(self, question: str, contexts: list[RetrievedContext], top_k: int) -> list[RetrievedContext]:
        if not contexts:
            return []
        passages = "\n\n".join(f"PASSAGE {index}\n{context.chunk.text}" for index, context in enumerate(contexts, 1))
        response = self.provider.complete(
            "You rank retrieved passages by relevance to a question. Return only passage numbers "
            "as a comma-separated list, most relevant first. Do not answer the question.",
            f"QUESTION\n{question}\n\n{passages}",
        )
        order: list[int] = []
        for value in re.findall(r"\d+", response):
            index = int(value) - 1
            if 0 <= index < len(contexts) and index not in order:
                order.append(index)
        order.extend(index for index in range(len(contexts)) if index not in order)
        return [
            RetrievedContext(chunk=contexts[index].chunk, score=contexts[index].score, rank=rank)
            for rank, index in enumerate(order[:top_k], 1)
        ]
