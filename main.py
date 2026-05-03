import threading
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
NUM_REQUESTS = 10
NUM_WORKERS = 3
WORKER_CAPACITY = 3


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
    task = Task(
        query=f"Request {task_number}: What is load balancing in distributed systems?",
        user_id=task_number,
    )

    print(f"[Task {task_number}] Sending request...")
    result = scheduler.handle_request(task)

    if result:
        print(f"[Task {task_number}] ✅ Done on {result['worker_id']}")
        results[task_number] = result
    else:
        print(f"[Task {task_number}] ❌ FAILED")
        results[task_number] = None


def print_worker_statistics(workers):
    print("========== Worker Statistics ==========")
    for worker in workers:
        snap = worker.snapshot()
        print(
            f"Worker {snap['worker_id']} | "
            f"Alive: {snap['alive']} | "
            f"Completed: {snap['completed']} | "
            f"Failed: {snap['failed']} | "
            f"Active: {snap['active']} | "
            f"Avg Latency: {snap['avg_latency']:.3f}s"
        )
    print("=======================================")


def main():
    workers = [
        GPUWorker(worker_id=f"worker-{index}", max_capacity=WORKER_CAPACITY)
        for index in range(1, NUM_WORKERS + 1)
    ]

    load_balancer = LoadBalancer(workers)
    task_queue = TaskQueue()
    scheduler = Scheduler(load_balancer, task_queue)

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

    for thread in threads:
        thread.join()

    print("=" * 50)
    print(f"Total Requests: {NUM_REQUESTS}")
    print("=" * 50)
    print_worker_statistics(workers)


if __name__ == "__main__":
    main()
