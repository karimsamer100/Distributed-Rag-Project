from queue import Queue
from threading import Lock

class TaskQueue:
    def __init__(self, max_size=1000):
        self.max_size = max_size
        self.queue = Queue(maxsize=max_size)
        self.lock = Lock()

        self.tasks = {}          # task_id → Task
        self.in_progress = {}    # task_id → worker_id

    # Add new task
    def add_task(self, task):
        with self.lock:
            if self.queue.full():
                return False
            self.tasks[task.task_id] = task
            self.queue.put(task)
            return True

    # Get next task (blocking)
    def get_task(self):
        return self.queue.get()

    # Assign task to worker
    def assign_task(self, task, worker_id):
        with self.lock:
            task.assign(worker_id)
            self.in_progress[task.task_id] = worker_id

    # Mark task complete
    def complete_task(self, task_id, result):
        with self.lock:
            task = self.tasks.get(task_id)
            if task:
                task.complete(result)
                self.in_progress.pop(task_id, None)
                task.completion_event.set()  # 🔔 Signal the client!

    # Handle failure (retry or drop)
    def fail_task(self, task_id):
        with self.lock:
            task = self.tasks.get(task_id)
            if not task:
                return

            task.retry_count += 1   # 🔥 IMPORTANT FIX
            task.fail()
            self.in_progress.pop(task_id, None)

            if task.retry_count <= task.max_retries:
                print(f"[RETRY] Task {task_id[:6]} attempt {task.retry_count}")
                self.queue.put(task)
            else:
                print(f"[DROP] Task {task_id[:6]} exceeded max retries")
                task.completion_event.set()  # 🔔 Signal the client! (failed/dropped)

    def size(self):
        return self.queue.qsize()

    def recover_worker_tasks(self, worker_id):
        """Finds all tasks assigned to a failed worker and puts them back in the queue."""
        with self.lock:
            tasks_to_rescue = [
                tid for tid, wid in self.in_progress.items() if wid == worker_id
            ]
            
            if not tasks_to_rescue:
                return
                
            print(f"[RECOVERY] 🚑 Rescuing {len(tasks_to_rescue)} tasks from failed {worker_id}")
            for tid in tasks_to_rescue:
                task = self.tasks.get(tid)
                if task:
                    # Mark as failed locally so it can be retried
                    task.fail()
                    self.in_progress.pop(tid, None)
                    # Put back in the master queue
                    self.queue.put(task)
