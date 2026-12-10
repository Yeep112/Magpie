"""設定（config.json）。

在 a-Shell 裡看設定：   python ~/Documents/Magpie/app/run.py config
改設定：               python ~/Documents/Magpie/app/run.py config save_to=files
設定檔壞掉或少了某一項，都會用預設值補上，不會讓程式停下來。
"""
from . import jsonfile, paths

# 名稱：(預設值, 說明, 允許的值；None = 不限制)
SETTINGS = {
    "save_to": ("photos", "下載好的照片和影片存到哪裡：photos = 照片 app，files = 檔案 app（Magpie/downloads）",
                ("photos", "files")),
    "quality": ("best", "影片畫質上限：best = 最高，1080 / 720 / 480 = 最多到這個高度",
                ("best", "1080", "720", "480")),
    "audio_only": (False, "只下載聲音（YouTube 聽音樂用）：存成 m4a 放在檔案 app", None),
    "merge_hd": (True, "高畫質影片和聲音分開下載時，用 ffmpeg 合成一個檔（失敗會自動改抓單一檔的版本）", None),
    "keep_copy": (False, "存進照片的同時，檔案 app 裡也留一份（Magpie/downloads）", None),
    "use_cookies": (True, "Magpie/cookies 裡有該網站的 cookies 就用（Instagram、Weverse 等需要登入的網站）", None),
    "auto_update": (True, "有網路時每天檢查一次新版本，有就自動更新（只會拿你已經發佈到 main 的版本）", None),
    "max_title_length": (60, "檔名裡標題最多幾個字", None),
    "post_date": (False, "照片和影片的日期改成貼文發布的時間（照片 app 會排在當時的位置，不在最上面；預設關）", None),
    "skip_duplicates": (True, "同一個連結之前下載過就不再存（3 分鐘內再分享一次會重新下載）", None),
    "telegram_token": ("", "Telegram bot 的 token：下載完傳通知給你（用 telegram 指令設定；留空 = 不傳）", None),
    "telegram_chat_id": ("", "Telegram 要傳給誰（telegram 指令會自動找到）", None),
}

SECRET = ("telegram_token",)         # 顯示設定時不印出來

DEFAULTS = {k: v[0] for k, v in SETTINGS.items()}


def load(path=None):
    path = path or paths.config_file()
    data = jsonfile.read(path, {})
    if not isinstance(data, dict):
        data = {}
    cfg = dict(DEFAULTS)
    for key, value in data.items():
        if key in SETTINGS:
            try:
                cfg[key] = coerce(key, value)
            except ValueError:
                pass                      # 不合法的值：用預設值
        else:
            cfg[key] = value              # 未來版本的設定：保留，不要弄丟
    return cfg


def save(cfg, path=None):
    jsonfile.write(path or paths.config_file(), cfg)


def coerce(key, value):
    """把文字（例如 a-Shell 打的 "true"、"720"）轉成這個設定該有的型別；不合法就 ValueError。"""
    default, _, allowed = SETTINGS[key]
    if isinstance(default, bool):
        if isinstance(value, bool):
            out = value
        else:
            s = str(value).strip().lower()
            if s in ("1", "true", "yes", "on", "是", "開"):
                out = True
            elif s in ("0", "false", "no", "off", "否", "關"):
                out = False
            else:
                raise ValueError(f"{key} 只能是 true 或 false")
    elif isinstance(default, int):
        try:
            out = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"{key} 要是數字") from None
        if out <= 0:
            raise ValueError(f"{key} 要大於 0")
    else:
        out = str(value).strip()
    if allowed is not None and out not in allowed:
        raise ValueError(f"{key} 只能是：{' / '.join(allowed)}")
    return out


def set_values(cfg, assignments):
    """["save_to=files", "quality=720"] → 改好的 cfg（新的 dict）。有錯就 ValueError，一項都不改。"""
    new = dict(cfg)
    for item in assignments:
        if "=" not in item:
            raise ValueError(f"「{item}」看不懂：請用 名稱=值，例如 save_to=files")
        key, value = item.split("=", 1)
        key = key.strip()
        if key not in SETTINGS:
            raise ValueError(f"沒有「{key}」這個設定。可以用的：{', '.join(SETTINGS)}")
        new[key] = coerce(key, value)
    return new


def describe(cfg):
    lines = []
    for key, (default, text, allowed) in SETTINGS.items():
        value = cfg.get(key, default)
        mark = "" if value == default else "（已改）"
        if key in SECRET and value:
            value, mark = "（已設定，不顯示）", ""
        lines.append(f"  {key} = {value}{mark}\n      {text}")
    return "\n".join(lines)
