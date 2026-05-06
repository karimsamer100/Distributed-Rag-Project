import time
import requests
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from config import WORKERS


def fetch_worker_status(worker):
    url = worker["url"]

    try:
        health = requests.get(f"{url}/health", timeout=2).json()
        metrics = requests.get(f"{url}/metrics", timeout=2).json()

        return {
            "id": worker["id"],
            "alive": True,
            "worker_id": health.get("worker_id"),
            "active": metrics.get("active_requests", 0),
            "capacity": metrics.get("max_capacity", worker["capacity"]),
            "utilization": metrics.get("utilization", 0),
            "completed": metrics.get("completed_requests", 0),
            "failed": metrics.get("failed_requests", 0),
            "avg_latency": metrics.get("avg_latency", 0),
        }

    except Exception:
        return {
            "id": worker["id"],
            "alive": False,
            "worker_id": worker["id"],
            "active": 0,
            "capacity": worker["capacity"],
            "utilization": 0,
            "completed": 0,
            "failed": 0,
            "avg_latency": 0,
        }


def main():
    while True:
        print("\033c", end="")  # clear terminal

        print("=" * 25 + " LIVE MONITORING DASHBOARD " + "=" * 25)

        for worker in WORKERS:
            snap = fetch_worker_status(worker)

            print(
                f"[{snap['id']}] "
                f"Alive={snap['alive']} | "
                f"Active={snap['active']}/{snap['capacity']} | "
                f"Util={snap['utilization']:.2f} | "
                f"Done={snap['completed']} | "
                f"Failed={snap['failed']} | "
                f"Avg Latency={snap['avg_latency']:.2f}s"
            )

        print("=" * 78)
        print("Press CTRL+C to stop dashboard.")

        time.sleep(3)


if __name__ == "__main__":
    main()