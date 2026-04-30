# CSE354 Distributed RAG Project Plan

## 0. Project Goal

Build a distributed system that handles multiple user requests for an AI/RAG application. The system should include:

- A client/load generator that sends multiple concurrent requests.
- A scheduler/controller that manages request flow.
- A load balancer that chooses which worker should handle each request.
- Multiple worker nodes that process requests.
- A RAG pipeline that retrieves relevant context from a vector database.
- A real lightweight LLM that generates the final answer.
- Monitoring/dashboard to show system status and performance.
- Fault tolerance behavior such as failed workers and task reassignment.

important notes : don't make any assumptions in workflow and ask before implementing 
---

## 1. Confirmed Requirements from Project Document

The document requires the following major features:

### 1.1 Load Balancing

The system should distribute requests across multiple compute/worker nodes.

Strategies mentioned in the document:

- Round Robin
- Least Connections
- Load-aware routing

### 1.2 GPU / Worker Task Distribution

The system should assign LLM inference tasks across multiple GPU/worker nodes and support parallel processing.

Important note: We need to clarify with the TA whether these workers can be simulated on one machine as multiple processes/threads, or whether they expect separate machines/services.

### 1.3 LLM Inference

The system should process user queries using a real LLM model.

Our current understanding from TA/student discussion:

- No pure fake AI simulation.
- The final answering model can be lightweight.
- The model does not need to be very powerful.
- Local lightweight model is acceptable if confirmed.

### 1.4 RAG Integration

The system should retrieve relevant data from a knowledge base and use it to enhance the LLM answer.

### 1.5 Scalability

The system should handle increasing number of users. The document mentions up to 1000+ users, but based on the TA discussion, we currently understand that we should generate as many users as our setup can reasonably handle.

Clarification needed from TA:

- Is it acceptable to demonstrate 10/20/50 users if the system design is clear?
- Do they expect actual 1000 concurrent requests or only scalable design?

### 1.6 Fault Tolerance

The system should:

- Detect failed workers.
- Reassign tasks to active workers.
- Avoid losing requests.
- Keep the system available under partial failure.

### 1.7 Monitoring / Dashboard

From TA discussion, we should include a dashboard that shows things such as:

- Number of active workers.
- Queue size.
- Waiting requests/users.
- Completed requests.
- Failed requests.
- Average latency.
- Throughput.
- Worker utilization.

---

## 2. Current Understanding of the RAG Flow

The user sends a question. The system should retrieve relevant context from the vector database and send both the question and context to the LLM.

Recommended flow:

```text
User Request
    ↓
Scheduler / Controller
    ↓
Load Balancer
    ↓
Worker
    ↓
Retriever searches Vector Database
    ↓
Retrieved context + user question
    ↓
LLM generates final answer
    ↓
Response returned to user
```

Important clarification:

The LLM does not directly “talk to the vector database” by itself unless we implement an agent-style design. The simpler and safer design is that the worker/controller calls the retriever first, then sends the retrieved context to the LLM.

Question for TA if needed:

- Do they expect a normal RAG pipeline where retrieval happens before LLM generation, or an agent-style system where the LLM decides when to retrieve?

Recommended for our project:

- Use normal RAG pipeline because it is simpler, easier to test, and suitable for the deadline.

---

## 3. Dataset / Vector Database Plan

### Confirmed Dataset Decision

The dataset will be created by the team in Excel format.

Planned dataset:

```text
data/raw/distributed_systems_dataset.xlsx
```

Content:

- Around 20 paragraphs.
- Topic: Distributed Systems.
- Each paragraph explains one concept related to the project/course.

Recommended columns:

```text
id, title, content
```

Example rows:

```text
1, Load Balancing, Load balancing distributes incoming requests across multiple workers...
2, Round Robin, Round Robin sends requests to workers in circular order...
```

This dataset will be used as the knowledge base for the RAG pipeline.

### Confirmed Vector Database Decision

We will use a real vector database, not only a local FAISS index file.

Selected vector database:

```text
ChromaDB
```

Reason:

- It is a real local vector database.
- It is simple to use in Python.
- It fits the project deadline better than hosted/cloud vector databases.
- It is suitable for a small custom dataset.

Planned vector DB directory:

```text
data/vector_store/
```

---

## 4. Embedding and Vector Database Plan

### 4.1 Embedding Model

Confirmed embedding model:

```text
sentence-transformers/all-MiniLM-L6-v2
```

The embedding model will run locally.

Implementation plan:

1. Read the Excel dataset.
2. Extract the paragraph/content column.
3. Use the local embedding model to convert paragraphs into vectors.
4. Store the vectors and paragraph metadata inside ChromaDB.
5. At query time, embed the user question and search ChromaDB for the nearest paragraphs.

