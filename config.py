WORKERS = [
    {
        "id": "Mawada",
        "url": "https://ankle-footprint-anger.ngrok-free.dev/",
        "capacity": 4,
    },
    {
        "id": "Zeyad",
        "url": "https://overkill-symphony-catnip.ngrok-free.dev/",
        "capacity": 4,
    },
    {
        "id": "Madonna",
        "url": "https://impure-oil-spleen.ngrok-free.dev/",
        "capacity": 1,
    },
    {
        "id": "Karim",
        "url": "https://diocese-automated-catty.ngrok-free.dev/",
        "capacity": 4,
    },
]

LOAD_BALANCING_STRATEGY = "round_robin"
# Options:
# "round_robin"
# "least_connections"
# "load_aware"

NUM_REQUESTS = 10
DELAY_BETWEEN_REQUESTS = 0

SCHEDULER_THREADS = 6