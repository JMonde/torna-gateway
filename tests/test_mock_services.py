"""Tests for mock services."""

import pytest
import asyncio

from api.services.mock_inference import MockInferenceService
from api.services.mock_vector_db import MockVectorDBService, cosine_similarity
from api.services.mock_queue import MockQueueService
from api.services.mock_gpu_workers import MockGPUWorkerService


@pytest.fixture
def mock_inference():
    """Create mock inference service."""
    return MockInferenceService()


@pytest.fixture
def mock_vector_db():
    """Create mock vector DB service."""
    return MockVectorDBService()


@pytest.fixture
def mock_queue():
    """Create mock queue service."""
    return MockQueueService()


@pytest.fixture
def mock_gpu_workers():
    """Create mock GPU worker service."""
    return MockGPUWorkerService()


class TestMockInferenceService:
    """Tests for mock inference service."""

    @pytest.mark.asyncio
    async def test_chat_completion(self, mock_inference):
        """Test non-streaming chat completion."""
        response = await mock_inference.chat_completion(
            messages=[{"role": "user", "content": "Hello"}],
            model="mistral-7b",
        )
        
        assert "choices" in response
        assert len(response["choices"]) > 0
        assert "message" in response["choices"][0]
        assert "usage" in response
        assert response["choices"][0]["message"]["role"] == "assistant"

    @pytest.mark.asyncio
    async def test_chat_completion_stream(self, mock_inference):
        """Test streaming chat completion."""
        chunks = []
        async for chunk in mock_inference.chat_completion_stream(
            messages=[{"role": "user", "content": "Hello"}],
            model="mistral-7b",
        ):
            chunks.append(chunk)
        
        assert len(chunks) > 1
        assert chunks[0]["choices"][0]["delta"].get("role") == "assistant"

    @pytest.mark.asyncio
    async def test_embeddings(self, mock_inference):
        """Test embedding generation."""
        response = await mock_inference.embeddings(
            input="Hello world",
            model="text-embedding-ada-002",
        )
        
        assert "data" in response
        assert len(response["data"]) > 0
        assert len(response["data"][0]["embedding"]) == 1536

    @pytest.mark.asyncio
    async def test_token_estimation(self, mock_inference):
        """Test token estimation."""
        tokens = mock_inference._estimate_tokens("Hello world, this is a test")
        assert tokens > 0


class TestMockVectorDBService:
    """Tests for mock vector DB service."""

    @pytest.mark.asyncio
    async def test_add_document(self, mock_vector_db):
        """Test adding a document."""
        embedding = mock_vector_db.generate_mock_embedding("test content")
        doc_id = await mock_vector_db.add_document(
            doc_id="test-1",
            embedding=embedding,
            content="test content",
            metadata={"source": "test"},
        )
        
        assert doc_id == "test-1"

    @pytest.mark.asyncio
    async def test_search(self, mock_vector_db):
        """Test vector search."""
        # Add documents
        for i in range(3):
            embedding = mock_vector_db.generate_mock_embedding(f"content {i}")
            await mock_vector_db.add_document(
                doc_id=f"doc-{i}",
                embedding=embedding,
                content=f"content {i}",
            )
        
        # Search
        query_embedding = mock_vector_db.generate_mock_embedding("content 0")
        results = await mock_vector_db.search(query_embedding, top_k=2)
        
        assert len(results) <= 2
        assert all(len(r) == 4 for r in results)  # (id, score, content, metadata)

    @pytest.mark.asyncio
    async def test_delete_document(self, mock_vector_db):
        """Test deleting a document."""
        embedding = mock_vector_db.generate_mock_embedding("test")
        await mock_vector_db.add_document("test-1", embedding, "test")
        
        result = await mock_vector_db.delete_document("test-1")
        assert result is True
        
        result = await mock_vector_db.delete_document("nonexistent")
        assert result is False

    @pytest.mark.asyncio
    async def test_get_document_count(self, mock_vector_db):
        """Test getting document count."""
        assert await mock_vector_db.get_document_count() == 0
        
        embedding = mock_vector_db.generate_mock_embedding("test")
        await mock_vector_db.add_document("test-1", embedding, "test")
        
        assert await mock_vector_db.get_document_count() == 1


class TestCosineSimilarity:
    """Tests for cosine similarity function."""

    def test_identical_vectors(self):
        """Test similarity of identical vectors."""
        vec = [1.0, 0.0, 0.0]
        similarity = cosine_similarity(vec, vec)
        assert abs(similarity - 1.0) < 0.0001

    def test_orthogonal_vectors(self):
        """Test similarity of orthogonal vectors."""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [0.0, 1.0, 0.0]
        similarity = cosine_similarity(vec1, vec2)
        assert abs(similarity) < 0.0001

    def test_opposite_vectors(self):
        """Test similarity of opposite vectors."""
        vec1 = [1.0, 0.0, 0.0]
        vec2 = [-1.0, 0.0, 0.0]
        similarity = cosine_similarity(vec1, vec2)
        assert abs(similarity + 1.0) < 0.0001


class TestMockQueueService:
    """Tests for mock queue service."""

    @pytest.mark.asyncio
    async def test_enqueue_job(self, mock_queue):
        """Test enqueueing a job."""
        job = await mock_queue.enqueue(
            job_type="test_job",
            payload={"data": "test"},
        )
        
        assert job.job_type == "test_job"
        assert job.payload["data"] == "test"

    @pytest.mark.asyncio
    async def test_job_handler(self, mock_queue):
        """Test job handler execution."""
        async def test_handler(payload):
            return {"result": payload["data"]}
        
        mock_queue.register_handler("test_job", test_handler)
        
        job = await mock_queue.enqueue(
            job_type="test_job",
            payload={"data": "test"},
        )
        
        # Wait for processing
        await asyncio.sleep(0.5)
        
        status = await mock_queue.get_job_status(job.id)
        assert status is not None

    @pytest.mark.asyncio
    async def test_queue_stats(self, mock_queue):
        """Test queue statistics."""
        stats = mock_queue.get_queue_stats()
        assert "default" in stats
        assert "high_priority" in stats
        assert "low_priority" in stats


class TestMockGPUWorkerService:
    """Tests for mock GPU worker service."""

    def test_get_all_workers(self, mock_gpu_workers):
        """Test getting all workers."""
        workers = mock_gpu_workers.get_all_workers()
        assert len(workers) > 0

    def test_get_available_models(self, mock_gpu_workers):
        """Test getting available models."""
        models = mock_gpu_workers.get_available_models()
        assert len(models) > 0

    def test_get_stats(self, mock_gpu_workers):
        """Test getting worker stats."""
        stats = mock_gpu_workers.get_stats()
        assert "total_workers" in stats
        assert "idle_workers" in stats
        assert "busy_workers" in stats
