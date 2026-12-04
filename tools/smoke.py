"""对 exeed-app.html 做无头冒烟检查：车窗全控、默认状态、热区样式、车型文案。

依赖同 tools/shot.py（websocket-client + 本机 Chrome）。
用法：python tools/smoke.py    退出码 0 = 全部通过
"""
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shot  # noqa: E402

shot.PORT = 9334  # 避免和截图脚本抢端口
from shot import CDP, APP, CHROME, wait_port  # noqa: E402


def main():
    profile = tempfile.mkdtemp(prefix="smokeprof_")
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
                 deviceScaleFactor=1, mobile=True)
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#home")
        time.sleep(1.6)

        def ev(expr):
            r = cdp.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
            return r.get("result", {}).get("value")

        fails = []

        def check(name, ok, extra=""):
            print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  -> " + str(extra)))
            if not ok:
                fails.append(name)

        check("winAll 存在", ev("typeof A.winAll==='function'"))
        check("默认四窗全关", ev("JSON.stringify(S.windows)==='[0,0,0,0]'"),
              ev("JSON.stringify(S.windows)"))

        for val, label in ((100, "四窗全开"), (10, "留缝 10%"), (0, "四窗全关")):
            ev("A.winAll(%d)" % val)
            time.sleep(1.4)
            expect = "[%d,%d,%d,%d]" % ((val,) * 4)
            check(label + "生效", ev("JSON.stringify(S.windows)==='%s'" % expect),
                  ev("JSON.stringify(S.windows)"))

        ev("A.winSheet()")
        time.sleep(0.3)
        labels = ev("[...document.querySelectorAll('#sheetBody .btn')].map(b=>b.textContent).join('|')")
        check("弹层含三个全控按钮",
              bool(labels) and "全部关闭" in labels and "留缝 10%" in labels and "全部打开" in labels,
              labels)

        check("热区无边框", ev("getComputedStyle(document.querySelector('.hot')).borderStyle") == "none",
              ev("getComputedStyle(document.querySelector('.hot')).borderStyle"))

        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#key")
        time.sleep(1.2)
        txt = ev("document.body.innerText") or ""
        check("钥匙页车型文案", "增程 1.5T 后驱" in txt)
        check("旧文案已移除", "增程 Max 四驱" not in txt)

        # --- 驾驶报告 ---
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#report")
        time.sleep(1.4)
        txt = ev("document.body.innerText") or ""
        check("报告页五个板块齐全", all(k in txt for k in
              ("驾驶周报", "常用路线能耗", "智驾报告", "人工介入分析", "常遇介入地点提醒")), txt[:200])
        check("第六个 Tab 存在", ev("document.querySelectorAll('#tabs button').length") == 6,
              ev("document.querySelectorAll('#tabs button').length"))
        check("报告页无脚本报错", ev("typeof viewReport==='function' && typeof S.drive==='object'"))

        ev("A.hotToggle('h1')")
        time.sleep(0.4)
        check("单点提醒可静音", ev("S.drive.hotspot.list.find(x=>x.id==='h1').on") is False,
              ev("JSON.stringify(S.drive.hotspot.list.map(x=>x.on))"))
        ev("A.hotRadius(500)")
        time.sleep(0.4)
        check("提醒半径生效", ev("S.drive.hotspot.radius") == 500, ev("S.drive.hotspot.radius"))
        ev("A.hotAll()")
        time.sleep(1.4)
        check("总开关可关闭", ev("S.drive.hotspot.on") is False, ev("S.drive.hotspot.on"))

        ev("A.routeSheet('r1')")
        time.sleep(0.4)
        sheet = ev("document.querySelector('#sheetBody').innerText") or ""
        check("路线详情含分段能耗", "分段能耗" in sheet and "起步 · 冷车" in sheet, sheet[:120])

        # --- 周报分享长图 ---
        check("分享入口存在", ev("typeof A.shareWeek==='function'"))
        ev("A.shareWeek()")
        time.sleep(0.8)
        src = ev("(document.querySelector('#sheetBody img')||{}).src||''") or ""
        check("长图可生成", src.startswith("data:image/png") and len(src) > 50000, len(src))
        dims = ev("(()=>{const c=buildWeekPoster();return c.width+'x'+c.height})()")
        check("长图尺寸 1080x1920", dims == "1080x1920", dims)
        ev("A.closeSheet()")

        # --- 一键场景自定义 ---
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#home")
        time.sleep(1.3)
        check("默认五个场景", ev("S.scenes.length") == 5, ev("S.scenes.length"))
        check("场景条含配置入口", "配置" in (ev("document.querySelector('#tabstrip').innerText") or ""))
        ev("A.sceneManage()")
        time.sleep(0.4)
        check("场景管理列出全部", (ev("document.querySelectorAll('#sheetBody .row').length") or 0) >= 5,
              ev("document.querySelectorAll('#sheetBody .row').length"))

        ev("A.sceneEdit('s1')")
        time.sleep(0.4)
        ev("document.getElementById('scName').value='上班通勤';A.sceneSave('s1')")
        time.sleep(0.5)
        check("场景可重命名", ev("S.scenes.find(x=>x.id==='s1').name") == "上班通勤",
              ev("S.scenes.find(x=>x.id==='s1').name"))

        ev("A.sceneNew()")
        time.sleep(0.4)
        ev("document.getElementById('scName').value='冬日暖车';A.sceneSave('__new')")
        time.sleep(0.5)
        check("新建场景追加到条上", ev("S.scenes.length") == 6 and ev("S.scenes[5].name") == "冬日暖车",
              ev("JSON.stringify(S.scenes.map(x=>x.name))"))

        ev("A.scene(S.scenes[5].id)")
        time.sleep(1.6)
        check("自定义场景可执行", ev("S.climate.on") is True and ev("S.climate.temp") == 24,
              "%s/%s" % (ev("S.climate.on"), ev("S.climate.temp")))

        ev("A.sceneDel('s1')")
        time.sleep(0.4)
        ev("document.getElementById('cfmOk').click()")
        time.sleep(0.5)
        check("场景可删除", ev("S.scenes.length") == 5, ev("S.scenes.length"))

        # --- 充电功率调整 ---
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#charge")
        time.sleep(1.3)
        check("充电页有功率上限控件", "功率上限" in (ev("document.body.innerText") or ""))
        check("默认功率上限 100kW", ev("S.charge.limitKw") == 100, ev("S.charge.limitKw"))
        check("桩最大功率有值", "undefined" not in (ev("document.body.innerText") or ""))
        # 旧缓存缺 pileKw/limitKw 时不应出现 undefined
        ev("localStorage.setItem('exeed_app_v4', JSON.stringify(Object.assign({}, S, {charge:{plugged:true,charging:false,power:0,limit:90,schedOn:false,schedTime:'23:30',schedRepeat:'每天',preheat:false,kwh:18.4}})))")
        cdp.call("Page.reload")
        time.sleep(1.6)
        check("旧缓存补齐功率字段", ev("S.charge.pileKw") == 120 and ev("S.charge.limitKw") == 100,
              "%s / %s" % (ev("S.charge.pileKw"), ev("S.charge.limitKw")))
        ev("A.pwSet(30)")
        time.sleep(1.5)
        check("功率上限可调", ev("S.charge.limitKw") == 30, ev("S.charge.limitKw"))
        ev("A.chargeToggle()")
        time.sleep(1.6)
        pw = ev("S.charge.power") or 0
        check("充电功率受上限约束", ev("S.charge.charging") is True and 0 < pw <= 30.01, pw)
        ev("A.pwSet(120)")
        time.sleep(1.5)
        check("提高上限功率回升", (ev("S.charge.power") or 0) > 60, ev("S.charge.power"))

        # --- 介入热点地图 / 路线偏好 ---
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#report")
        time.sleep(1.4)
        check("介入热点地图存在", ev("!!document.querySelector('.hotmap')") is True)
        check("地图标记数=热点数", ev("document.querySelectorAll('.hotmap g[onclick]').length") == 5,
              ev("document.querySelectorAll('.hotmap g[onclick]').length"))
        check("默认规避 1 段", ev("hotAvoidStat().n") == 1, ev("hotAvoidStat().n"))
        ev("A.hotSheet('h2')")
        time.sleep(0.5)
        check("热点详情含避开开关", "避开此路段" in (ev("document.getElementById('sheetBody').innerText") or ""))
        ev("A.hotAvoid('h2')")
        time.sleep(1.5)
        check("避开此路段生效", ev("S.drive.hotspot.list.find(x=>x.id==='h2').avoid") is True
              and ev("hotAvoidStat().n") == 2, ev("hotAvoidStat().n"))
        check("路线里程随之增加", "已避开 2 段" in (ev("document.body.innerText") or ""),
              ev("hotAvoidStat().kmAll"))
        ev("A.closeSheet();A.routePref()")
        time.sleep(1.5)
        check("总开关关闭后不再规避", ev("hotAvoidStat().n") == 0 and "未启用规避" in (ev("document.body.innerText") or ""))
        ev("A.routePref()")
        time.sleep(1.5)
        check("重新开启恢复规避", ev("hotAvoidStat().n") == 2)

        # --- 外观主题：深色 / 白天 / 自动配色 ---
        check("默认主题为深色", ev("document.body.dataset.theme") == "dark",
              ev("document.body.dataset.theme"))
        ev("A.openSettings()")
        time.sleep(0.4)
        sheet = ev("document.getElementById('sheetBody').innerText") or ""
        check("设置弹层含三套主题", all(k in sheet for k in ("深色", "白天", "自动配色")))
        ev("A.closeSheet()")
        ev("A.themeSet('light')")
        time.sleep(0.5)
        bg = ev("getComputedStyle(document.body).backgroundColor") or ""
        lum = sum(int(x) for x in bg.replace("rgb(", "").replace(")", "").split(",")) / 3 if "rgb" in bg else 0
        check("白天主题为浅底", ev("document.body.dataset.theme") == "light" and lum > 200, bg)
        ev("A.themeSet('vivid')")
        time.sleep(0.5)
        acc = (ev("getComputedStyle(document.body).getPropertyValue('--acc')") or "").strip()
        check("彩色主题自动配色", ev("document.body.dataset.theme") == "vivid"
              and acc.startswith("hsl(") and acc != "#00e5c0", acc)
        check("彩色主题有动态色相", str(ev("document.body.dataset.hue") or "").isdigit(),
              ev("document.body.dataset.hue"))
        cdp.call("Page.navigate", url="file:///" + APP.replace("\\", "/") + "#home")
        time.sleep(1.4)
        check("主题在重载后保持", ev("document.body.dataset.theme") == "vivid",
              ev("document.body.dataset.theme"))
        ev("A.themeSet('dark')")
        time.sleep(0.4)
        check("可切回深色", ev("document.body.dataset.theme") == "dark"
              and (ev("getComputedStyle(document.body).getPropertyValue('--acc')") or "").strip() == "#00e5c0",
              ev("getComputedStyle(document.body).getPropertyValue('--acc')"))

        total = 46
        print("\n结果：%d 通过 / %d 失败" % (total - len(fails), len(fails)))
        sys.exit(1 if fails else 0)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    main()