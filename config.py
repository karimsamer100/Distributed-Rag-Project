WORKERS = [
    {
        "id": "worker-1",
        "url": "http://localhost:8001",
        "capacity": 2,
    },
    {
        "id": "worker-2",
        "url": "http://localhost:8002",
        "capacity": 2,
    },
]

LOAD_BALANCING_STRATEGY = "round_robin"

NUM_REQUESTS = 10
DELAY_BETWEEN_REQUESTS = 0.5

SCHEDULER_THREADS = 6