### 4.2 Vector Database

Confirmed vector database:

```text
ChromaDB
```

The project will not rely only on a raw local vector index file.

### 4.3 Offline vs Online Embedding

Confirmed plan:

- Dataset embedding and vector database creation will happen before running the main system.
- User questions will be embedded online during retrieval.

---

## 5. Handling Questions Outside the Database

Confirmed behavior:

1. The user sends a question.
2. The system retrieves the top relevant contexts from ChromaDB.
3. If retrieved context is relevant, the LLM answers using the retrieved context.
4. If retrieved context is not on-topic or similarity is too weak, the system raises/handles an out-of-context condition.
5. The LLM then switches to a fallback prompt and answers from its general knowledge.

### Retrieval Output

Confirmed:

- Retrieved chunks are internal only.
- The dashboard/user response should show the final answer, not the raw retrieved chunks.

### Number of Retrieved Chunks

Initial value:

```text
top_k = 3
```

This can be stored in `config.py`.

### Similarity Threshold

Not finalized yet.

Implementation approach:

- Store threshold in `config.py`.
- Log similarity scores during testing.
- Adjust threshold after seeing actual results.

---

## 6. Proposed File Structure

Confirmed file structure:

```text
distributed-rag-project/
│
├── data/
│   ├── raw/
│   └── vector_store/
│
├── ingestion/
│   ├── chunking.py
│   ├── build_index.py
│   └── embedder.py
│
├── rag/
│   ├── retriever.py
│   └── prompt_builder.py
│
├── llm/
│   └── inference.py
│
├── distributed/
│   ├── request_models.py
│   ├── request_queue.py
│   ├── load_balancer.py
│   ├── scheduler.py
│   └── worker.py
│
├── monitoring/
│   ├── metrics.py
│   └── dashboard.py
│
├── client/
│   └── load_generator.py
│
├── tests/
│   ├── test_load.py
│   └── test_failure.py
│
├── config.py
├── main.py
├── requirements.txt
└── README.md
```

Notes:

- `tests/` is confirmed as a separate folder.
- `config.py` is confirmed.
- We will keep this structure and avoid changing it unnecessarily.

---

## 7. File-by-File Responsibilities

### 7.1 `common/models.py`

Contains shared data structures.

Expected classes:

```text
Request
Response
WorkerStatus
```

Example request fields:

```text
request_id
query
created_at
status
retry_count
```

Example response fields:

```text
request_id
answer
worker_id
latency
status
retrieved_context
```

This file must be finished early because all other modules depend on it.

---

### 7.2 `ingestion/load_data.py`

Reads dataset from CSV/Excel/TXT.

Input:

```text
data/raw/distributed_systems_dataset.csv
```

Output:

```text
list of documents/paragraphs
```

---

### 7.3 `ingestion/chunking.py`

Splits long documents into smaller chunks.

For our small dataset, each paragraph may already be one chunk.

Question:

- If the dataset is only 20 paragraphs, do we still need chunking?

Recommended:

- Implement a simple chunking function anyway for completeness.

---

### 7.4 `ingestion/embedder.py`

Loads the embedding model and converts text into vectors.

Functions:

```text
load_embedding_model()
embed_texts(texts)
embed_query(query)
```

GPU need:

- Can run on CPU.
- GPU optional.

---

### 7.5 `ingestion/build_index.py`

Builds the vector database.

Steps:

1. Load raw dataset.
2. Chunk documents.
3. Embed chunks.
4. Store vectors in FAISS.
5. Save metadata mapping vector IDs to text chunks.

Output:

```text
data/vector_db/faiss.index
data/vector_db/metadata.json
```

This must be run before the RAG system can retrieve answers.

---

### 7.6 `rag/retriever.py`

Searches the vector database.

Function:

```text
retrieve_context(query, top_k=3)
```

Returns:

```text
retrieved chunks + similarity scores
```

Depends on:

- Built FAISS index.
- Embedding model.
- Metadata file.

---

### 7.7 `rag/prompt_builder.py`

Builds the final prompt sent to the LLM.

Possible prompt modes:

1. RAG prompt
2. Fallback prompt

RAG prompt:

```text
Use the following context to answer the user question.
Context:
{retrieved_context}
Question:
{query}
```

Fallback prompt options are not finalized and need confirmation.

---

### 7.8 `llm/inference.py`

Loads and communicates with the lightweight local LLM.

Current confirmed direction:

- The LLM will be local.
- The exact model is not finalized yet.
- The team is considering using OpenLLaMA / a local LLM runtime setup.
- The LLM will likely run as a single local service/server.
- Workers will call the LLM service using an API-like call, for example POST/GET style communication.

