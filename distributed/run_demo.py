from load_balancer import LoadBalancer
from scheduler import Scheduler
from worker import GPUWorker
from request_models import Task


def main():
    workers = [
        GPUWorker(worker_id="worker-1", max_capacity=2),
        GPUWorker(worker_id="worker-2", max_capacity=2),
    ]

    load_balancer = LoadBalancer(workers)
    scheduler = Scheduler(load_balancer)

    task = Task(query="What is load balancing in distributed systems?")

    print("[Demo] Sending task to the distributed worker pool...")
    result = scheduler.handle_request(task)

    if result is None:
        print("[Demo] Task failed or no worker available.")
        return

    print("[Demo] Task completed successfully.")
    print(f"Worker: {result['worker_id']}")
    print(f"Latency: {result['latency']:.2f}s")
    print("Answer:")
    print(result["answer"])


if __name__ == "__main__":
    main()
