from threading import Lock


class LoadBalancer:
    def __init__(self, workers, strategy="round_robin"):
        self.workers = workers
        self.strategy = strategy
        self.index = 0
        self.lock = Lock()

    def get_alive_workers(self):
        return [worker for worker in self.workers if worker.is_alive]

    def select_worker(self):
        alive_workers = self.get_alive_workers()

        if not alive_workers:
            return None

        if self.strategy == "round_robin":
            return self._round_robin(alive_workers)

        if self.strategy == "least_connections":
            return self._least_connections(alive_workers)

        if self.strategy == "load_aware":
            return self._load_aware(alive_workers)

        raise ValueError(f"Unknown load balancing strategy: {self.strategy}")

    def _round_robin(self, alive_workers):
        # Lock is used because multiple scheduler threads may call this at the same time.
        with self.lock:
            worker = alive_workers[self.index % len(alive_workers)]
            self.index += 1
            return worker

    def _least_connections(self, alive_workers):
        # Choose the worker with the smallest number of active requests.
        return min(alive_workers, key=lambda worker: worker.active_requests)

    def _load_aware(self, alive_workers):
        # Choose the worker with the lowest utilization ratio.
        # utilization = active_requests / max_capacity
        return min(
            alive_workers,
            key=lambda worker: worker.active_requests / worker.max_capacity
        )

    def dispatch(self, task):
        worker = self.select_worker()

        if not worker:
            return False, None

        return worker.process(task)

    def set_strategy(self, strategy):
        allowed_strategies = ["round_robin", "least_connections", "load_aware"]

        if strategy not in allowed_strategies:
            raise ValueError(f"Strategy must be one of: {allowed_strategies}")

        self.strategy = strategy