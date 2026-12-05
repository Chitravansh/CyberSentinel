import atexit
import sys
import threading
import time
from collections import deque

from hypertube.utils.logging.HypertubeLogSettings import HypertubeLogSettings
from hypertube.utils.logging.LogLineFormatter import LogLineFormatter
from hypertube.utils.logging.LogsLevel import LogsLevel


class AsyncLogSink(object):
    FLUSH_INTERVAL = 0.1
    MAX_BATCH_SIZE = 1024

    _queue = deque()
    _signal = threading.Event()
    _lock = threading.Lock()
    _capacity = HypertubeLogSettings.QUEUE_CAPACITY

    _queued = 0
    _dropped = 0
    _failures = 0
    _writer_parked = False
    _enqueued_count = 0
    _written_count = 0
    _writer = None

    @staticmethod
    def enqueue(entry):
        if AsyncLogSink._writer is None:
            AsyncLogSink._start()

        with AsyncLogSink._lock:
            if AsyncLogSink._queued >= AsyncLogSink._capacity:
                AsyncLogSink._dropped += 1
                return False

            AsyncLogSink._queued += 1
            AsyncLogSink._queue.append(entry)
            AsyncLogSink._enqueued_count += 1

        if AsyncLogSink._writer_parked:
            AsyncLogSink._signal.set()

        return True

    @staticmethod
    def flush(timeout):
        target = AsyncLogSink._enqueued_count
        deadline = time.monotonic() + timeout

        while AsyncLogSink._written_count < target:
            if time.monotonic() >= deadline:
                return False

            AsyncLogSink._signal.set()
            time.sleep(0.001)

        return True

    @staticmethod
    def failure_count():
        return AsyncLogSink._failures

    @staticmethod
    def _start():
        with AsyncLogSink._lock:
            if AsyncLogSink._writer is not None:
                return

            writer = threading.Thread(target=AsyncLogSink._writer_loop, name="hypertube-log-writer", daemon=True)
            writer.start()
            AsyncLogSink._writer = writer

        atexit.register(AsyncLogSink.flush, 2.0)

    @staticmethod
    def _writer_loop():
        while True:
            try:
                if AsyncLogSink._drain_once() == 0:
                    AsyncLogSink._park()
            except Exception as exception:
                AsyncLogSink._report_failure(exception)
                time.sleep(AsyncLogSink.FLUSH_INTERVAL)

    @staticmethod
    def _drain_once():
        batch = []

        with AsyncLogSink._lock:
            dropped = AsyncLogSink._dropped
            AsyncLogSink._dropped = 0

        if dropped > 0:
            LogLineFormatter.append(
                batch,
                LogsLevel.Warning,
                "Hypertube log queue overflowed, dropped {0} messages".format(dropped),
                None)

        count = 0
        queue = AsyncLogSink._queue
        while count < AsyncLogSink.MAX_BATCH_SIZE:
            try:
                entry = queue.popleft()
            except IndexError:
                break

            count += 1
            entry.append_to(batch)

        if count > 0:
            with AsyncLogSink._lock:
                AsyncLogSink._queued -= count

        if batch:
            out = sys.stdout
            out.write("\n".join(batch) + "\n")
            out.flush()

        if count > 0:
            with AsyncLogSink._lock:
                AsyncLogSink._written_count += count

        return count

    @staticmethod
    def _report_failure(exception):
        AsyncLogSink._failures += 1
        if AsyncLogSink._failures > 1:
            return

        try:
            sys.stderr.write(
                "[Graftcode:Error] hypertube log writer failed, messages may be lost: "
                + repr(exception) + "\n")
        except Exception:
            pass

    @staticmethod
    def _park():
        AsyncLogSink._writer_parked = True
        if not AsyncLogSink._queue:
            AsyncLogSink._signal.wait(AsyncLogSink.FLUSH_INTERVAL)

        AsyncLogSink._signal.clear()
        AsyncLogSink._writer_parked = False
