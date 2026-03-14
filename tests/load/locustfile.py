"""Locust load testing script for Torna Gateway."""

from locust import HttpUser, task, between, events
import json
import random
import time


class APIUser(HttpUser):
    """Simulated API user for load testing."""
    
    wait_time = between(1, 3)
    
    def on_start(self):
        """Called when a user starts."""
        # Login and get API key
        self.api_key = None
        
        # Try to login with demo account
        try:
            response = self.client.post(
                "/api/v1/auth/login",
                json={
                    "email": "demo@torna.dev",
                    "password": "demo123456",
                },
            )
            if response.status_code == 200:
                tokens = response.json()
                self.client.headers["Authorization"] = f"Bearer {tokens['access_token']}"
                
                # Get API keys
                response = self.client.get("/api/v1/api-keys")
                if response.status_code == 200:
                    api_keys = response.json()
                    if api_keys:
                        self.api_key = api_keys[0]["key_prefix"]
        except Exception:
            pass
    
    @task(3)
    def chat_completion(self):
        """Test chat completion endpoint."""
        messages = [
            {"role": "user", "content": "Hello, how are you?"},
            {"role": "user", "content": "Explain what transformers are"},
            {"role": "user", "content": "Write a short poem about AI"},
            {"role": "user", "content": "What is Python?"},
        ]
        
        self.client.post(
            "/v1/chat/completions",
            json={
                "model": "mistral-7b",
                "messages": [random.choice(messages)],
                "temperature": 0.7,
                "max_tokens": 100,
            },
            headers={"X-API-Key": "sk-test"} if self.api_key else {},
            name="/v1/chat/completions",
        )
    
    @task(2)
    def list_models(self):
        """Test listing models."""
        self.client.get(
            "/v1/models",
            headers={"X-API-Key": "sk-test"} if self.api_key else {},
            name="/v1/models",
        )
    
    @task(1)
    def health_check(self):
        """Test health endpoint."""
        self.client.get("/health", name="/health")
    
    @task(1)
    def system_status(self):
        """Test system status endpoint."""
        self.client.get("/api/v1/system/status", name="/api/v1/system/status")


class StreamingUser(HttpUser):
    """Simulated user for testing streaming endpoints."""
    
    wait_time = between(3, 6)
    
    @task
    def streaming_chat(self):
        """Test streaming chat completion."""
        self.client.post(
            "/v1/chat/completions",
            json={
                "model": "mistral-7b",
                "messages": [{"role": "user", "content": "Tell me a story"}],
                "stream": True,
            },
            headers={"X-API-Key": "sk-test"},
            name="/v1/chat/completions (stream)",
        )


@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Called when load test starts."""
    print("\n🚀 Starting load test for Torna Gateway")
    print(f"📍 Target: {environment.host}")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Called when load test stops."""
    print("\n✅ Load test completed")
    
    # Print summary
    stats = environment.stats
    print(f"\n📊 Results Summary:")
    print(f"   Total Requests: {stats.total.num_requests}")
    print(f"   Failed Requests: {stats.total.num_failures}")
    print(f"   Average Response Time: {stats.total.avg_response_time:.2f}ms")
    print(f"   Requests/sec: {stats.total.current_rps:.2f}")


if __name__ == "__main__":
    import os
    os.system("locust -f tests/load/locustfile.py --host=http://localhost:8000")
