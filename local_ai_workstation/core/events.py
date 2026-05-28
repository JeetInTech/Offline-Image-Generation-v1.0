import json
import queue
import threading
import time
from typing import Any


class EventBus:
    def __init__(self) -> None:
        self._subscribers: set[queue.Queue] = set()
        self._lock = threading.Lock()

    def subscribe(self) -> queue.Queue:
        q: queue.Queue = queue.Queue()
        with self._lock:
            self._subscribers.add(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            self._subscribers.discard(q)

    def publish(self, event: str, payload: dict[str, Any] | None = None) -> None:
        message = {
            "event": event,
            "payload": payload or {},
            "ts": time.time(),
        }
        with self._lock:
            subscribers = list(self._subscribers)
        for subscriber in subscribers:
            subscriber.put(message)

    @staticmethod
    def encode_sse(message: dict[str, Any]) -> bytes:
        event = message.get("event", "message")
        data = json.dumps(message.get("payload", {}), ensure_ascii=True)
        return f"event: {event}\ndata: {data}\n\n".encode("utf-8")


event_bus = EventBus()
