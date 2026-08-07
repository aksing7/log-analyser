"""A minimal FAISS-backed vector store for log-chunk retrieval."""
from dataclasses import dataclass, field
from typing import List

import faiss
import numpy as np


@dataclass
class VectorStore:
    embedding_provider: object
    texts: List[str] = field(default_factory=list)
    _index: "faiss.Index" = field(default=None, init=False, repr=False)

    def build(self, texts: List[str]) -> None:
        self.texts = texts
        vectors = np.array(self.embedding_provider.embed_documents(texts), dtype=np.float32)
        dimension = vectors.shape[1]
        self._index = faiss.IndexFlatL2(dimension)
        self._index.add(vectors)

    def similarity_search(self, query: str, k: int = 4) -> List[str]:
        if self._index is None or not self.texts:
            return []
        k = min(k, len(self.texts))
        query_vector = np.array([self.embedding_provider.embed_query(query)], dtype=np.float32)
        _, indices = self._index.search(query_vector, k)
        return [self.texts[i] for i in indices[0] if 0 <= i < len(self.texts)]
