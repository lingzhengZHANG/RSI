"""用 pty 驱动 CodeBuddy Code 原生 CLI 的 TUI 完成 /login（中文站），并尝试自动打开授权页。

背景：WorkBuddy 内置的 codebuddy-lite-wb.mjs 是 headless 包（无 TUI，不能 /login）；
原生构建 ~/.local/bin/codebuddy 有完整 TUI。这里用 pty 走：信任目录 → /login →
选「Log in via Chinese Site」→ 拿到 https://copilot.tencent.com/login?platform=CLI&state=... 授权链接
→ 尝试用 `open` 打开浏览器 → 等待授权完成。

用法：
    python3 bin/wb-login-pty.py            # 打开授权页并等待 240s
    CLI_WAIT=60 python3 bin/wb-login-pty.py # 自定义等待秒数
"""
import os
import pty
import re
import select
import subprocess
import sys
import time

CLI_BIN = os.environ.get("CLI_BIN", os.path.expanduser("~/.local/bin/codebuddy"))
CLI_CWD = os.environ.get("CLI_CWD", "/tmp")
WAIT = int(os.environ.get("CLI_WAIT", "240"))
URL_RE = re.compile(r"https://copilot\.tencent\.com/login\?[^\s\"']+")
OK_RE = re.compile(r"(登录成功|已登录|Logged in|Login successful|欢迎|Welcome)", re.I)

pid, fd = pty.fork()
if pid == 0:
    os.chdir(CLI_CWD)
    os.environ["TERM"] = "xterm-256color"
    os.execv(CLI_BIN, [CLI_BIN])

buf = bytearray()
steps = [b"\r", b"/login\r", b"\r"]
step_i = 0
opened = False
login_url = ""
done = False
deadline = time.time() + WAIT + 30

while time.time() < deadline:
    r, _, _ = select.select([fd], [], [], 1.0)
    if r:
        try:
            data = os.read(fd, 65536)
        except OSError:
            break
        if not data:
            break
        buf.extend(data)

    text = buf.decode("utf-8", "replace")
    m = URL_RE.search(text)
    if m and not opened:
        login_url = m.group(0)
        opened = True
        print(f"[login] 授权链接: {login_url}", flush=True)
        try:
            subprocess.Popen(["open", login_url], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            print("[login] 已尝试用默认浏览器打开", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"[login] 打开浏览器失败: {e}", flush=True)

    if step_i < len(steps) and len(buf) > 200:
        time.sleep(1.5)
        os.write(fd, steps[step_i])
        step_i += 1

    if opened and OK_RE.search(text):
        done = True
        break

try:
    os.write(fd, b"\x03")
    time.sleep(0.3)
    os.close(fd)
except OSError:
    pass
try:
    os.waitpid(pid, os.WNOHANG)
except ChildProcessError:
    pass

text = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", buf.decode("utf-8", "replace"))
text = re.sub(r"\x1b\][^\x07]*\x07", "", text)
text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
print("=" * 20, "最终画面", "=" * 20)
print(text[-1500:])
print("=" * 20)
print("结果:", "登录流程已完成" if done else "未检测到登录成功标记（可能需要人工在浏览器点授权）")
if login_url:
    print("授权链接:", login_url)
sys.exit(0 if done else 2)
