import random
import sys
import threading
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from llm.inference import generate_answer
from rag.retriever import ChromaRetriever


class GPUWorker:
    def __init__(self, worker_id, max_capacity=2, failure_rate=0.0):
        self.worker_id = worker_id
        self.max_capacity = max_capacity
        self.failure_rate = failure_rate
        self.is_alive = True

        self.completed_requests = 0
        self.failed_requests = 0
        self.active_requests = 0
        self.total_latency = 0.0

        self._lock = threading.Lock()
        self.retriever = ChromaRetriever(top_k=3)

    def can_accept_request(self):
        with self._lock:
            return self.is_alive and self.active_requests < self.max_capacity

    def process(self, task):
        with self._lock:
            if not self.is_alive:
                print(f"[{self.worker_id}] ❌ DEAD")
                return False, None
            if self.active_requests >= self.max_capacity:
                print(f"[{self.worker_id}] ⚠️ FULL")
                return False, None
            self.active_requests += 1

        print(f"[{self.worker_id}] ▶️ START task {task.task_id[:6]}")
        start = time.time()

        try:
            if random.random() < self.failure_rate:
                raise RuntimeError("simulated worker failure")

            retrieved_chunks = self.retriever.retrieve(task.query)
            mode = "rag" if retrieved_chunks else "fallback"
            answer = generate_answer(task.query, retrieved_chunks, mode=mode)

            latency = time.time() - start

            with self._lock:
                self.completed_requests += 1
                self.total_latency += latency

            print(f"[{self.worker_id}] ✅ DONE task {task.task_id[:6]} ({latency:.2f}s)")
            return True, {
                "answer": answer,
                "latency": latency,
                "worker_id": self.worker_id,
                "task_id": task.task_id,
            }

        except Exception as error:
            latency = time.time() - start
            with self._lock:
                self.failed_requests += 1
            print(f"[{self.worker_id}] ❌ FAILED task {task.task_id[:6]} ({latency:.2f}s) | {error}")
            return False, None

        finally:
            with self._lock:
                self.active_requests -= 1

    def recover(self):
        with self._lock:
            self.is_alive = True

    def utilization(self):
        with self._lock:
            return self.active_requests / self.max_capacity

    def average_latency(self):
        with self._lock:
            if self.completed_requests == 0:
                return 0.0
            return self.total_latency / self.completed_requests

    def snapshot(self):
        with self._lock:
            avg_latency = 0.0 if self.completed_requests == 0 else self.total_latency / self.completed_requests
            return {
                "worker_id": self.worker_id,
                "alive": self.is_alive,
                "active": self.active_requests,
                "capacity": self.max_capacity,
                "completed": self.completed_requests,
                "failed": self.failed_requests,
                "avg_latency": avg_latency,
            }