Important design decision:

- Workers should not each load a full separate copy of the LLM.
- There will be one LLM service, and workers call it when they need an answer.

Function/interface expected inside our project:

```text
generate_answer(query, context_chunks, mode="rag")
```

Internally, this may call the local LLM server.

GPU need:

- GPU may help for LLM inference.
- Exact GPU setup is not confirmed yet.
- The system should still be developed modularly so other parts can work without the final LLM being ready.

---

### 7.9 `distributed/request_queue.py`

Stores waiting requests.

Responsible for:

- Add request to queue.
- Pop next request.
- Return queue size.
- Requeue failed request.

---

### 7.10 `distributed/load_balancer.py`

Chooses the worker that should handle a request.

Confirmed strategies to implement:

1. Round Robin
2. Least Connections
3. Load-aware routing

Functions:

```text
select_worker(workers, strategy)
```

The load balancer should skip failed workers once worker failure handling is implemented.

Strategy selection options:

- `config.py`
- Dashboard control
- Hardcoded during early development

Current recommendation:

- Start with `config.py` because it is fastest and clean.
- Dashboard-based strategy switching can be added later if time allows.

---

### 7.11 `distributed/scheduler.py`

Acts as the master scheduler/controller.

Responsible for:

- Receiving requests.
- Putting requests into queue.
- Taking requests from queue when possible.
- Asking load balancer to select a worker.
- Sending request to selected worker.
- Handling success/failure.
- Requeueing failed requests when failure logic is added.
- Updating metrics.

Confirmed simple scheduler behavior:

```text
requests enter queue
scheduler takes next request
load balancer selects worker
worker processes request
metrics are updated
```

No priority scheduling is planned at this stage.

---

### 7.12 `distributed/worker.py`

Processes requests.

Worker flow:

```text
Receive request
    ↓
Retrieve context from vector DB
    ↓
Build prompt
    ↓
Run LLM
    ↓
Return response
```

Worker status:

```text
idle
busy
failed
```

---

### 7.13 `monitoring/metrics.py`

Stores metrics collected during system run.

Metrics:

```text
total_requests
completed_requests
failed_requests
requeued_requests
queue_size
average_latency
throughput
worker_status
worker_processed_count
worker_utilization
```

---

### 7.14 `monitoring/dashboard.py`

Streamlit dashboard.

Displays:

- Total requests.
- Completed requests.
- Failed requests.
- Queue size.
- Active workers.
- Worker utilization.
- Average latency.
- Throughput.
- Worker failures.

---

### 7.15 `client/load_generator.py`

Simulates multiple users.

Responsibilities:

- Generate N requests.
- Send requests concurrently.
- Measure total test time.

Example tests:

```text
5 users
10 users
20 users
50 users if possible
```

Clarification needed:

- What is the minimum acceptable number of concurrent users?

---

## 8. Execution Order

### Stage 1: Core Skeleton

Must be completed first.

Goal:

```text
Request → Scheduler → Load Balancer → Worker → Dummy Answer → Metrics
```

No real RAG and no real LLM yet.

Files involved:

```text
common/models.py
distributed/request_queue.py
distributed/load_balancer.py
distributed/scheduler.py
distributed/worker.py
monitoring/metrics.py
client/load_generator.py
main.py
```

Output:

```text
Multiple requests distributed across multiple workers.
```

---

### Stage 2: RAG Pipeline

Goal:

```text
Dataset → Embeddings → FAISS Vector DB → Retrieve relevant chunks
```

Files involved:

```text
ingestion/load_data.py
ingestion/chunking.py
ingestion/embedder.py
ingestion/build_index.py
rag/retriever.py
```

Output:

```text
A query returns top-k relevant chunks.
```

---

### Stage 3: LLM Integration

Goal:

```text
Query + retrieved context → real LLM answer
```

Files involved:

```text
rag/prompt_builder.py
llm/inference.py
worker.py
```

Output:

```text
Worker returns a real AI answer based on retrieved context.
```

---

### Stage 4: Dashboard

Goal:

```text
Show real-time or refreshed metrics.
```

Files involved:

```text
monitoring/metrics.py
monitoring/dashboard.py
```

Output:

```text
Dashboard displays queue size, workers, latency, throughput, and failures.
```

---

### Stage 5: Fault Tolerance

Goal:

```text
Simulate worker failure and reassign requests.
```

Files involved:

```text
distributed/scheduler.py
distributed/load_balancer.py
distributed/worker.py
monitoring/metrics.py
tests/test_failure.py
```

Output:

```text
Worker fails → request is requeued → another worker processes it.
```

---

### Stage 6: Testing and Report

Goal:

