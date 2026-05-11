import random
import sys
import threading
import time
import requests
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from llm.inference import generate_answer
from rag.retriever import ChromaRetriever


class GPUWorker:
    def __init__(self, worker_id, max_capacity=2, failure_rate=0.0, llm_url=None, on_status_change=None):
        self.worker_id = worker_id
        self.max_capacity = max_capacity
        self.failure_rate = failure_rate
        self.is_alive = True
        self.on_status_change = on_status_change # Callback for failure detection

        self.completed_requests = 0
        self.failed_requests = 0
        self.active_requests = 0
        self.total_latency = 0.0

        self._lock = threading.Lock()
        self.retriever = ChromaRetriever(top_k=3)
        
        if not llm_url:
            raise ValueError(f"Worker {worker_id} must be initialized with an llm_url.")
        self.llm_url = llm_url

        # Heartbeat settings
        self.stop_heartbeat = False
        self.heartbeat_thread = None

    def start_heartbeat(self, interval=5):
        """Starts a background thread to check if the Ollama server is alive."""
        self.stop_heartbeat = False
        self.heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop, 
            args=(interval,), 
            name=f"Heartbeat-{self.worker_id}",
            daemon=True
        )
        self.heartbeat_thread.start()

    def _heartbeat_loop(self, interval):
        """Pings the Ollama server periodically."""
        while not self.stop_heartbeat:
            try:
                # We use the Ngrok bypass header here too
                headers = {'ngrok-skip-browser-warning': 'true'}
                response = requests.get(f"{self.llm_url}/api/tags", headers=headers, timeout=3)
                
                if response.status_code == 200:
                    if not self.is_alive:
                        print(f"[{self.worker_id}] 🟢 RECOVERED (Connection Restored)")
                    self.is_alive = True
                else:
                    if self.is_alive:
                        print(f"[{self.worker_id}] 🔴 OFFLINE (HTTP {response.status_code})")
                        if self.on_status_change:
                            self.on_status_change(self.worker_id, False)
                    self.is_alive = False
            except Exception:
                if self.is_alive:
                    print(f"[{self.worker_id}] 🔴 OFFLINE (Connection Lost)")
                    if self.on_status_change:
                        self.on_status_change(self.worker_id, False)
                self.is_alive = False
            
            time.sleep(interval)

    def try_acquire_slot(self):
        with self._lock:
            if self.is_alive and self.active_requests < self.max_capacity:
                self.active_requests += 1
                return True
            return False

    def process(self, task):
        with self._lock:
            if not self.is_alive:
                print(f"[{self.worker_id}] ❌ DEAD")
                self.active_requests -= 1
                return False, None

        print(f"[{self.worker_id}] ▶️ START task {task.task_id[:6]}")
        start = time.time()

        try:
            if random.random() < self.failure_rate:
                raise RuntimeError("simulated worker failure")

            retrieved_chunks = self.retriever.retrieve(task.query)

            # Decide whether to use RAG or fallback based on similarity score
            SIMILARITY_THRESHOLD = 0.45

            mode = "fallback"

            if retrieved_chunks:
                best_score = retrieved_chunks[0].get("similarity_score", 0)

                if best_score >= SIMILARITY_THRESHOLD:
                    mode = "rag"

            print(f"[{self.worker_id}] 🤖 Generation mode: {mode}")

            answer = generate_answer(
                task.query,
                retrieved_chunks if mode == "rag" else None,
                mode=mode,
                base_url=self.llm_url
            )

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
                if self.is_alive:
                    if self.on_status_change:
                        self.on_status_change(self.worker_id, False)
                self.is_alive = False
            
            print(f"[{self.worker_id}] ❌ FAILED task {task.task_id[:6]} ({latency:.2f}s) | {error}")
            return False, None

        finally:
            with self._lock:
                self.active_requests -= 1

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
