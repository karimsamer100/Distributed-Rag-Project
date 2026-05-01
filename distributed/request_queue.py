from queue import Queue
from threading import Lock

class TaskQueue:
    def __init__(self):
        self.queue = Queue()
        self.lock = Lock()

        # tracking
        self.tasks = {}          # task_id → Task
        self.in_progress = {}    # task_id → worker_id

    # Add new task
    def add_task(self, task):
        with self.lock:
            self.tasks[task.task_id] = task
            self.queue.put(task)

    # Get next task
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

    # Handle failure (retry or drop)
    def fail_task(self, task_id):
        with self.lock:
            task = self.tasks.get(task_id)
            if not task:
                return

            task.fail()
            self.in_progress.pop(task_id, None)

            if task.retry_count <= task.max_retries:
                print(f"[RETRY] Task {task_id[:6]} attempt {task.retry_count}")
                self.queue.put(task)
            else:
                task.drop()
                print(f"[DROP] Task {task_id[:6]} exceeded max retries")

    # Reassign all tasks of a failed worker
    def reassign_worker_tasks(self, worker_id):
        with self.lock:
            to_reassign = [
                task_id for task_id, w in self.in_progress.items()
                if w == worker_id
            ]

            for task_id in to_reassign:
                task = self.tasks[task_id]
                task.fail()

                if task.retry_count <= task.max_retries:
                    print(f"[REASSIGN] Task {task_id[:6]} attempt {task.retry_count}")
                    self.queue.put(task)
                else:
                    task.drop()
                    print(f"[DROP] Task {task_id[:6]} exceeded max retries")

                self.in_progress.pop(task_id)

    def size(self):
        return self.queue.qsize()