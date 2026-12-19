"""Linux inotify watcher used by the ClearText stdlib contracts.

A thin ctypes bridge over `inotify_init1`/`inotify_add_watch` so `.ct` code can wait on
directory changes without polling. Returned events are paths (directory + entry name).
"""
from __future__ import annotations

import ctypes
import os
import select
import struct

_libc = ctypes.CDLL(None, use_errno=True)
_libc.inotify_init1.argtypes = [ctypes.c_int]
_libc.inotify_init1.restype = ctypes.c_int
_libc.inotify_add_watch.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
_libc.inotify_add_watch.restype = ctypes.c_int

_IN_MODIFY = 0x00000002
_IN_CLOSE_WRITE = 0x00000008
_IN_MOVED_FROM = 0x00000040
_IN_MOVED_TO = 0x00000080
_IN_CREATE = 0x00000100
_IN_DELETE = 0x00000200
_MASK = (_IN_MODIFY | _IN_CLOSE_WRITE | _IN_MOVED_FROM | _IN_MOVED_TO
         | _IN_CREATE | _IN_DELETE)


class InotifyWatcher:
    def __init__(self, path: str):
        self.path = str(path)
        fd = _libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
        if fd < 0:
            err = ctypes.get_errno()
            raise OSError(err, f"inotify_init1 failed: {os.strerror(err)}")
        wd = _libc.inotify_add_watch(fd, self.path.encode("utf-8"), _MASK)
        if wd < 0:
            err = ctypes.get_errno()
            os.close(fd)
            raise OSError(err, f"inotify_add_watch failed for {self.path}: {os.strerror(err)}")
        self.fd = fd
        self.wd = wd
        self.closed = False

    def poll(self, timeout_ms: int = 0) -> list[str]:
        if self.closed:
            raise OSError("watch is closed")
        timeout = max(0.0, float(timeout_ms)) / 1000.0
        ready, _, _ = select.select([self.fd], [], [], timeout)
        if not ready:
            return []
        events: list[str] = []
        try:
            data = os.read(self.fd, 65536)
        except BlockingIOError:
            return []
        offset = 0
        while offset + 16 <= len(data):
            _wd, mask, _cookie, length = struct.unpack_from("iIII", data, offset)
            offset += 16
            raw_name = data[offset:offset + length].split(b"\0", 1)[0]
            offset += length
            name = raw_name.decode("utf-8", errors="replace")
            if name:
                full = os.path.join(self.path, name)
                if full not in events:
                    events.append(full)
        return events

    def close(self) -> bool:
        if not self.closed:
            os.close(self.fd)
            self.closed = True
        return True
