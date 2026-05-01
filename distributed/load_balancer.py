class LoadBalancer:
    def __init__(self, workers, strategy="round_robin"):
        self.workers = workers
        self.strategy = strategy
        self.index = 0

    def select_worker(self):
        alive_workers = [w for w in self.workers if w.is_alive]

        if not alive_workers:
            return None

        # Round Robin
        worker = alive_workers[self.index % len(alive_workers)]
        self.index += 1
        return worker

    def dispatch(self, task):
        worker = self.select_worker()

        if not worker:
            return False, None

        return worker.process(task)   