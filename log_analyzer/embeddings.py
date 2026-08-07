"""Embedding providers.

Primary path: AWS Bedrock Titan embeddings (amazon.titan-embed-text-v1),
used once AWS credentials are supplied. Fallback path: a local TF-IDF
vectorizer, so the app is fully runnable/testable before any AWS keys are
provided. Both expose the LangChain Embeddings-style interface
(embed_documents / embed_query) so they are interchangeable with FAISS.
"""
import json
from typing import List

import numpy as np


class BedrockEmbeddings:
    """Thin wrapper around Bedrock's embedding models via boto3."""

    def __init__(self, session, model_id: str):
        self._client = session.client("bedrock-runtime")
        self._model_id = model_id

    def _embed_one(self, text: str) -> List[float]:
        body = json.dumps({"inputText": text[:8000]})
        response = self._client.invoke_model(
            modelId=self._model_id,
            body=body,
            accept="application/json",
            contentType="application/json",
        )
        payload = json.loads(response["body"].read())
        return payload["embedding"]

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed_one(text) for text in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed_one(text)


class LocalTfidfEmbeddings:
    """Offline fallback embedding provider - no AWS credentials required.

    Fit once on the document's own chunks (ingestion time) and reused for
    query-time embedding, so retrieval works without any external API.
    """

    def __init__(self):
        from sklearn.feature_extraction.text import TfidfVectorizer

        self._vectorizer = TfidfVectorizer(max_features=4096)
        self._fitted = False

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        matrix = self._vectorizer.fit_transform(texts)
        self._fitted = True
        return matrix.toarray().astype(np.float32).tolist()

    def embed_query(self, text: str) -> List[float]:
        if not self._fitted:
            raise RuntimeError("LocalTfidfEmbeddings must embed documents before queries.")
        vector = self._vectorizer.transform([text])
        return vector.toarray().astype(np.float32)[0].tolist()


def get_embedding_provider(aws_session=None, model_id: str = "amazon.titan-embed-text-v1"):
    if aws_session is not None:
        return BedrockEmbeddings(aws_session, model_id)
    return LocalTfidfEmbeddings()
