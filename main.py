import threading
import time
from distributed.load_balancer import LoadBalancer
from distributed.scheduler import Scheduler
from distributed.worker import GPUWorker
from distributed.request_models import Task
from distributed.request_queue import TaskQueue
import sys
import threading
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
sys.path.append(str(CURRENT_DIR))
sys.path.append(str(PROJECT_ROOT))
NUM_REQUESTS = 500
NUM_WORKERS = 3
WORKER_CAPACITY = 1
DELAY_BETWEEN_REQUESTS = 0.5 # Seconds between each new request

# Global for tracing assignment order
assignment_history = []
history_lock = threading.Lock()
def print_dashboard(workers):
    for worker in workers:
        snap = worker.snapshot()
        print(
            f"[DASH-{snap['worker_id']}] "
            f"Alive={snap['alive']} | "
            f"Active={snap['active']}/{snap['capacity']} | "
            f"Done={snap['completed']} | "
            f"Failed={snap['failed']}"
        )


def send_request(task_number, scheduler, results):
    # We remove "Request X:" from the query so the LLM doesn't hallucinate/repeat it
    query = "What is load balancing in distributed systems?"
    task = Task(
        query=query,
        user_id=task_number,
    )

    print(f"[Task {task_number}] Sending request...")
    result = scheduler.handle_request(task)

    if result:
        if result.get("status") == "REJECTED":
            print(f"[Task {task_number}] 🚫 REJECTED (System Overloaded)")
            results[task_number] = "REJECTED"
            with history_lock:
                assignment_history.append({"task": task_number, "worker": "REJECTED (Queue Full)"})
        else:
            print(f"[Task {task_number}] ✅ Done on {result['worker_id']}")
            print(f"[Task {task_number}] 🤖 Response: {result['answer']}")
            results[task_number] = result
            with history_lock:
                assignment_history.append({"task": task_number, "worker": result['worker_id']})
    else:
        print(f"[Task {task_number}] ❌ FAILED")
        results[task_number] = None


def print_summary(workers):
    print("\n" + "=" * 20 + " ASSIGNMENT TRACE " + "=" * 20)
    # Sort history by task number for readability
    sorted_history = sorted(assignment_history, key=lambda x: x['task'])
    for entry in sorted_history:
        print(f"Task {entry['task']:<2} -> Assigned to {entry['worker']}")
    
    print("\n" + "=" * 20 + " WORKER STATISTICS " + "=" * 20)
    for worker in workers:
        snap = worker.snapshot()
        print(
            f"Worker {snap['worker_id']} | "
            f"Alive: {snap['alive']:<5} | "
            f"Done: {snap['completed']:<2} | "
            f"Avg Latency: {snap['avg_latency']:.3f}s"
        )
    print("=" * 58 + "\n")


def main():
    # Define your worker URLs here! 
    # You can use 'localhost' for your Docker containers, 
    # or the IP address of another computer (e.g., 'http://192.168.1.50:11434')
    worker_urls = [
        "http://localhost:11434",  # Worker 1 (Your Laptop)
        "https://ankle-footprint-anger.ngrok-free.dev",
        "https://overkill-symphony-catnip.ngrok-free.dev",  # Worker 3 (Friend 2 via Ngrok)
    ]

    def on_worker_status_change(worker_id, alive):
        if not alive:
            # If a worker goes offline, rescue its tasks immediately!
            task_queue.recover_worker_tasks(worker_id)

    workers = [
        GPUWorker(
            worker_id=f"worker-{i+1}", 
            max_capacity=WORKER_CAPACITY, 
            llm_url=url,
            on_status_change=on_worker_status_change
        )
        for i, url in enumerate(worker_urls)
    ]

    # Start the heartbeat monitor for each worker
    for worker in workers:
        worker.start_heartbeat(interval=5)

    load_balancer = LoadBalancer(workers)
    task_queue = TaskQueue()
    scheduler = Scheduler(load_balancer, task_queue)
    
    # Start the background worker managers
    # We use 6 threads because we have 3 workers with capacity 2 each
    scheduler.start(num_threads=6)

    print_dashboard(workers)

    threads = []
    results = {}

    for task_number in range(1, NUM_REQUESTS + 1):
        thread = threading.Thread(
            target=send_request,
            args=(task_number, scheduler, results),
            name=f"client-thread-{task_number}",
        )
        threads.append(thread)
        thread.start()
        
        # Stagger the requests
        time.sleep(DELAY_BETWEEN_REQUESTS)

    for thread in threads:
        thread.join()

    print_summary(workers)


if __name__ == "__main__":
    main()
