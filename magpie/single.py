"""電腦版只開一個 Magpie 視窗。

第一個視窗在 127.0.0.1 開一個只給本機用的小埠，把埠號和一組隨機密碼寫進 Magpie/window.lock。
之後再打開 Magpie（雙擊圖示、工作列右鍵選單）時，先把要做的事傳給已經開著的視窗，自己就結束；
已經開著的視窗會跳到最前面，並做那件事。

只接受固定的幾個動作（COMMANDS），不會執行收到的任何其他內容；密碼不對的連線直接丟掉。
只用標準函式庫（a-Shell 也能 import，但手機上不會用到）。
"""
import json
import os
import secrets
import socket
import threading

from . import jsonfile, paths

COMMANDS = ("show", "grab-clipboard", "run-queue", "history")
FLAG_TO_COMMAND = {"--grab-clipboard": "grab-clipboard", "--run-queue": "run-queue", "--history": "history"}


def lock_file():
    return paths.home() / "window.lock"


def command_from_flags(flags):
    for flag in flags:
        if flag in FLAG_TO_COMMAND:
            return FLAG_TO_COMMAND[flag]
    return "show"


def send(command, timeout=1.5):
    """把動作交給已經開著的視窗。成功（那個視窗回了 ok）回傳 True；沒有開著的視窗回傳 False。"""
    if command not in COMMANDS:
        return False
    info = jsonfile.read(lock_file(), {})
    if not isinstance(info, dict) or not info.get("port") or not info.get("token"):
        return False
    try:
        with socket.create_connection(("127.0.0.1", int(info["port"])), timeout=timeout) as s:
            s.sendall((json.dumps({"token": info["token"], "cmd": command}) + "\n").encode("utf-8"))
            s.settimeout(timeout)
            return s.recv(16).strip() == b"ok"
    except (OSError, ValueError):
        return False                                    # 上次沒正常關掉留下的 lock：當作沒有開著的視窗


class Server:
    """第一個視窗：在背景收其他 Magpie 傳來的動作，交給 on_command（在背景執行緒呼叫，請自己轉回主執行緒）。"""

    def __init__(self, on_command):
        self.on_command = on_command
        self.token = secrets.token_hex(16)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self._stop = False
        jsonfile.write(lock_file(), {"port": self.port, "token": self.token, "pid": os.getpid()})
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while not self._stop:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            with conn:
                try:
                    conn.settimeout(2)
                    data = b""
                    while not data.endswith(b"\n") and len(data) < 1024:
                        chunk = conn.recv(256)
                        if not chunk:
                            break
                        data += chunk
                    msg = json.loads(data.decode("utf-8"))
                except (OSError, ValueError, UnicodeDecodeError):
                    continue
                if not isinstance(msg, dict) or not secrets.compare_digest(str(msg.get("token", "")), self.token):
                    continue
                cmd = msg.get("cmd")
                if cmd not in COMMANDS:
                    continue
                try:
                    conn.sendall(b"ok\n")
                except OSError:
                    pass
                self.on_command(cmd)

    def close(self):
        self._stop = True
        try:
            self.sock.close()
        except OSError:
            pass
        info = jsonfile.read(lock_file(), {})
        if isinstance(info, dict) and info.get("token") == self.token:
            try:
                lock_file().unlink()
            except OSError:
                pass
