"""A socket-free event loop for ASGI contract tests in restricted Windows runners."""

import asyncio
import sys


def loop_factory():
    if sys.platform != "win32":
        return asyncio.new_event_loop()

    class NoWakeupSocket:
        def fileno(self):
            return -1

    class SocketFreeTestLoop(asyncio.ProactorEventLoop):
        # The IOCP completion port needs no internal TCP socket for these in-process requests.
        # A bounded timer lets thread-pool completions wake the loop without that socket.
        def _make_self_pipe(self):
            self._ssock = None
            self._csock = NoWakeupSocket()

        def _close_self_pipe(self):
            pass

        def _write_to_self(self):
            pass

        def _loop_self_reading(self, future=None):
            pass

        def heartbeat(self):
            self.call_later(.01, self.heartbeat)

    loop = SocketFreeTestLoop()
    loop.heartbeat()
    return loop
