"""有沒有網路：連得上就算有（很快就判斷，不會卡住）。"""
import socket

_TARGETS = (("1.1.1.1", 443), ("8.8.8.8", 53), ("github.com", 443))


def online(timeout=3.0):
    for host, port in _TARGETS:
        try:
            with socket.create_connection((host, port), timeout=timeout):
                return True
        except OSError:
            continue
    return False
