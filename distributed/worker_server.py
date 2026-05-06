import sys
import time
import threading
from pathlib import Path
from fastapi import FastAPI
from pydantic import BaseModel
import os

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from rag.retriever import ChromaRetriever
from llm.inference import generate_answer


app = FastAPI(title="Distributed RAG Worker Node")

retriever = ChromaRetriever(top_k=3)

worker_id = os.getenv("WORKER_ID", "worker-local")
ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
max_capacity = int(os.getenv("WORKER_CAPACITY", "1"))

active_requests = 0
completed_requests = 0
failed_requests = 0
total_latency = 0.0
lock = threading.Lock()


class ProcessRequest(BaseModel):
    task_id: str
    query: str


@app.get("/health")
def health():
    return {
        "status": "alive",
        "worker_id": worker_id,
        "ollama_url": ollama_url,
        "max_capacity": max_capacity,
    }

@app.get("/metrics")
def metrics():
    with lock:
        avg_latency = 0.0 if completed_requests == 0 else total_latency / completed_requests
        utilization = active_requests / max_capacity if max_capacity > 0 else 0

        return {
            "worker_id": worker_id,
            "active_requests": active_requests,
            "max_capacity": max_capacity,
            "utilization": utilization,
            "completed_requests": completed_requests,
            "failed_requests": failed_requests,
            "avg_latency": avg_latency,
        }

@app.post("/process")
def process_task(request: ProcessRequest):
    global active_requests, completed_requests, failed_requests, total_latency

    start_time = time.time()

    with lock:
        active_requests += 1

    try:
        print(f"[{worker_id}] START task {request.task_id[:6]}")

        retrieved_chunks = retriever.retrieve(request.query)

        mode = "rag" if retrieved_chunks else "fallback"

        answer = generate_answer(
            query=request.query,
            retrieved_chunks=retrieved_chunks,
            mode=mode,
            base_url=ollama_url,
        )

        latency = time.time() - start_time

        with lock:
            completed_requests += 1
            total_latency += latency

        print(f"[{worker_id}] DONE task {request.task_id[:6]} ({latency:.2f}s)")

        return {
            "success": True,
            "task_id": request.task_id,
            "worker_id": worker_id,
            "answer": answer,
            "latency": latency,
        }

    except Exception as error:
        latency = time.time() - start_time

        with lock:
            failed_requests += 1

        print(f"[{worker_id}] FAILED task {request.task_id[:6]} | {error}")

        return {
            "success": False,
            "task_id": request.task_id,
            "worker_id": worker_id,
            "error": str(error),
            "latency": latency,
        }

    finally:
        with lock:
            active_requests -= 1