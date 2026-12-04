"""导出「驾驶周报」9:16 分享长图（调用页面内 buildWeekPoster，纯前端 Canvas）。

依赖同 tools/shot.py（websocket-client + 本机 Chrome）。
用法：python tools/poster.py
输出：docs/images/09-share.png（1080x1920）
"""
import base64
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shot  # noqa: E402

shot.PORT = 9335
from shot import CDP, APP, CHROME, OUT, wait_port  # noqa: E402


def main():
    profile = tempfile.mkdtemp(prefix="posterprof_")
    proc = subprocess.Popen(
        [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
         "--no-first-run", f"--remote-debugging-port={shot.PORT}",
         f"--user-data-dir={profile}", "about:blank"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        wait_port()
        cdp = CDP(shot.new_tab())
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", width=430, height=932,
                 deviceScaleFactor=2, mobile=True)
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#report")
        time.sleep(1.6)
        res = cdp.call("Runtime.evaluate", returnByValue=True,
                       expression="(()=>{const c=buildWeekPoster();"
                                  "return c.toDataURL('image/png');})()")
        url = res.get("result", {}).get("value") or ""
        if not url.startswith("data:image/png"):
            sys.exit("长图生成失败：" + str(res)[:200])
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, "09-share.png")
        with open(path, "wb") as f:
            f.write(base64.b64decode(url.split(",", 1)[1]))
        print("saved", path, os.path.getsize(path), "bytes")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)


if __name__ == "__main__":
    main()
