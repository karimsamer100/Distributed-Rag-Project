<div align="center">

<img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
<img src="https://img.shields.io/badge/ChromaDB-FF6F00?style=for-the-badge&logo=databricks&logoColor=white"/>
<img src="https://img.shields.io/badge/Ollama-000000?style=for-the-badge&logo=ollama&logoColor=white"/>
<img src="https://img.shields.io/badge/Ngrok-1F1E37?style=for-the-badge&logo=ngrok&logoColor=white"/>

<br/><br/>

# Distributed RAG System
### Efficient Load Balancing & Ai Nodes  Task Distribution for 1000+ Concurrent LLM Requests

*CSE354: Distributed Computing — Ain Shams University, Faculty of Engineering*

<br/>

```
User Requests → Master Scheduler → Load Balancer → Remote AI Nodes Workers → RAG + LLM → Response
```

</div>

---

## Overview

This project implements a  **distributed computing system** capable of handling **1000+ concurrent AI inference requests**. Each request flows through an intelligent load balancer, gets queued safely, is dispatched to a remote AI Nodes workers, goes through a full **RAG pipeline** backed by ChromaDB, and receives a locally-generated LLM response via Ollama — all with **zero client-level data loss**, even under partial node failure.

The system was built, tested, and benchmarked as a group project for CSE354: Distributed Computing at Ain Shams University.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│              ThreadPoolExecutor · 1000+ generated users load    │
└──────────────────────────┬──────────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      MASTER NODE                                │
│                                                                 │
│   ┌─────────────┐    ┌──────────────┐    ┌──────────────────┐   │
│   │  TaskQueue  │───▶│  Scheduler   │───▶│  Load Balancer  │   │
│   │  (thread-   │    │  (N worker   │    │  · Round Robin   │   │
│   │   safe)     │    │   threads)   │    │  · Least Conn.   │   │
│   └─────────────┘    └──────────────┘    │  · Load-Aware    │   │
│                                          └────────┬─────────┘   │
└───────────────────────────────────────────────────│─────────────┘
                                                    │  HTTP via Ngrok
                           ┌────────────────────────┼──────────────────────┐
                           ▼                        ▼                      ▼
              ┌────────────────┐      ┌─────────────────┐     ┌────────────────┐
              │  Worker Node   │      │  Worker Node    │     │  Worker Node   │
              │   (Mawada)     │      │   (Zeyad)       │     │   (Karim)      │
              │                │      │                 │     │                │
              │ /health        │      │ /health         │     │ /health        │
              │ /metrics       │      │ /metrics        │     │ /metrics       │
              │ /process       │      │ /process        │     │ /process       │
              │                │      │                 │     │                │
              │  ChromaDB      │      │  ChromaDB       │     │  ChromaDB      │
              │  all-MiniLM    │      │  all-MiniLM     │     │  all-MiniLM    │
              │  Ollama LLM    │      │  Ollama LLM     │     │  Ollama LLM    │
              └────────────────┘      └─────────────────┘     └────────────────┘
```

Each worker is **fully self-contained** — it owns its retrieval pipeline, vector store, and LLM runtime. Adding more workers increases inference capacity without touching the master node.

---

## Features

| Feature | Details |
|---|---|
| **Load Balancing** | Round Robin, Least Connections, Load-Aware routing |
| **Task Queue** | Thread-safe producer-consumer queue with configurable max size |
| **Fault Tolerance** | Health Monitoring the master-side RemoteWorker periodically checks each worker’s /health endpoint |
| **RAG Pipeline** | ChromaDB + `sentence-transformers/all-MiniLM-L6-v2` |
| **LLM Inference** | Local Ollama server running `qwen2.5:1.5b` per worker |
| **Monitoring** | Real-time Tkinter dashboard with per-worker metrics |
| **Distribution** | Ngrok tunneling across different physical machines/networks |
| **Scalability** | Tested at 50, 100, 500, and 1000 concurrent requests |

---

## Load Balancing Strategies

```python
# config.py
LOAD_BALANCING_STRATEGY = "load_aware"  # "round_robin" | "least_connections" | "load_aware"
```

**Round Robin** — distributes requests sequentially. Ideal for homogeneous clusters.

**Least Connections** — routes to the worker with the fewest active tasks. Prevents bottlenecks when tasks have variable duration.

**Load-Aware** — selects the worker with the lowest utilization ratio (`active / capacity`). Best for heterogeneous hardware — which is exactly what this project ran on.

---

## RAG Pipeline

```
Raw Documents (CSV)
       │
       ▼
  chunk_documents()          ← 500-char chunks, 80-char overlap
       │
       ▼
  TextEmbedder               ← sentence-transformers/all-MiniLM-L6-v2
       │
       ▼
  ChromaDB Vector Store      ← persistent, local per worker
       │
  At runtime:
       │
  embed_query(user_query)
       │
       ▼
  collection.query(top_k=3)  ← semantic similarity search
       │
       ▼
  build_rag_prompt()   OR   build_fallback_prompt()
       │                            │
       └────────────────┬───────────┘
                        ▼
              Ollama (qwen2.5:1.5b)
                        │
                        ▼
                 Final Answer
