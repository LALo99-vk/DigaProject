from typing import List, Tuple
from .vectorstore import SimpleRAGRetriever
import logging

logger = logging.getLogger("InMemoryStore")
logger.setLevel(logging.DEBUG)
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter("[%(levelname)s] %(asctime)s - %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)


class InMemoryStore:
    """
    Simple in-memory document store with TF-IDF retrieval.
    """
    def __init__(self):
        self.corpus: List[str] = []
        self.retriever = SimpleRAGRetriever()

    def add_documents(self, docs: List[str]):
        if not docs:
            logger.debug("No documents provided to add.")
            return
        self.corpus.extend(docs)
        self.retriever.build(self.corpus)
        logger.debug(f"Added {len(docs)} documents. Total corpus size: {len(self.corpus)}")

    def query(
        self, 
        q: str, 
        top_k: int = 3, 
        min_similarity: float = 0.0
    ) -> List[Tuple[str, float]]:
        """
        Query the in-memory store.
        Returns a list of (document_text, similarity_score)
        """
        if not q:
            logger.debug("Empty query provided.")
            return []

        results = self.retriever.retrieve(q, top_k=top_k, min_similarity=min_similarity)
        final_results = [(text, score) for _, text, score in results]
        logger.debug(f"Query returned {len(final_results)} results for: '{q}'")
        return final_results
