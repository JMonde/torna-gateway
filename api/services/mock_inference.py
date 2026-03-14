"""Mock inference service for local development."""

import asyncio
import time
import random
from typing import AsyncGenerator, Dict, Any, List, Optional
from datetime import datetime

from api.core.exceptions import InferenceException


class MockInferenceService:
    """Mock LLM inference service for local development."""

    def __init__(self):
        self.model_latency_ms = {
            "mistral-7b": (500, 800),
            "llama-13b": (700, 1200),
            "mixtral-8x7b": (1000, 1500),
            "gpt-3.5-turbo": (300, 600),
            "gpt-4": (800, 1500),
            "claude-3-haiku": (400, 700),
            "claude-3-sonnet": (600, 1000),
        }
        self.token_generation_delay = 0.05  # 50ms per token

    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count from text (rough approximation)."""
        # Rough estimate: 1 token ≈ 4 characters in English
        return max(1, len(text) // 4)

    def _generate_mock_response(self, messages: List[Dict], model: str) -> str:
        """Generate a mock response based on the input."""
        last_message = messages[-1].get("content", "") if messages else ""
        
        # Generate contextual mock responses
        responses = {
            "hello": "Hello! I'm an AI assistant powered by Torna Gateway. How can I help you today?",
            "help": "I'd be happy to help! I'm a mock AI assistant running in development mode. In production, I would be connected to a real LLM like Mistral, Llama, or GPT-4.",
            "transformers": "Transformers are a type of neural network architecture that uses self-attention mechanisms. They revolutionized NLP and are the foundation of modern LLMs like GPT, BERT, and T5. Key features include:\n\n1. **Self-Attention**: Allows the model to weigh the importance of different words in a sequence.\n2. **Parallel Processing**: Unlike RNNs, transformers can process entire sequences in parallel.\n3. **Positional Encoding**: Adds information about token positions since transformers have no inherent notion of sequence order.\n4. **Encoder-Decoder Architecture**: Enables tasks like translation and summarization.\n\nTransformers power most state-of-the-art language models today!",
            "python": "Python is a high-level, interpreted programming language known for its simplicity and readability. It's widely used in:\n\n1. **Web Development**: Django, Flask, FastAPI\n2. **Data Science**: pandas, NumPy, scikit-learn\n3. **Machine Learning**: TensorFlow, PyTorch\n4. **Automation**: Scripting and task automation\n5. **API Development**: Building RESTful services\n\nPython's clean syntax and extensive ecosystem make it ideal for both beginners and experts!",
        }
        
        # Check for keyword matches
        last_message_lower = last_message.lower()
        for keyword, response in responses.items():
            if keyword in last_message_lower:
                return response
        
        # Default generic response
        return f"I received your message: \"{last_message[:100]}...\" \n\nThis is a mock response from Torna Gateway's development mode. In production, this would be a real AI-generated response from the {model} model.\n\nThe mock service simulates:\n- Realistic latency ({self.model_latency_ms.get(model, (500, 1000))[0]}-{self.model_latency_ms.get(model, (500, 1000))[1]}ms)\n- Token streaming\n- Token counting\n\nAsk me about transformers, Python, or say hello for more specific responses!"

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        stream: bool = False,
        **kwargs,
    ) -> Dict[str, Any]:
        """Generate a chat completion."""
        start_time = time.time()
        
        # Simulate latency
        latency_range = self.model_latency_ms.get(model, (500, 1000))
        await asyncio.sleep(random.uniform(*latency_range) / 1000)
        
        # Generate response
        response_text = self._generate_mock_response(messages, model)
        
        # Truncate if needed
        response_tokens = self._estimate_tokens(response_text)
        if response_tokens > max_tokens:
            response_text = " ".join(response_text.split()[: max_tokens * 3])
            response_tokens = self._estimate_tokens(response_text)
        
        input_tokens = sum(self._estimate_tokens(m.get("content", "")) for m in messages)
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        return {
            "id": f"chatcmpl-mock-{int(time.time())}",
            "object": "chat.completion",
            "created": int(datetime.now().timestamp()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": response_text,
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": input_tokens,
                "completion_tokens": response_tokens,
                "total_tokens": input_tokens + response_tokens,
            },
            "_mock_latency_ms": latency_ms,
        }

    async def chat_completion_stream(
        self,
        messages: List[Dict[str, Any]],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        **kwargs,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Stream a chat completion."""
        start_time = time.time()
        
        # Generate full response first
        response_text = self._generate_mock_response(messages, model)
        
        # Truncate if needed
        words = response_text.split()
        if len(words) > max_tokens * 3:
            words = words[: max_tokens * 3]
            response_text = " ".join(words)
        
        input_tokens = sum(self._estimate_tokens(m.get("content", "")) for m in messages)
        
        # Generate completion ID
        completion_id = f"chatcmpl-mock-{int(time.time())}"
        created = int(datetime.now().timestamp())
        
        # Simulate initial latency
        latency_range = self.model_latency_ms.get(model, (500, 1000))
        await asyncio.sleep(random.uniform(*latency_range) / 1000)
        
        # Send initial chunk with role
        yield {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"role": "assistant"},
                    "finish_reason": None,
                }
            ],
        }
        
        # Stream content word by word (simulating tokens)
        words = response_text.split()
        for i, word in enumerate(words):
            await asyncio.sleep(self.token_generation_delay)
            
            yield {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "delta": {"content": word + (" " if i < len(words) - 1 else "")},
                        "finish_reason": None,
                    }
                ],
            }
        
        # Send final chunk
        response_tokens = self._estimate_tokens(response_text)
        yield {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "delta": {},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": input_tokens,
                "completion_tokens": response_tokens,
                "total_tokens": input_tokens + response_tokens,
            },
        }

    async def embeddings(
        self,
        input: str | List[str],
        model: str,
        **kwargs,
    ) -> Dict[str, Any]:
        """Generate embeddings (mock)."""
        # Simulate latency
        await asyncio.sleep(random.uniform(100, 300) / 1000)
        
        # Handle single or batch input
        if isinstance(input, str):
            inputs = [input]
        else:
            inputs = input
        
        # Generate random embeddings (1536 dimensions like OpenAI)
        data = []
        total_tokens = 0
        for i, text in enumerate(inputs):
            tokens = self._estimate_tokens(text)
            total_tokens += tokens
            # Generate deterministic random embedding based on text
            random.seed(hash(text) % 2**32)
            embedding = [random.gauss(0, 1) for _ in range(1536)]
            # Normalize
            norm = sum(x**2 for x in embedding) ** 0.5
            embedding = [x / norm for x in embedding]
            
            data.append({
                "object": "embedding",
                "index": i,
                "embedding": embedding,
            })
        
        return {
            "object": "list",
            "data": data,
            "model": model,
            "usage": {
                "prompt_tokens": total_tokens,
                "total_tokens": total_tokens,
            },
        }


# Global mock inference service instance
mock_inference_service = MockInferenceService()
