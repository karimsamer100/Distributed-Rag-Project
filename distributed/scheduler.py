import time


class Scheduler:
    def __init__(self, load_balancer, task_queue, wait_interval=0.10):
        self.lb = load_balancer
        self.task_queue = task_queue
        self.wait_interval = wait_interval

    def handle_request(self, task):
        """Synchronously handle one client request.

        Each client request runs on its own thread in run_demo.py. This method
        keeps trying until round robin chooses an alive worker with free capacity.
        """
        print(f"[Scheduler] 📩 New task {task.task_id[:6]}")
        self.task_queue.add_task(task)
        queued_task = self.task_queue.get_task()

        while True:
            worker = self.lb.select_worker()

            if worker is None:
                print(f"[Scheduler] ❌ No alive workers → {queued_task.task_id[:6]} waiting...")
                time.sleep(self.wait_interval)
                continue

            if worker.can_accept_request():
                break

            print(f"[Scheduler] ⏳ {worker.worker_id} busy → {queued_task.task_id[:6]} waiting...")
            time.sleep(self.wait_interval)

        print(f"[Scheduler] 🚀 Sending {queued_task.task_id[:6]} → {worker.worker_id}")
        self.task_queue.assign_task(queued_task, worker.worker_id)

        success, result = worker.process(queued_task)

        if success:
            self.task_queue.complete_task(queued_task.task_id, result)
            return result

        self.task_queue.fail_task(queued_task.task_id)
        print(f"[Scheduler] ❌ Task {queued_task.task_id[:6]} FAILED")
        return None