```
—
If the best similarity score falls below `0.45`, the system automatically switches to a **fallback prompt** using the model's general knowledge — no context is hallucinated.

---

## Fault Tolerance

The system implements three layers of resilience:

**1. Heartbeat Monitoring**  each `RemoteWorker` pings its `/health` endpoint every 5 seconds. A failed worker is immediately marked `OFFLINE` and removed from the routing pool.

**2. Automated Task Rescue** - when a worker goes offline, `recover_worker_tasks()` scans the `in_progress` map, identifies all orphaned tasks, and requeues them instantly.

**3. Retry Logic** - every task carries a `retry_count` and `max_retries=3`. Tasks that fail are automatically requeued up to 3 times before being dropped (and the client is notified).

```
Worker OFFLINE detected
       │
       ▼
TaskQueue.recover_worker_tasks(worker_id)
       │
       ├── Scan in_progress dict  [O(n) scan]
       ├── task.fail()            [increment retry_count]
       ├── in_progress.pop(tid)
       └── queue.put(task)        [back to pending]
```

---

## Benchmarks

### Strategy Comparison — 50 Concurrent Requests

| Strategy | Completed | Failed | Avg Latency | Throughput | Total Time |
|---|---|---|---|---|---|
| Round Robin | 50/50 | 0 | 13.31s | 1.20 req/s | 40.28s |
| Least Connections | 50/50 | 0 | 15.67s | 0.94 req/s | 53.42s |
| **Load-Aware** | **50/50** | **0** | **12.65s** | **1.11 req/s** | **44.85s** |

### Large-Scale — 1000 Concurrent Requests (Load-Aware)

| Metric | Value |
|---|---|
| Total Requests | 1000 |
| Completed | **1000** |
| Failed (client-level) | **0** |
| Rejected | **0** |
| Avg End-to-End Latency | 12.48s |
| Throughput | 1.50 req/s |
| Total Test Time | 643.23s |

### Round Robin vs. Load-Aware at 1000 Requests

| Metric | Round Robin | Load-Aware | Improvement |
|---|---|---|---|
| Avg Latency | 16.69s | 12.48s | ~25% faster |
| Throughput | 1.18 req/s | 1.50 req/s | ~27% higher |
| Total Time | 846.09s | 643.23s | ~24% shorter |

### Per-Worker Distribution (1000-request run)

| Worker | Completed | Worker-Level Failures | Avg Latency |
|---|---|---|---|
| Mawada | 531 | 1 | 4.66s |
| Zeyad | 404 | 1 | 6.18s |
| Karim | 65 | 0 | 9.80s |

Load-aware routing naturally directed more traffic to faster machines.

---

## Project Structure

```
distributed-rag-project/
│
├── distributed/
│   ├── load_balancer.py      # Round Robin, Least Connections, Load-Aware
│   ├── scheduler.py          # Multi-threaded task dispatcher
│   ├── request_queue.py      # Thread-safe TaskQueue with recovery
│   ├── request_models.py     # Task lifecycle (PENDING→ASSIGNED→COMPLETED)
│   ├── remote_worker.py      # HTTP worker client + heartbeat
│   ├── worker.py             # Local AI Node Worker (for single-machine mode)
│   ├── worker_server.py      # FastAPI worker node server
│   └── run_demo.py           # Quick single-task demo
│
├── rag/
│   ├── retriever.py          # ChromaDB semantic search
│   └── prompt_builder.py     # RAG + fallback prompt construction
│
├── llm/
│   └── inference.py          # Ollama HTTP client
│
├── ingestion/
│   ├── load_data.py          # CSV dataset loader
│   ├── chunking.py           # Overlapping text chunker
│   ├── embedder.py           # sentence-transformers wrapper
│   └── build_index.py        # One-time vector DB builder
│
├── monitoring/
│   ├── metrics.py            # MetricsCollector (workers + scheduler)
│   └── dashboard.py          # Real-time Tkinter dashboard
│
├── tests/
│   ├── test_load_balancer.py
│   ├── test_rag_llm.py
│   ├── chat_rag_llm.py       # Interactive CLI chat
│   ├── testOllama.py
│   └── test_connection.py
│
├── data/
│   ├── raw/                  # distributed_systems_dataset.csv
│   └── vector_store/         # ChromaDB persistent store 
│
├── config.py                 # Workers, strategy, NUM_REQUESTS, threads
├── main.py                   # Entry point — wires everything together
└── requirements.txt
```

---

## Quick Start

### Prerequisites

- Python 3.9+
- [Ollama](https://ollama.ai) installed and running
- `qwen2.5:1.5b` model pulled

```bash
ollama pull qwen2.5:1.5b
```

### Installation

```bash
git clone https://github.com/karimsamer100/Distributed-Rag-Project.git
cd Distributed-Rag-Project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### Build the Vector Index

