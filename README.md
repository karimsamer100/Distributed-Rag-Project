# Distributed RAG Project

This project implements a distributed RAG (Retrieval-Augmented Generation) system.

## Setup with Docker

To run the project immediately after pulling from GitHub:

1. Ensure Docker and Docker Compose are installed.
2. Clone the repository.
3. Run `docker-compose up` in the project root.

This will:
- Start the Ollama service and pull the required model (`qwen2.5:1.5b`).
- Build and run the Python application.

## Manual Setup (without Docker)

1. Install Python 3.11+.
2. Create a virtual environment: `python -m venv .venv`
3. Activate it: `.venv\Scripts\activate` (Windows) or `source .venv/bin/activate` (Linux/Mac).
4. Install dependencies: `pip install -r requirements.txt`
5. Install Ollama from https://ollama.ai.
6. Start Ollama and pull the model: `ollama pull qwen2.5:1.5b`
7. Run the test: `python tests/testOllama.py`

## Project Structure

- `distributed/`: Core distributed system components.
- `ingestion/`: Data ingestion and indexing.
- `llm/`: LLM inference.
- `rag/`: Retrieval and prompt building.
- `tests/`: Test scripts.