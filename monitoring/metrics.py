class MetricsCollector:
    def __init__(self, workers, scheduler):
        self.workers = workers
        self.scheduler = scheduler

    def get_system_snapshot(self):
        """Merges worker stats with the scheduler's task ledger."""
        snapshots = []
        for worker in self.workers:
            snap = worker.snapshot()
            
            # Fetch the active tasks for this specific worker directly from the Scheduler
            active_list = self.scheduler.get_active_tasks(worker.worker_id)
            
            # Inject it into the dictionary for the dashboard to read
            snap['active_tasks'] = active_list
            snapshots.append(snap)
            
        return snapshots