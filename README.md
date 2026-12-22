# Distributed RAG System

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/header.svg">
  <img src="docs/assets/light/header.svg" width="100%" alt="1,000 requests, three machines, none lost. Machine 1 completed 531, machine 2 completed 404 and machine 3 completed 65.">
</picture>

**Question answering spread across several machines.** A master queues every request, picks a machine for it, and sends it again if that machine drops. Each machine runs the full RAG pipeline with a local LLM.

> A team project for CSE354: Distributed Computing at Ain Shams University. [Meet the team](#team).

<div align="center">

<img src="https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
<img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
<img src="https://img.shields.io/badge/ChromaDB-FF6F00?style=for-the-badge&logo=databricks&logoColor=white"/>
<img src="https://img.shields.io/badge/Ollama-000000?style=for-the-badge&logo=ollama&logoColor=white"/>
<img src="https://img.shields.io/badge/Ngrok-1F1E37?style=for-the-badge&logo=ngrok&logoColor=white"/>

</div>

| 1,000 / 1,000 | 12.48 s | 1.55 req/s | -25% |
|:---:|:---:|:---:|:---:|
| requests completed | average latency, end to end | throughput | latency vs Round Robin |

The load test generated 1,000 requests and kept up to 20 in flight at a time. "Completed" means a worker returned a response. The test did not grade the answers.

## Why the load balancer matters

The machines were not equal, so taking turns made fast ones wait for slow ones. Load-Aware routing picks the machine with the lowest `active / capacity` ratio instead.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/race.svg">
  <img src="docs/assets/light/race.svg" width="100%" alt="Load-Aware finished 1,000 requests in 10:43 with 12.48 s average latency. Round Robin took 14:06 with 16.69 s.">
</picture>

| 1,000 requests | Round Robin | Load-Aware | Difference |
|---|---|---|---|
| Average latency | 16.69 s | **12.48 s** | 25% lower |
| Throughput | 1.18 req/s | **1.55 req/s** | 31% higher |
| Total time | 846.09 s | **643.23 s** | 24% shorter |

At 50 requests the picture was closer: Load-Aware had the lowest average latency, but Round Robin finished the batch sooner. The gain showed up at scale.

<details>
<summary><b>All strategies at 50 requests</b></summary>

| Strategy | Completed | Failed | Avg latency | Throughput | Total time |
|---|---|---|---|---|---|
| Round Robin | 50/50 | 0 | 13.31 s | 1.24 req/s | 40.28 s |
| Least Connections | 50/50 | 0 | 15.67 s | 0.94 req/s | 53.42 s |
| **Load-Aware** | **50/50** | **0** | **12.65 s** | **1.11 req/s** | **44.85 s** |

- **Round Robin** sends requests in turn. It suits machines that are all alike.
- **Least Connections** picks the worker with the fewest active tasks. It suits tasks of uneven length.
- **Load-Aware** picks the worker with the lowest share of its capacity in use. It suits mixed hardware.

```python
# config.py
LOAD_BALANCING_STRATEGY = "load_aware"  # "round_robin" | "least_connections" | "load_aware"
```

</details>

<details>
<summary><b>Per-worker results and the final run output</b></summary>

| Worker | Completed | Worker-level failures | Avg latency |
|---|---|---|---|
| Mawada | 531 | 1 | 4.66 s |
| Zeyad | 404 | 1 | 6.18 s |
| Karim | 65 | 0 | 9.80 s |

Both worker-level failures were retried, so no client request failed. A fourth registered machine was offline for this run and received no work. The first two machines had 4 slots each and the third had 1.

<img src="docs/assets/run-summary.webp" width="100%" alt="Terminal output of the 1,000-request run: 1000 completed, 0 failed, 0 rejected, 12.48 s average latency, 1.55 requests per second, 643.23 s total.">

</details>

## When a machine drops

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/recovery.svg">
  <img src="docs/assets/light/recovery.svg" width="100%" alt="A request running on a machine that goes offline returns to the task queue and is sent again to a machine that is online.">
</picture>

1. **Heartbeat.** The master checks `/health` on every worker each 5 seconds. A worker that fails is marked offline and gets no new work.
2. **Rescue.** `recover_worker_tasks()` finds the requests that were running there and puts them back in the queue.
3. **Retry.** A failed request is retried up to 3 times. After that it is dropped and the client is told.

In the failure test, a worker disconnected in the middle of a request. These lines are from the master's log:

```text
[Karim] OFFLINE
[RECOVERY] 🚑 Rescuing 1 tasks from failed Karim
...
[RETRY] Task 227d47 attempt 1
...
[Mawada] RECOVERED
```

<details>
<summary><b>The rescue path in code</b></summary>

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

</details>

## Watching it live

The master opens a dashboard with each machine's status, running requests, completed count and average latency. This is part of the way through a Load-Aware run:

<p align="center"><img src="docs/assets/dashboard.webp" width="85%" alt="Live dashboard showing three machines alive and one offline, with running requests, completed counts and average latency for each."></p>

## How it fits together

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dark/system.svg">
  <img src="docs/assets/light/system.svg" width="100%" alt="A master with a task queue, scheduler and load balancer sends requests over ngrok to worker machines. Each one embeds, retrieves and generates locally.">
</picture>

Each worker owns its vector store and its LLM, so adding a machine means adding one entry to `config.py`. Workers expose `/health`, `/metrics` and `/process`.

<details>
<summary><b>Architecture as text</b></summary>

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│              ThreadPoolExecutor · 1,000 requests, 20 at a time  │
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

</details>

<details>
<summary><b>RAG pipeline</b></summary>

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

Remote workers answer from the retrieved context. The single-machine worker also has a fallback: if the best similarity score is below `0.45`, it answers from the general knowledge of the model instead.

</details>

## Quick start

#### Prerequisites

- Python 3.9+
- [Ollama](https://ollama.ai) installed and running
- `qwen2.5:1.5b` model pulled

```bash
ollama pull qwen2.5:1.5b
```

#### Installation

```bash
git clone https://github.com/karimsamer100/Distributed-Rag-Project.git
cd Distributed-Rag-Project

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
pip install fastapi uvicorn      # needed on worker machines
```

#### Build the Vector Index

Run this once before starting the system:

```bash
python ingestion/build_index.py
```

#### Configure Workers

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

#### Start a Worker Node (on each machine)

```bash
WORKER_ID=worker-1 OLLAMA_URL=http://localhost:11434 WORKER_CAPACITY=4 \
uvicorn distributed.worker_server:app --host 0.0.0.0 --port 8000
```

Expose it with Ngrok:

```bash
ngrok http 8000
```

#### Run the System

```bash
python main.py
```

The real-time monitoring dashboard will open automatically. The experiment runs in a background thread.

<details>
<summary><b>Configuration reference</b></summary>

| Variable | Default | Description |
|---|---|---|
| `LOAD_BALANCING_STRATEGY` | `"round_robin"` | Routing algorithm |
| `NUM_REQUESTS` | `10` | Total requests to send |
| `DELAY_BETWEEN_REQUESTS` | `0` | Seconds between request submissions |
| `SCHEDULER_THREADS` | `6` | Background worker manager threads |
| `WORKER_CAPACITY` (env) | `1` | Max concurrent tasks per worker |

</details>

<details>
<summary><b>Project structure</b></summary>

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

</details>

<details>
<summary><b>Technology stack</b></summary>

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

</details>

## Report and slides

- [Project report (PDF)](docs/Distributed_Project_Report.pdf)
- [Presentation (PPTX)](docs/Distributed-Project-Presentation.pptx)

The report lists throughput as 1.50 req/s. The recorded run shows 1.55, which matches 1,000 requests in 643.23 seconds.

## Team

- Karim Samer Mostafa
- Mawada Ahmed Eissa
- Maya Ramy Abdelhamid
- Madonna Emad Labib
- Zeyad Abdelmgeed Saeed

*Ain Shams University, Faculty of Engineering. CSE354: Distributed Computing, S2 2025/2026.*
