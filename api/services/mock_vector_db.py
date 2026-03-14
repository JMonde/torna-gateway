"""Mock vector database service for local development."""

import asyncio
import math
import random
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass


@dataclass
class VectorDocument:
    """Vector document for similarity search."""

    id: str
    embedding: List[float]
    content: str
    metadata: Dict[str, Any]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Calculate cosine similarity between two vectors."""
    dot_product = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    
    if norm_a == 0 or norm_b == 0:
        return 0.0
    
    return dot_product / (norm_a * norm_b)


class MockVectorDBService:
    """Mock vector database service for local development."""

    def __init__(self, dimension: int = 1536):
        self.dimension = dimension
        self._documents: Dict[str, VectorDocument] = {}
        self._lock = asyncio.Lock()

    async def add_document(
        self,
        doc_id: str,
        embedding: List[float],
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Add a document to the vector store."""
        async with self._lock:
            self._documents[doc_id] = VectorDocument(
                id=doc_id,
                embedding=embedding,
                content=content,
                metadata=metadata or {},
            )
        return doc_id

    async def delete_document(self, doc_id: str) -> bool:
        """Delete a document from the vector store."""
        async with self._lock:
            if doc_id in self._documents:
                del self._documents[doc_id]
                return True
        return False

    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[Tuple[str, float, str, Dict[str, Any]]]:
        """Search for similar documents.
        
        Returns:
            List of tuples: (doc_id, score, content, metadata)
        """
        async with self._lock:
            if not self._documents:
                return []
            
            # Calculate similarities
            similarities = []
            for doc_id, doc in self._documents.items():
                # Apply metadata filter if provided
                if filter_metadata:
                    match = all(
                        doc.metadata.get(k) == v
                        for k, v in filter_metadata.items()
                    )
                    if not match:
                        continue
                
                score = cosine_similarity(query_embedding, doc.embedding)
                similarities.append((doc_id, score, doc.content, doc.metadata))
            
            # Sort by similarity (descending)
            similarities.sort(key=lambda x: x[1], reverse=True)
            
            # Return top_k results
            return similarities[:top_k]

    async def get_document_count(self) -> int:
        """Get total number of documents."""
        async with self._lock:
            return len(self._documents)

    def generate_mock_embedding(self, text: str) -> List[float]:
        """Generate a deterministic mock embedding from text."""
        # Use text hash to generate deterministic random embedding
        random.seed(hash(text) % 2**32)
        embedding = [random.gauss(0, 1) for _ in range(self.dimension)]
        
        # Normalize
        norm = math.sqrt(sum(x * x for x in embedding))
        if norm > 0:
            embedding = [x / norm for x in embedding]
        
        return embedding

    async def clear(self):
        """Clear all documents."""
        async with self._lock:
            self._documents.clear()


# Global mock vector DB service instance
mock_vector_db_service = MockVectorDBService()
