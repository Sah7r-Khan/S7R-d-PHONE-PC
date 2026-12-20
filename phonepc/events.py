"""Realtime event bus: watcher events (call, sms, otp, blocked, heal) -> Server-Sent Events subscribers."""
import queue
import threading
import time

_subs = []
_lock = threading.Lock()


def subscribe():
    q = queue.Queue(maxsize=200)
    with _lock:
        _subs.append(q)
    return q


def unsubscribe(q):
    with _lock:
        if q in _subs:
            _subs.remove(q)


def publish(kind, **data):
    evt = {"type": kind, "time": time.time(), **data}
    with _lock:
        for q in list(_subs):
            try:
                q.put_nowait(evt)
            except queue.Full:
                pass
