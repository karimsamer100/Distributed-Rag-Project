import threading
import time

class Scheduler:
    def __init__(self, load_balancer, task_queue, wait_interval=0.10):
        self.lb = load_balancer
        self.task_queue = task_queue
        self.wait_interval = wait_interval
        self.running = False
        self.worker_threads = []

    def start(self, num_threads=4):
        """Start the background worker management threads."""
        self.running = True
        for i in range(num_threads):
            t = threading.Thread(target=self._worker_loop, name=f"WorkerManager-{i}")
            t.daemon = True
            t.start()
            self.worker_threads.append(t)
        print(f"[Scheduler] 🛠️ Started {num_threads} background worker managers.")

    def _worker_loop(self):
        """Background loop that pulls tasks from the queue and finds workers."""
        while self.running:
            # 1. Get task from queue (This blocks until a task is available)
            task = self.task_queue.get_task()
            
            # 2. Find a free worker slot
            busy_logged = False
            worker = None
            while self.running:
                worker = self.lb.select_worker()

                if worker is None:
                    if not busy_logged:
                        print(f"[Scheduler] ❌ No alive workers → {task.task_id[:6]} waiting in queue manager...")
                        busy_logged = True
                    time.sleep(self.wait_interval)
                    continue

                if worker.try_acquire_slot():
                    break # Success!

                if not busy_logged:
                    print(f"[Scheduler] ⏳ All workers busy → {task.task_id[:6]} waiting for slot...")
                    busy_logged = True
                time.sleep(self.wait_interval)

            if not self.running:
                break

            # 3. Process the task
            print(f"[Scheduler] 🚀 Sending {task.task_id[:6]} → {worker.worker_id}")
            self.task_queue.assign_task(task, worker.worker_id)
            
            success, result = worker.process(task)

            if success:
                self.task_queue.complete_task(task.task_id, result)
            else:
                # This automatically handles the retry count and puts it back in queue if needed
                self.task_queue.fail_task(task.task_id)
                print(f"[Scheduler] ❌ Task {task.task_id[:6]} FAILED on {worker.worker_id}")

    def handle_request(self, task):
        """
        Client-facing method. Adds task to queue and waits for completion signal.
        """
        print(f"[Scheduler] 📩 New request received: {task.task_id[:6]}")
        
        # 1. Try to enter the queue
        if not self.task_queue.add_task(task):
            print(f"[Scheduler] ❌ QUEUE FULL → Task {task.task_id[:6]} rejected")
            task.reject()
            return {"status": "REJECTED"}
        
        # 2. Wait for the background worker manager to finish it
        # This blocks the client thread but NOT the system
        task.completion_event.wait()
        
        # 3. Return the final result (success or fail)
        if task.status == "COMPLETED":
            return task.result
        
        # If it reached here, it was either DROPPED (too many retries) or REJECTED
        return None
    def get_active_tasks(self, worker_id):
        """Returns a list of active task IDs for a specific worker."""
        with self.task_queue.lock:
            return [
                f"Req-{self.task_queue.tasks[tid].user_id}"
                for tid, wid in self.task_queue.in_progress.items()
                if wid == worker_id and tid in self.task_queue.tasks
            ]
