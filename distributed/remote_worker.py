import threading
import time
import requests


class RemoteWorker:
    def __init__(self, worker_id, base_url, max_capacity=1, on_offline=None):
        self.worker_id = worker_id
        self.base_url = base_url.rstrip("/")
        self.max_capacity = max_capacity
        self.on_offline = on_offline

        self.is_alive = False
        self.active_requests = 0

        self.completed_requests = 0
        self.failed_requests = 0
        self.total_latency = 0.0
        self.cached_remote_metrics = None
        self.has_connected = False

        self._lock = threading.Lock()

    def try_acquire_slot(self):
        with self._lock:
            if self.is_alive and self.active_requests < self.max_capacity:
                self.active_requests += 1
                return True
            return False

    def process(self, task):
        start_time = time.time()

        try:
            response = requests.post(
                f"{self.base_url}/process",
                json={
                    "task_id": task.task_id,
                    "query": task.query,
                },
                timeout=180,
            )

            response.raise_for_status()
            data = response.json()

            if not data.get("success"):
                raise RuntimeError(data.get("error", "Worker returned failure"))

            latency = time.time() - start_time

            with self._lock:
                self.completed_requests += 1
                self.total_latency += latency

            return True, {
                "answer": data["answer"],
                "latency": latency,
                "worker_id": self.worker_id,
                "task_id": task.task_id,
            }

        except Exception as error:
            with self._lock:
                self.failed_requests += 1
                self.is_alive = False

            print(f"[{self.worker_id}] Remote worker failed: {error}")
            return False, None

        finally:
            with self._lock:
                self.active_requests -= 1

    def check_health(self):
        try:
            response = requests.get(
                f"{self.base_url}/health",
                timeout=3,
            )

            if response.status_code == 200:
                self.is_alive = True
                return True

        except Exception:
            pass

        self.is_alive = False
        return False

    def start_heartbeat(self, interval=5):
        thread = threading.Thread(
            target=self._heartbeat_loop,
            args=(interval,),
            daemon=True,
            name=f"heartbeat-{self.worker_id}",
        )
        thread.start()

    def _heartbeat_loop(self, interval):
        while True:
            was_alive = self.is_alive
            alive_now = self.check_health()

            if was_alive and not alive_now:
                print(f"[{self.worker_id}] OFFLINE")
                if self.on_offline:
                    self.on_offline(self.worker_id)

            if not was_alive and alive_now:
                if not self.has_connected:
                    print(f"[{self.worker_id}] ONLINE")
                    self.has_connected = True
                else:
                    print(f"[{self.worker_id}] RECOVERED")

            # Fetch metrics in the background heartbeat thread
            if alive_now:
                self.cached_remote_metrics = self.fetch_metrics()

            time.sleep(interval)

    def snapshot(self):
        with self._lock:
            avg_latency = 0.0 if self.completed_requests == 0 else self.total_latency / self.completed_requests

            snap = {
                "worker_id": self.worker_id,
                "alive": self.is_alive,
                "active": self.active_requests,
                "capacity": self.max_capacity,
                "completed": self.completed_requests,
                "failed": self.failed_requests,
                "avg_latency": avg_latency,
            }

        remote_metrics = self.cached_remote_metrics
        if remote_metrics:
            # We keep local tracking for active/completed/capacity so the 
            # Dashboard matches the Master's perspective of the experiment.
            snap["utilization"] = remote_metrics.get("utilization", 0.0)
            snap["remote_total_done"] = remote_metrics.get("completed_requests", 0)
        else:
            snap["utilization"] = 0.0

        return snap
        
    def fetch_metrics(self):
        try:
            response = requests.get(
                f"{self.base_url}/metrics",
                timeout=3,
            )
            response.raise_for_status()
            return response.json()
        except Exception:
            return None