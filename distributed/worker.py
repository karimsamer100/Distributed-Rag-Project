import time
import random
import sys
from pathlib import Path

# Add project root to path for imports
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from rag.retriever import ChromaRetriever
from llm.inference import generate_answer

class GPUWorker:
    def __init__(self, worker_id, max_capacity, failure_rate=0.0):
        self.worker_id = worker_id
        self.max_capacity = max_capacity
        self.failure_rate = failure_rate

        self.is_alive = True

        self.completed_requests = 0
        self.failed_requests = 0
        self.active_requests = 0

        self.total_latency = 0
        
        # Initialize retriever
        self.retriever = ChromaRetriever(top_k=3)

    def can_accept_request(self) -> bool:
        return self.is_alive and self.active_requests < self.max_capacity

    def process(self, task):
        """
        Process a RAG task:
        1. Retrieve context
        2. Generate answer
        3. Return results
        """
        if not self.is_alive:
            return False, None

        if self.active_requests >= self.max_capacity:
            return False, None

        self.active_requests += 1
        start = time.time()

        try:
            # 1. Simulate hardware/network failure
            if random.random() < self.failure_rate:
                self.failed_requests += 1
                self.is_alive = False
                return False, None

            print(f"[Worker {self.worker_id}] Retrieving context for: {task.query[:30]}...")
            
            # 2. RAG Retrieval
            retrieved_chunks = self.retriever.retrieve(task.query)
            
            # 3. LLM Inference
            # Determine mode based on similarity (simple logic: use RAG if chunks exist)
            mode = "rag" if retrieved_chunks else "fallback"
            
            print(f"[Worker {self.worker_id}] Generating answer (mode: {mode})...")
            answer = generate_answer(task.query, retrieved_chunks, mode=mode)

            latency = time.time() - start
            self.total_latency += latency
            self.completed_requests += 1

            return True, {
                "answer": answer,
                "latency": latency,
                "worker_id": self.worker_id,
                "chunks": retrieved_chunks
            }

        except Exception as e:
            print(f"[Worker {self.worker_id}] ERROR: {e}")
            self.failed_requests += 1
            return False, str(e)
            
        finally:
            self.active_requests -= 1

    def recover(self):
        self.is_alive = True

    def utilization(self) -> float:
        return self.active_requests / self.max_capacity

    def average_latency(self):
        if self.completed_requests == 0:
            return 0
        return self.total_latency / self.completed_requests