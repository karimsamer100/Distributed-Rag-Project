import uuid
import time
import threading

class TaskStatus:
    PENDING = "PENDING"
    ASSIGNED = "ASSIGNED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    DROPPED = "DROPPED"
    REJECTED = "REJECTED"


class Task:
    def __init__(self, query, user_id=None):
        self.task_id = str(uuid.uuid4())
        self.query = query
        self.user_id = user_id

        self.status = TaskStatus.PENDING

        self.assigned_worker = None
        self.result = None
        self.completion_event = threading.Event()

        self.created_at = time.time()
        self.started_at = None
        self.completed_at = None

        # 🔥 Retry logic
        self.retry_count = 0
        self.max_retries = 3

    def assign(self, worker_id):
        self.status = TaskStatus.ASSIGNED
        self.assigned_worker = worker_id
        self.started_at = time.time()

    def complete(self, result):
        self.status = TaskStatus.COMPLETED
        self.result = result
        self.completed_at = time.time()

    def fail(self):
        self.status = TaskStatus.FAILED
        self.assigned_worker = None
        self.retry_count += 1

    def reject(self):
        self.status = TaskStatus.REJECTED

    def drop(self):
        self.status = TaskStatus.DROPPED

    def __repr__(self):
        return f"<Task {self.task_id[:6]} status={self.status} retries={self.retry_count}>"