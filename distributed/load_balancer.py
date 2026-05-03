import threading


class LoadBalancer:
    """Round-robin load balancer.

    For now we intentionally keep only round robin. It skips dead workers, but it
    does not skip full workers; the scheduler is responsible for waiting until
    the selected worker has free capacity.
    """

    def __init__(self, workers):
        self.workers = workers
        self.index = 0
        self._lock = threading.Lock()

    def select_worker(self):
        with self._lock:
            alive_workers = [worker for worker in self.workers if worker.is_alive]
            if not alive_workers:
                return None

            worker = alive_workers[self.index % len(alive_workers)]
            self.index = (self.index + 1) % len(alive_workers)
            return worker
