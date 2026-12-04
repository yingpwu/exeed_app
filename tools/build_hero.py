"""把 assets/et5-hero-lossy.webp 内联进 exeed-app.html 的 ET5_HERO 常量。

首次运行会把 carSVG() 换成 carHero()（基于实拍线稿 + 触控热区），
之后重跑只更新内联图片，便于替换底图。

用法：python tools/build_hero.py
"""
import base64
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "exeed-app.html")
IMG = os.path.join(ROOT, "assets", "et5-hero-lossy.webp")

NEW_FUNC = '''/* 实拍线稿底图：数据内联，保证单文件离线可用 */
const ET5_HERO='__ET5_HERO__';

function carHero(){
  const anyWin=S.windows.some(v=>v>0);
  const unlocked=!S.lock.locked, trunk=S.trunk, roofOpen=S.sunroof>0;
  return `<div class="carhero">
    <img class="carhero-img" src="${ET5_HERO}" alt="星途 ET5 车辆状态示意" draggable="false">
    <button class="hot ${anyWin?'on':''}" style="left:26%;top:8%;width:62%;height:27%" onclick="A.winSheet()" aria-label="车窗"></button>
    <button class="hot ${roofOpen?'on':''}" style="left:40%;top:2%;width:41%;height:9%" onclick="A.sunSheet()" aria-label="天窗"></button>
    <button class="hot ${trunk?'on':''}" style="left:86%;top:12%;width:11%;height:34%" onclick="A.trunkTap()" aria-label="后备箱"></button>
    <button class="lockbtn ${unlocked?'un':''}" style="left:52%;top:58%" onclick="A.lock()" aria-label="门锁">${ic(unlocked?'unlock':'lock',15)}</button>
    ${trunk?'<span class="carhero-badge">后备箱开启</span>':''}
    <div class="carhero-dim"><span>L 4,780 mm</span><i></i><span>轴距 2,800 mm</span><i></i><span>Cd 0.28</span></div>
  </div>`;
}

'''


def main():
    html = open(HTML, encoding="utf-8").read()

    if "function carHero()" not in html:
        start = html.index("function carSVG(){")
        end = html.index("A.winSheet=function(){")
        html = html[:start] + NEW_FUNC + html[end:]
        html = html.replace("${carSVG()}", "${carHero()}")
        print("已替换 carSVG() -> carHero()")

    if not os.path.exists(IMG):
        sys.exit("缺少 " + IMG)

    b64 = base64.b64encode(open(IMG, "rb").read()).decode()
    uri = "data:image/webp;base64," + b64

    html, n = re.subn(r"const ET5_HERO='[^']*';", "const ET5_HERO='" + uri + "';", html, count=1)
    if n != 1:
        sys.exit("未找到 ET5_HERO 常量")

    open(HTML, "w", encoding="utf-8", newline="\n").write(html)
    print("已内联底图：%.1f KB（HTML 现在 %.1f KB）" % (len(b64) / 1024, len(html) / 1024))


if __name__ == "__main__":
    main()