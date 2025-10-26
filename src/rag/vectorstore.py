from typing import List, Tuple, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import logging

from ..rag.chunker import chunk_text

# Logger setup
logger = logging.getLogger("SimpleRAGRetriever")
logger.setLevel(logging.DEBUG)
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter("[%(levelname)s] %(asctime)s - %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)


class SimpleRAGRetriever:
    """
    Production-ready TF-IDF retriever for RAG pipelines.
    Use build(corpus_list) then retrieve(query, top_k).
    """

    def __init__(self):
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.embeddings = None
        self.corpus: List[str] = []

    def build(self, corpus: List[str], chunk_size: int = 1000):
        """
        Build TF-IDF embeddings from a list of documents.
        Optionally splits documents into smaller chunks for better retrieval.
        """
        chunks = []
        for doc in corpus:
            chunks.extend(chunk_text(doc, max_chars=chunk_size))
        self.corpus = chunks

        if not self.corpus:
            self.vectorizer = None
            self.embeddings = None
            logger.debug("Empty corpus provided to retriever build.")
            return

        self.vectorizer = TfidfVectorizer(
            stop_words="english", lowercase=True, max_features=5000
        )
        self.embeddings = self.vectorizer.fit_transform(self.corpus)
        logger.debug(f"Built retriever for {len(self.corpus)} chunks/documents.")

    def retrieve(
        self,
        query: str,
        top_k: int = 3,
        min_similarity: float = 0.0
    ) -> List[Tuple[int, str, float]]:
        """
        Retrieve top_k relevant chunks for the given query.
        Returns a list of tuples: (index, text, similarity)
        """
        if not query:
            logger.debug("Empty query provided.")
            return []

        if self.vectorizer is None or self.embeddings is None or not self.corpus:
            logger.debug("Retriever called with empty state.")
            return []

        qv = self.vectorizer.transform([query])
        sims = cosine_similarity(qv, self.embeddings)[0]
        idxs = np.argsort(-sims)[:top_k]
        results = [
            (int(i), self.corpus[i], float(sims[i]))
            for i in idxs if sims[i] >= min_similarity
        ]

        logger.debug(f"Retriever returning {len(results)} results for query: '{query}'")
        return results
