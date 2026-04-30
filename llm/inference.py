import sys
from pathlib import Path

# Add project root to Python path so direct running works
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

import requests

from rag.prompt_builder import build_rag_prompt, build_fallback_prompt


# Ollama settings
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL_NAME = "qwen2.5:1.5b"

# Request settings
REQUEST_TIMEOUT_SECONDS = 120


def call_ollama(prompt):
    """
    Send a prompt to the local Ollama server and return the generated answer.
    """

    url = f"{OLLAMA_BASE_URL}/api/generate"

    payload = {
        "model": OLLAMA_MODEL_NAME,
        "prompt": prompt,
        "stream": False,
    }

    try:
        response = requests.post(
            url,
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )

        response.raise_for_status()

        data = response.json()

        answer = data.get("response", "").strip()

        if not answer:
            return "The model returned an empty response."

        return answer

    except requests.exceptions.ConnectionError:
        return (
            "Could not connect to Ollama. "
            "Make sure Ollama is installed and running on http://localhost:11434."
        )

    except requests.exceptions.Timeout:
        return "The request to Ollama timed out. The model may be too slow or overloaded."

    except requests.exceptions.RequestException as error:
        return f"Ollama request failed: {error}"


def generate_answer(query, retrieved_chunks=None, mode="rag"):
    """
    Main LLM interface used by the rest of the project.

    Inputs:
        query: user question
        retrieved_chunks: chunks returned from the retriever
        mode:
            - "rag": use retrieved context
            - "fallback": answer without retrieved context

    Output:
        final answer from the LLM
    """

    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if mode == "rag":
        if not retrieved_chunks:
            raise ValueError("RAG mode requires retrieved_chunks.")

        prompt = build_rag_prompt(query, retrieved_chunks)

    elif mode == "fallback":
        prompt = build_fallback_prompt(query)

    else:
        raise ValueError(f"Unknown generation mode: {mode}")

    answer = call_ollama(prompt)

    return answer


if __name__ == "__main__":
    sample_query = "What is load balancing in distributed systems?"

    sample_chunks = [
        {
            "title": "Load Balancing",
            "content": (
                "Load balancing distributes incoming requests across multiple servers "
                "or worker nodes. The goal is to avoid overloading one worker while "
                "others are idle."
            ),
        }
    ]

    print("[LLM] Sending test prompt to Ollama...")
    answer = generate_answer(
        query=sample_query,
        retrieved_chunks=sample_chunks,
        mode="rag",
    )

    print("\nQuestion:")
    print(sample_query)

    print("\nAnswer:")
    print(answer)