```text
Collect results and prepare final report/demo.
```

Tests:

- Different user counts.
- Different load balancing strategies.
- Worker failure test.
- RAG quality examples.

Output:

```text
Tables, screenshots, dashboard evidence, demo video.
```

---

## 9. Parallel Work Plan

After Stage 1 skeleton is done, the team can work in parallel.

### Member A: Distributed Core

Tasks:

- Queue
- Scheduler/controller
- Load balancer
- Worker states
- Retry/requeue
- Fault tolerance

GPU needed: No.

### Member B: RAG Pipeline

Tasks:

- Dataset preparation
- Embedding
- FAISS
- Retrieval

GPU needed: No, but optional.

### Member C: LLM Integration

Tasks:

- Load local lightweight model
- Generate answers
- Prompt building
- CPU/GPU tests

GPU needed: Helpful, but not mandatory for small model.

### Member D: Dashboard and Metrics

Tasks:

- Metrics collection
- Streamlit dashboard
- Worker utilization view
- Queue view

GPU needed: No.

### Member E: Testing, Report, and Demo

Tasks:

- Load generator
- Test scripts
- Result tables
- Screenshots
- Report
- Presentation/demo video

GPU needed: No, except final real LLM demo may benefit from GPU.

---

## 10. GPU vs Non-GPU Work

### Does Not Need GPU

- Request queue
- Scheduler/controller
- Load balancer
- Worker state logic
- Fault tolerance logic
- Dashboard
- Metrics
- Load generator
- Report
- ChromaDB with small dataset
- Embedding with `all-MiniLM-L6-v2` on CPU

### Benefits from GPU

- Running the final local LLM faster.
- Running many real LLM requests.
- Measuring GPU-based inference performance.

### Current Worker/LLM Setup Direction

Confirmed current direction:

- Workers will run on one machine.
- Workers will likely call one local LLM service/server.
- The exact GPU setup is not finalized yet.

---

## 11. Remaining Open Decisions

Some decisions are already confirmed. The remaining unclear items are listed here.

### LLM

1. Exact local LLM model name is not finalized yet.
2. Exact OpenLLaMA/local runtime setup is not finalized yet.
3. Whether the final LLM machine will have GPU is not confirmed yet.

### Load Testing

4. Exact number of users for final testing/demo is not decided yet.
5. Whether every load-test request must call the real LLM is not decided yet.

### Fault Tolerance

6. Exact worker failure simulation method is not decided yet.
7. Max retry count is not decided yet.
8. Whether failed workers can recover during the demo is not decided yet.

### Dashboard

9. Exact dashboard fields and layout are not finalized yet.
10. Whether strategy selection should be controlled from dashboard or config is not finalized yet.

### Report/Demo

11. Report/demo details are postponed for now.

---

## 12. Minimum Viable Final Version

The minimum strong version should include:

- Excel dataset about distributed systems.
- Local embedding model: `sentence-transformers/all-MiniLM-L6-v2`.
- ChromaDB vector database.
- RAG retrieval with `top_k = 3` initially.
- Local lightweight LLM service.
- Out-of-context fallback prompt.
- Scheduler/controller.
- Load balancer with three strategies:
  - Round Robin
  - Least Connections
  - Load-aware routing
- Multiple workers running on one machine.
- Queue.
- Metrics.
- Dashboard.
- Worker failure simulation, once reached.
- Load testing from separate test files.

---

## 13. Immediate Next Steps

### Step 1

Confirm unresolved questions with TA, especially:

- Dataset freedom.
- FAISS acceptance.
- Local small LLM acceptance.
- Worker simulation on one machine.
- Expected number of users.
- Out-of-domain answer behavior.

### Step 2

Create GitHub repo and folder structure.

### Step 3

Implement Stage 1 skeleton immediately.

### Step 4

Split team into tracks.

### Step 5

Integrate RAG and LLM after skeleton works.

---

## 14. Suggested Demo Scenario

1. Start the system.
2. Start dashboard.
3. Run load generator with 10 users.
4. Show requests entering queue.
5. Show workers processing requests.
6. Ask a distributed systems question.
7. Show RAG retrieving context.
8. Show LLM generating real answer.
9. Switch from Round Robin to Least Busy.
10. Compare metrics.
11. Simulate worker failure.
12. Show request reassignment.
13. Show final results table.

---

## 15. Important Implementation Rule

Do not build everything directly around one model or one machine.

Use interfaces:

```text
retrieve_context(query) -> chunks
```

```text
generate_answer(query, chunks) -> answer
```

```text
select_worker(workers) -> worker
```

```text
process_request(request) -> response
```

This lets the team work in parallel and replace dummy implementations with real ones later.

