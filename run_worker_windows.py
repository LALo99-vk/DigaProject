# run_worker_windows.py (Windows safe, RQ-version tolerant)
import os
from redis import Redis
from rq import Worker

# Read redis URL from env or fallback
redis_url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
conn = Redis.from_url(redis_url)

if __name__ == "__main__":
    print("✅ RQ Worker (Windows Mode) connected to:", redis_url)
    # Create worker with explicit connection (avoids importing Connection)
    worker = Worker(["default"], connection=conn)
    # Work continuously without forking (Windows compatible)
    worker.work(burst=False, with_scheduler=False)
