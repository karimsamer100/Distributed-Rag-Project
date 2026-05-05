import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from distributed.load_balancer import LoadBalancer


class FakeWorker:
    def __init__(self, worker_id, active_requests=0, max_capacity=2, is_alive=True):
        self.worker_id = worker_id
        self.active_requests = active_requests
        self.max_capacity = max_capacity
        self.is_alive = is_alive


def test_round_robin():
    workers = [
        FakeWorker("worker-1"),
        FakeWorker("worker-2"),
        FakeWorker("worker-3"),
    ]

    lb = LoadBalancer(workers, strategy="round_robin")

    selected = [lb.select_worker().worker_id for _ in range(6)]

    print("\nRound Robin Result:")
    print(selected)


def test_least_connections():
    workers = [
        FakeWorker("worker-1", active_requests=3),
        FakeWorker("worker-2", active_requests=1),
        FakeWorker("worker-3", active_requests=2),
    ]

    lb = LoadBalancer(workers, strategy="least_connections")

    selected = lb.select_worker()

    print("\nLeast Connections Result:")
    print(selected.worker_id)


def test_load_aware():
    workers = [
        FakeWorker("worker-1", active_requests=1, max_capacity=2),  # 50%
        FakeWorker("worker-2", active_requests=2, max_capacity=10), # 20%
        FakeWorker("worker-3", active_requests=1, max_capacity=4),  # 25%
    ]

    lb = LoadBalancer(workers, strategy="load_aware")

    selected = lb.select_worker()

    print("\nLoad Aware Result:")
    print(selected.worker_id)


def test_failed_worker_skipped():
    workers = [
        FakeWorker("worker-1", is_alive=False),
        FakeWorker("worker-2", is_alive=True),
        FakeWorker("worker-3", is_alive=True),
    ]

    lb = LoadBalancer(workers, strategy="round_robin")

    selected = [lb.select_worker().worker_id for _ in range(4)]

    print("\nFailed Worker Skipped Result:")
    print(selected)


if __name__ == "__main__":
    test_round_robin()
    test_least_connections()
    test_load_aware()
    test_failed_worker_skipped()