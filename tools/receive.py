"""收更新（開發者用，在你電腦的 GitHub Desktop 資料夾 D:\\Magpie 執行；雙擊 收更新.bat 就會跑這個）。

1. 抓 GitHub 上 Claude 準備好的 pending 分支
2. 確認雲端測試（GitHub Actions：Windows、Mac、Linux）全部通過；還在跑就每 30 秒查一次，最多等 15 分鐘
3. 套用到你的資料夾，在你的電腦上再跑一次全部測試
4. 都通過 → 推到 main（發佈）。手機上的 Magpie 下次有網路時會自動更新到這一版
任何一步沒過：不發佈，資料夾恢復原狀。
第 2 步之後，用你電腦上現在這一版檢查新版（v0.6.6）：多了會連網、叫別的程式的地方，或動到檢查本身，才會停下來問你；
從 Yeep Hub 在背景收時直接跳出視窗問。
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "Yeep112/Magpie"
WAIT_MAX = 15 * 60
WAIT_STEP = 30


def find_git():
    """找 git：PATH → Git for Windows → GitHub Desktop 內建的 git。"""
    path = shutil.which("git")
    if path:
        return path
    cands = []
    for env in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        base = os.environ.get(env)
        if base:
            cands.append(os.path.join(base, "Git", "cmd", "git.exe"))
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        cands.append(os.path.join(local, "Programs", "Git", "cmd", "git.exe"))
        cands += sorted(glob.glob(os.path.join(local, "GitHubDesktop", "app-*", "resources", "app", "git",
                                               "cmd", "git.exe")), reverse=True)
    return next((c for c in cands if os.path.isfile(c)), None)


def summarize_runs(runs):
    """GitHub check-runs → (狀態, 說明)。狀態：success / running / failure / none。"""
    if not runs:
        return "none", "這個版本還沒有雲端測試紀錄"
    names = lambda rs: "、".join(sorted({r.get("name", "?") for r in rs}))
    waiting = [r for r in runs if r.get("status") != "completed"]
    bad = [r for r in runs if r.get("status") == "completed"
           and r.get("conclusion") not in ("success", "skipped", "neutral")]
    if bad:
        return "failure", f"沒有通過：{names(bad)}"
    if waiting:
        return "running", f"還在跑：{names(waiting)}"
    return "success", f"全部通過：{names(runs)}"


RATE = {"reset": 0}           # GitHub 查詢次數用完時，幾點恢復（epoch 秒）
_TOKEN = {"done": False, "value": None}


def gh_token(run=None):
    """這台電腦 GitHub Desktop／Git 已經登入的帳號（v0.5.4，使用者同意；和 yeep-core 的 ghauth 一樣的做法）：
    `git credential fill`，不跳登入視窗；只放記憶體、只用在 api.github.com。YEEP_NO_GH_TOKEN=1 → 不借用。"""
    if os.environ.get("YEEP_NO_GH_TOKEN"):
        return None
    for k in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(k):
            return os.environ[k].strip()
    if _TOKEN["done"]:
        return _TOKEN["value"]
    _TOKEN["done"] = True
    git = find_git()
    if not git and run is None:
        return None
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_ASKPASS="", SSH_ASKPASS="")
    kw = {"creationflags": 0x08000000} if sys.platform.startswith("win") else {}
    try:
        p = (run or subprocess.run)([git or "git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                                    timeout=10, env=env, **kw)
    except Exception:  # noqa: BLE001
        return None
    if getattr(p, "returncode", 1) == 0:
        for line in (p.stdout or "").splitlines():
            if line.startswith("password=") and line[9:].strip():
                _TOKEN["value"] = line[9:].strip()
    return _TOKEN["value"]


def rate_limited(err, now=None):
    """HTTP 403／429 而且是查詢次數用完 → 幾點恢復（epoch 秒）；不是 → None。"""
    code = getattr(err, "code", None)
    hdr = getattr(err, "headers", None)
    if code not in (403, 429):
        return None
    now = time.time() if now is None else now
    remaining = str(hdr.get("X-RateLimit-Remaining", "")) if hdr is not None else ""
    if remaining != "0" and code != 429 and "rate limit" not in str(err).lower():
        return None
    try:
        reset = int((hdr.get("X-RateLimit-Reset") if hdr is not None else 0) or 0)
    except (TypeError, ValueError):
        reset = 0
    return reset or int(now) + 3600


def ci_status(sha, opener=None):
    """→ (狀態, 說明)。狀態：success / running / failure / none / ratelimit（GitHub 查詢次數用完）/ error。"""
    url = f"https://api.github.com/repos/{REPO}/commits/{sha}/check-runs?per_page=100"
    base = {"User-Agent": "Magpie-receive", "Accept": "application/vnd.github+json"}
    tok = gh_token()
    for hdr in ([dict(base, Authorization=f"Bearer {tok}")] if tok else []) + [base]:
        try:
            req = urllib.request.Request(url, headers=hdr)
            with (opener or urllib.request.urlopen)(req, timeout=15) as r:
                runs = json.loads(r.read().decode("utf-8")).get("check_runs", [])
            return summarize_runs(runs)
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 401 and "Authorization" in hdr:
                _TOKEN["value"] = None             # 登入過期：這次不借用，再試一次
                continue
            reset = rate_limited(e)
            if reset:
                RATE["reset"] = reset
                return "ratelimit", f"GitHub 每小時的查詢次數用完了，{time.strftime('%H:%M', time.localtime(reset))} 恢復"
            return "error", f"讀不到雲端測試結果（{e}）"
    return "error", "讀不到雲端測試結果"


def parse_version(v):
    nums = [int(x) for x in re.findall(r"\d+", str(v))[:3]]
    return tuple(nums + [0] * (3 - len(nums)))


class Git:
    def __init__(self, exe, root):
        self.exe, self.root = exe, root

    def __call__(self, *args, check=True):
        p = subprocess.run([self.exe, *args], cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, encoding="utf-8", errors="replace")
        if check and p.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} 失敗：\n{p.stdout.strip()}")
        return p.stdout.strip()

    def ok(self, *args):
        return subprocess.run([self.exe, *args], cwd=self.root, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0


def run_tests(root):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", MAGPIE_TEST_NO_NETWORK="1")
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=root, env=env)
    return p.returncode == 0


def version_at(git, ref):
    text = git("show", f"{ref}:magpie/__init__.py", check=False)
    m = re.search(r'__version__\s*=\s*"([^"]+)"', text)
    return m.group(1) if m else None


def _rm():
    """tools/receivemark.py（兩邊收更新互相提醒）；import 不到就不記（收更新照樣跑）。"""
    try:
        here = str(Path(__file__).resolve().parent)
        if here not in sys.path:
            sys.path.insert(0, here)
        import receivemark
        return receivemark
    except Exception:  # noqa: BLE001
        return None


def approve(git, version, log):
    """用這台電腦上現在這一版檢查新版（tools/updategate.py，從 yeep-core 整份複製；使用者 2026-12-25）。
    一定要在執行新版的任何東西（包括測試）之前。多了會連網、叫別的程式的地方才會停下來問；檢查不了也不能當作沒事。"""
    try:
        here = str(Path(__file__).resolve().parent)
        if here not in sys.path:
            sys.path.insert(0, here)
        import updategate
        ok, _text = updategate.approve(str(git.root), "origin/main", "origin/pending", "Magpie", version, log=log, git=git.exe)
        return ok
    except Exception as e:  # noqa: BLE001
        log(f"✗ 檢查新版的程式跑不起來（{type(e).__name__}: {e}），先不收。把這段貼給 Claude。")
        return False


def receive(log=print, wait=True, root=None, ci=None, tests=None, gate=None):
    """可以在資料夾雙擊收更新.bat，也可以從 Yeep Hub 收（同一個 bat，Yeep Hub 多設 YEEP_RECEIVE_BY=yeephub）；
    兩邊用 .git/yeep-receive.json 互相提醒：另一邊正在收就不開始，收完記下誰收了哪一版。"""
    root = Path(root or ROOT)
    rm = _rm()
    prev = None
    if rm:
        try:
            prev = rm.start(str(root))
        except rm.Busy as e:
            log(f"✗ {e}")
            return 1
        if prev and prev.get("state") == "done":
            log(f"（上次收更新：{rm.describe(prev)}）")
    out = {}
    seen = []           # 印出來的最後幾行：在資料夾雙擊收的那次沒發佈，Yeep Hub 卡片和 AI 也看得到原因（receivemark 1.5.0）

    def tee(*parts):
        seen.append(" ".join(str(x) for x in parts))
        del seen[:-200]
        return log(*parts)
    try:
        return _receive(tee, wait, root, ci, tests, out, gate or approve)
    finally:
        if rm:
            if out.get("version"):
                rm.finish(str(root), "published" if out.get("published") else "not_published", out["version"],
                          tail=rm.clean_tail([ln for x in seen for ln in x.splitlines()]))
            else:
                rm.cancel(str(root), prev)       # 沒有東西可收：不蓋掉上一次的紀錄


def _receive(log, wait, root, ci, tests, out, gate):
    exe = find_git()
    if not exe:
        log("✗ 找不到 git。請先安裝 GitHub Desktop（https://desktop.github.com）。")
        return 1
    ci = ci or ci_status
    tests = tests or run_tests
    git = Git(exe, root)
    if git("status", "--porcelain", "--untracked-files=no"):
        log("✗ 資料夾裡有還沒 commit 的修改。先在 GitHub Desktop 裡 commit 或 Discard，再收更新。")
        return 1

    log("1/4 抓 GitHub 上的 pending…")
    git("fetch", "origin", "--prune")
    if not git.ok("rev-parse", "--verify", "origin/pending"):
        log("目前沒有待收的更新（GitHub 上沒有 pending 分支）。")
        return 0
    pending = git("rev-parse", "origin/pending")
    has_main = git.ok("rev-parse", "--verify", "origin/main")
    new_ver = version_at(git, "origin/pending")
    if has_main:
        if git("rev-parse", "origin/main") == pending:
            log(f"main 已經是這一版（v{new_ver}），不用再收。")
            return 0
        if not git.ok("merge-base", "--is-ancestor", "origin/main", "origin/pending"):
            log("✗ pending 沒有接在最新的 main 後面（main 上有 pending 沒有的修改）。請 Claude 重新整理 pending。")
            return 1
        old_ver = version_at(git, "origin/main")
        if old_ver and new_ver and parse_version(new_ver) <= parse_version(old_ver):
            log(f"✗ pending 的版本 v{new_ver} 沒有比 main 的 v{old_ver} 新。請 Claude 改版本號。")
            return 1
    log(f"    pending = v{new_ver}（{pending[:7]}）")
    out["version"] = new_ver

    log("2/4 確認雲端測試…")
    waited = errors = 0
    while True:
        state, text = ci(pending)
        log(f"    {text}")
        if state == "success":
            break
        if state in ("running", "none") and wait and waited < WAIT_MAX:
            time.sleep(WAIT_STEP)
            waited += WAIT_STEP
            continue
        if state == "ratelimit" and wait:
            # 查詢次數用完（v0.5.4）：等得到就等到恢復再查，不然說幾點再收
            left = max(5, int(RATE["reset"] - time.time()) + 5)
            if waited + left <= WAIT_MAX + 45 * 60:
                log(f"    先等到恢復（約 {max(1, left // 60)} 分鐘），什麼都還沒改…")
                time.sleep(left)
                waited += left
                continue
        if state == "error" and wait and errors < 5:
            errors += 1                        # 偶爾讀不到：再試幾次
            time.sleep(WAIT_STEP)
            waited += WAIT_STEP
            continue
        if state == "ratelimit":
            log(f"✗ GitHub 查詢次數用完了，這次先不發佈（什麼都沒改）。"
                f"{time.strftime('%H:%M', time.localtime(RATE['reset'] or time.time() + 3600))} 以後再收一次就好。")
            return 1
        log("✗ 雲端測試沒有全部通過，這一版不發佈。")
        return 1

    if has_main and old_ver and not gate(git, new_ver, log):
        return 1

    log("3/4 套用到你的資料夾並在你的電腦上測試…")
    start_branch = git("rev-parse", "--abbrev-ref", "HEAD")
    start_sha = git("rev-parse", "HEAD")
    try:
        git("checkout", "-B", "main", "origin/pending")
    except RuntimeError as e:
        log(f"✗ 套用失敗：{e}")
        return 1

    def restore():
        if has_main:
            git("checkout", "-B", "main", "origin/main", check=False)
        if start_branch not in ("main", "HEAD"):
            git("checkout", start_branch, check=False)
        elif start_branch == "HEAD":
            git("checkout", start_sha, check=False)

    if not tests(root):
        log("✗ 你的電腦上測試沒過，這一版不發佈，資料夾已恢復。把上面的錯誤訊息貼給 Claude。")
        restore()
        return 1

    log("4/4 發佈到 main…")
    try:
        git("push", "origin", "main")
    except RuntimeError as e:
        log(f"✗ 推不上 GitHub：{e}\n  （GitHub Desktop 有登入 Yeep112 嗎？）資料夾已恢復。")
        restore()
        return 1
    git("push", "origin", "--delete", "pending", check=False)      # 收完就清掉，避免重複收
    git("branch", "--set-upstream-to=origin/main", "main", check=False)
    out["published"] = True
    log(f"\n✓ 已發佈 Magpie v{new_ver}。")
    log("  手機上的 Magpie 下次有網路時會自動更新（也可以在 a-Shell 打：python ~/Documents/Magpie/app/run.py update）")
    return 0


def main():
    try:
        return receive(wait="--no-wait" not in sys.argv)
    except RuntimeError as e:
        print(f"✗ {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
