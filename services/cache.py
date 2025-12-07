import redis
from conf.config import settings
import redis.exceptions

try:
    r = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True,
    )
    r.ping()
    print("Redis connection established successfully.")
except redis.exceptions.ConnectionError as e:
    print(
        f"Error connecting to Redis at {settings.redis_host}:{settings.redis_port}. Please check the server status. Error: {e}"
    )
    r = None

redis_client = r
