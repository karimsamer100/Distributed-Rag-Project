import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
sys.path.append(str(CURRENT_DIR))
sys.path.append(str(PROJECT_ROOT))

from distributed.load_balancer import LoadBalancer
from distributed.scheduler import Scheduler
from distributed.request_models import Task
from distributed.request_queue import TaskQueue

from distributed.remote_worker import RemoteWorker
from monitoring.metrics import MetricsCollector
from monitoring.dashboard import SystemDashboard

from config import (
    WORKERS,
    LOAD_BALANCING_STRATEGY,
    NUM_REQUESTS,
    DELAY_BETWEEN_REQUESTS,
    SCHEDULER_THREADS,
)

TEST_QUERIES = [
    "What is load balancing in distributed systems?",
    "Explain round robin load balancing.",
    "What is fault tolerance?",
    "What is task reassignment?",
    "What is the capital of Japan?",
]


# Global assignment tracing
assignment_history = []
history_lock = threading.Lock()


def print_dashboard(workers):
    print("\n" + "=" * 20 + " WORKER DASHBOARD " + "=" * 20)

    for worker in workers:
        snap = worker.snapshot()
        print(
            f"[DASH-{snap['worker_id']}] "
            f"Alive={snap['alive']} | "
            f"Active={snap['active']}/{snap['capacity']} | "
            f"Done={snap['completed']} | "
            f"Failed={snap['failed']} | "
            f"Avg Latency={snap['avg_latency']:.2f}s"
        )

    print("=" * 58 + "\n")


def send_request(task_number, scheduler, results):
    query = TEST_QUERIES[(task_number - 1) % len(TEST_QUERIES)]

    task = Task(
        query=query,
        user_id=task_number,
    )

    print(f"[Task {task_number}] Sending request: {query}")

    start_time = time.time()
    result = scheduler.handle_request(task)
    end_to_end_latency = time.time() - start_time

    if result:
        if result.get("status") == "REJECTED":
            print(f"[Task {task_number}] 🚫 REJECTED (System Overloaded)")
            results[task_number] = {
                "status": "REJECTED",
                "latency": end_to_end_latency,
            }

            with history_lock:
                assignment_history.append(
                    {
                        "task": task_number,
                        "worker": "REJECTED (Queue Full)",
                    }
                )
        else:
            print(f"[Task {task_number}] ✅ Done on {result['worker_id']}")
            print(f"[Task {task_number}] 🤖 Response: {result['answer']}")

            result["end_to_end_latency"] = end_to_end_latency
            results[task_number] = result

            with history_lock:
                assignment_history.append(
                    {
                        "task": task_number,
                        "worker": result["worker_id"],
                    }
                )
    else:
        print(f"[Task {task_number}] ❌ FAILED")
        results[task_number] = {
            "status": "FAILED",
            "latency": end_to_end_latency,
        }

        with history_lock:
            assignment_history.append(
                {
                    "task": task_number,
                    "worker": "FAILED",
                }
            )


def print_summary(workers, results, total_test_time):
    print("\n" + "=" * 20 + " ASSIGNMENT TRACE " + "=" * 20)

    sorted_history = sorted(assignment_history, key=lambda x: x["task"])

    for entry in sorted_history:
        print(f"Task {entry['task']:<3} -> Assigned to {entry['worker']}")

    completed = 0
    rejected = 0
    failed = 0
    latencies = []

    for result in results.values():
        if result is None:
            failed += 1
            continue

        if result.get("status") == "REJECTED":
            rejected += 1
        elif result.get("status") == "FAILED":
            failed += 1
        else:
            completed += 1
            if "end_to_end_latency" in result:
                latencies.append(result["end_to_end_latency"])

    avg_latency = sum(latencies) / len(latencies) if latencies else 0
    throughput = completed / total_test_time if total_test_time > 0 else 0

    print("\n" + "=" * 20 + " SYSTEM METRICS " + "=" * 20)
    print(f"Total Requests: {len(results)}")
    print(f"Completed: {completed}")
    print(f"Failed: {failed}")
    print(f"Rejected: {rejected}")
    print(f"Average End-to-End Latency: {avg_latency:.2f}s")
    print(f"Throughput: {throughput:.2f} requests/sec")
    print(f"Total Test Time: {total_test_time:.2f}s")

    print("\n" + "=" * 20 + " WORKER STATISTICS " + "=" * 20)

    for worker in workers:
        snap = worker.snapshot()
        print(
            f"Worker {snap['worker_id']} | "
            f"Alive: {str(snap['alive']):<5} | "
            f"Done: {snap['completed']:<3} | "
            f"Failed: {snap['failed']:<3} | "
            f"Avg Worker Latency: {snap['avg_latency']:.3f}s"
        )

    print("=" * 58 + "\n")


def main():
    # worker_urls = [
    #     "http://localhost:11434",
    #     "https://ankle-footprint-anger.ngrok-free.dev",
    #     "https://overkill-symphony-catnip.ngrok-free.dev",
    # ]

    task_queue = TaskQueue()

    workers = [
        RemoteWorker(
            worker_id=worker["id"],
            base_url=worker["url"],
            max_capacity=worker["capacity"],
            on_offline=task_queue.recover_worker_tasks
        )
        for worker in WORKERS
    ]
    

    for worker in workers:
        worker.start_heartbeat(interval=5)
    
    print("[Main] Checking worker health before starting test...")
    for worker in workers:
        alive = worker.check_health()
        print(f"[Main] {worker.worker_id} health = {alive}")


    load_balancer = LoadBalancer(
        workers,
        strategy=LOAD_BALANCING_STRATEGY,
    )

    scheduler = Scheduler(load_balancer, task_queue)

    scheduler.start(num_threads=SCHEDULER_THREADS)

    # =========================
    # MONITORING SETUP
    # =========================
    metrics = MetricsCollector(workers, scheduler)
    dashboard = SystemDashboard(metrics, algorithm_name=LOAD_BALANCING_STRATEGY)

    print(f"[Main] Load Balancing Strategy: {LOAD_BALANCING_STRATEGY}")
    print(f"[Main] Number of Requests: {NUM_REQUESTS}")



    def run_experiment():
        threads = []
        results = {}
        test_start_time = time.time()

        with ThreadPoolExecutor(max_workers=20) as executor:
            for task_number in range(1, NUM_REQUESTS + 1):
                executor.submit(
                    send_request, 
                    task_number, 
                    scheduler, 
                    results
                )
                time.sleep(DELAY_BETWEEN_REQUESTS)

        total_test_time = time.time() - test_start_time
        print_summary(workers, results, total_test_time)

    # Start experiment in a background thread so the dashboard can run in main thread
    threading.Thread(target=run_experiment, daemon=True).start()

    # Start the Dashboard (Blocks until window is closed)
    dashboard.start()


if __name__ == "__main__":
    main()