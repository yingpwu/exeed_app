"""用无头 Chrome 按 430x932@2x 移动视口截取 App 各页面。

依赖：websocket-client（pip install websocket-client）
用法：python tools/shot.py
输出：docs/images/01-home.png ... 05-security.png
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import websocket

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "exeed-app.html")
OUT = os.path.join(ROOT, "docs", "images")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
VIEWS = [
    ("home", "01-home"),
    ("control", "02-control"),
    ("charge", "03-charge"),
    ("key", "04-key"),
    ("sec", "05-security"),
    ("report", "06-report"),
]

# 额外滚动截图：(hash, 目标卡片序号, 文件名) —— 报告页下半屏
SCROLLS = [
    ("report", 3, "07-report-adas"),
    ("report", 5, "12-hotmap"),
]

# 弹层截图：(hash, 触发 JS, 文件名) —— 一键场景管理 / 编辑
SHEETS = [
    ("home", "A.sceneManage()", "10-scenes"),
    ("home", "A.sceneEdit('s2')", "11-scene-edit"),
    ("report", "A.routePrefSheet()", "13-route-pref"),
]


def wait_port(timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("Chrome 调试端口未就绪")


def new_tab():
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/json/new?about:blank", method="PUT")
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode())["webSocketDebuggerUrl"]


class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=30, suppress_origin=True)
        self.i = 0

    def call(self, method, **params):
        self.i += 1
        mid = self.i
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})


def main():
    if not os.path.exists(CHROME):
        sys.exit("未找到 Chrome")
    os.makedirs(OUT, exist_ok=True)
    profile = tempfile.mkdtemp(prefix="shotprof_")
    proc = subprocess.Popen(
        [
            CHROME,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={profile}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_port()
        cdp = CDP(new_tab())
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            width=430,
            height=932,
            deviceScaleFactor=2,
            mobile=True,
        )
        for key, name in VIEWS:
            url = "file:///" + APP.replace("\\", "/") + "#" + key
            cdp.call("Page.navigate", url=url)
            time.sleep(1.6)  # 等字体、Canvas、动画首帧稳定
            shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            path = os.path.join(OUT, name + ".png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print("saved", path)

        # 额外一张：首页滚到底，露出页脚（版本号 / Powered by）
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#home")
        time.sleep(1.2)
        cdp.call("Runtime.evaluate", expression="window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(0.6)
        shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
        path = os.path.join(OUT, "08-footer.png")
        with open(path, "wb") as f:
            f.write(base64.b64decode(shot["data"]))
        print("saved", path)

        # 报告页下半屏：智驾 / 介入 / 热点
        for key, idx, name in SCROLLS:
            cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#" + key)
            time.sleep(1.4)
            cdp.call("Runtime.evaluate", expression=(
                "(()=>{const c=document.querySelectorAll('.view .card')[%d];"
                "window.scrollTo(0, c.offsetTop - 156);})()" % idx
            ))
            time.sleep(0.7)
            shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            path = os.path.join(OUT, name + ".png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print("saved", path)

        # 一键场景：管理列表 / 编辑弹层
        for key, js, name in SHEETS:
            cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#" + key)
            time.sleep(1.4)
            cdp.call("Runtime.evaluate", expression=js)
            time.sleep(0.7)
            shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            path = os.path.join(OUT, name + ".png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print("saved", path)

        # 主题：白天首页 / 自动配色报告 / 设置里的主题选择
        for theme, key, idx, js, name in [
            ("light", "home", None, "", "14-theme-light"),
            ("vivid", "report", 5, "", "15-theme-vivid"),
            ("light", "charge", None, "", "17-theme-light-charge"),
            ("dark", "home", None, "A.openSettings()", "16-theme-settings"),
        ]:
            cdp.call("Page.navigate", url="about:blank")
            time.sleep(0.3)
            cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#" + key)
            time.sleep(1.4)
            cdp.call("Runtime.evaluate", expression="A.themeSet('%s')" % theme)
            time.sleep(0.6)
            if idx is not None:
                cdp.call("Runtime.evaluate", expression=(
                    "(()=>{const c=document.querySelectorAll('.view .card')[%d];"
                    "window.scrollTo(0, c.offsetTop - 156);})()" % idx
                ))
            if js:
                cdp.call("Runtime.evaluate", expression=js)
            time.sleep(0.8)
            cdp.call("Runtime.evaluate", expression=(
                "(()=>{const t=document.getElementById('toasts'); if(t)t.innerHTML='';})()"
            ))
            time.sleep(0.2)
            shot = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)
            path = os.path.join(OUT, name + ".png")
            with open(path, "wb") as f:
                f.write(base64.b64decode(shot["data"]))
            print("saved", path)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()