Run this once before starting the system:

```bash
python ingestion/build_index.py
```

### Configure Workers

Edit `config.py` to point to your worker nodes:

```python
WORKERS = [
    {"id": "worker-1", "url": "https://your-ngrok-url.ngrok-free.dev/", "capacity": 4},
    {"id": "worker-2", "url": "https://another-url.ngrok-free.dev/",    "capacity": 4},
]

LOAD_BALANCING_STRATEGY = "load_aware"   # or "round_robin" / "least_connections"
NUM_REQUESTS            = 50
SCHEDULER_THREADS       = 6
```

### Start a Worker Node (on each machine)

```bash
WORKER_ID=worker-1 OLLAMA_URL=http://localhost:11434 WORKER_CAPACITY=4 \
uvicorn distributed.worker_server:app --host 0.0.0.0 --port 8000
```

Expose it with Ngrok:

```bash
ngrok http 8000
```

### Run the System

```bash
python main.py
```

The real-time monitoring dashboard will open automatically. The experiment runs in a background thread.

---

## Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `LOAD_BALANCING_STRATEGY` | `"round_robin"` | Routing algorithm |
| `NUM_REQUESTS` | `10` | Total requests to send |
| `DELAY_BETWEEN_REQUESTS` | `0` | Seconds between request submissions |
| `SCHEDULER_THREADS` | `6` | Background worker manager threads |
| `WORKER_CAPACITY` (env) | `1` | Max concurrent tasks per worker |

---

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.9+ |
| Worker API | FastAPI + Uvicorn |
| Concurrency | `threading`, `queue.Queue`, `ThreadPoolExecutor` |
| Vector DB | ChromaDB (persistent, local) |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |
| LLM Runtime | Ollama (`qwen2.5:1.5b`) |
| Networking | HTTP via Ngrok tunnels |
| Dashboard | Tkinter |

---

## Team

| Name | ID |
|---|---|
| Karim Samer Mostafa | 23P0439 |
| Mawada Ahmed Eissa | 23P0265 |
| Maya Ramy Abdelhamid | 23P0241 |
| Madonna Emad Labib | 23P0325 |
| Zeyad Abdelmgeed Saeed | 23P0072 |

*Ain Shams University - Faculty of Engineering - CSE354: Distributed Computing, S2 2025/2026*

---

<div align="center">

**[GitHub Repository](https://github.com/karimsamer100/Distributed-Rag-Project.git)**

</div>