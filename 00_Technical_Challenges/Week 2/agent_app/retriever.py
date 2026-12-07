from langchain_core.documents import Document
from langchain_core.vectorstores import VectorStore


class ScoredSearcher:
    """Vector search that returns (doc, score) pairs and drops weak matches."""

    def __init__(self, vector_store: VectorStore, k: int = 3, min_score: float = 0.0):
        self._vector_store = vector_store
        self._k = k
        self._min_score = min_score

    def search(self, query: str) -> list[tuple[Document, float]]:

        results = self._vector_store.similarity_search_with_score(query, self._k)

        filtered_results = []
        for (doc,score) in results:
            if score >= self._min_score:
                filtered_results.append((doc,score))

        return filtered_results
