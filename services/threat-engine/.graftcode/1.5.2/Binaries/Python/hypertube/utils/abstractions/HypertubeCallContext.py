import threading


class HypertubeCallContext:

    def __init__(self):
        self.items = []
        self._disposed = False
        self._lock = threading.Lock()

    def dispose(self):
        with self._lock:
            if self._disposed:
                return
            self._disposed = True

        for item in reversed(self.items):
            dispose = getattr(item, "dispose", None) or getattr(item, "close", None)
            if callable(dispose):
                dispose()

    def close(self):
        self.dispose()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.dispose()
        return False
