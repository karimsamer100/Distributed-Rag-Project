import time

class Scheduler:
    def __init__(self, load_balancer, max_retries=3, retry_delay=0.05):
        self.lb = load_balancer
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    def handle_request(self, task):
        print(f"[Scheduler] Handling task {task.task_id[:6]}")

        for attempt in range(self.max_retries + 1):
            worker = self.lb.select_worker()

            if not worker:
                print("[Scheduler] No available workers")
                return None

            success, result = worker.process(task)

            if success:
                return result

            print(f"[Scheduler] Retry {attempt+1} for task {task.task_id[:6]}")
            time.sleep(self.retry_delay)

        print(f"[Scheduler] Task {task.task_id[:6]} FAILED after retries")
        return None