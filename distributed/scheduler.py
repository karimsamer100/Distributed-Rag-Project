import time
import threading

class Scheduler:
    def __init__(self, load_balancer, task_queue, wait_interval=0.10):
        self.lb = load_balancer
        self.task_queue = task_queue
        self.wait_interval = wait_interval
        
        # Track which tasks are on which worker for the dashboard
        self.active_assignments = {} 
        self._lock = threading.Lock()
        
        self.threads = []
        self.running = False

    def start(self, num_threads=5):
        """Starts the background worker threads that pull from the queue."""
        print(f"[Scheduler] ⚙️ Starting {num_threads} scheduler threads...")
        self.running = True
        for i in range(num_threads):
            t = threading.Thread(target=self._worker_loop, daemon=True, name=f"SchedulerThread-{i}")
            t.start()
            self.threads.append(t)

    def _worker_loop(self):
        """Background loop that continuously processes tasks from the queue."""
        while self.running:
            # get_task() is blocking, so this thread waits until work is available
            task = self.task_queue.get_task()
            if task:
                self._assign_and_process(task)

    def _assign_and_process(self, task):
        """Finds an available worker and executes the task."""
        while True:
            worker = self.lb.select_worker()

            if worker is None:
                time.sleep(self.wait_interval)
                continue

            # Check if worker has capacity and reserve a slot
            if worker.try_acquire_slot():
                break

            time.sleep(self.wait_interval)

        # --- Track the task in active_assignments ---
        with self._lock:
            if worker.worker_id not in self.active_assignments:
                self.active_assignments[worker.worker_id] = set()
            self.active_assignments[worker.worker_id].add(task.task_id[:6])

        print(f"[Scheduler] 🚀 Sending {task.task_id[:6]} → {worker.worker_id}")
        self.task_queue.assign_task(task, worker.worker_id)
        
        # Process the task (blocks this specific scheduler thread, not the whole system)
        success, result = worker.process(task)

        # --- Remove the task once finished ---
        with self._lock:
            if worker.worker_id in self.active_assignments:
                self.active_assignments[worker.worker_id].discard(task.task_id[:6])

        if success:
            self.task_queue.complete_task(task.task_id, result)
        else:
            # This puts the task back in the queue for retry if applicable
            self.task_queue.fail_task(task.task_id)

    def handle_request(self, task):
        """Client-facing method: adds task to queue and waits for its specific result."""
        print(f"[Scheduler] 📩 New task {task.task_id[:6]}")
        
        if not self.task_queue.add_task(task):
            print(f"[Scheduler] ❌ Queue full, rejecting {task.task_id[:6]}")
            return {"status": "REJECTED"}

        # Wait for one of the background threads to finish our specific task
        task.completion_event.wait()
        return task.result

    def get_active_tasks(self, worker_id):
        """Allows the dashboard to safely read the active tasks."""
        with self._lock:
            return list(self.active_assignments.get(worker_id, set()))
