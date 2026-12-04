# -*- coding: utf-8 -*-
"""生成 docs/images/architecture.svg —— 星途智控分层架构图（深色科技风）

用法：
    python tools\\draw_arch.py
再导出 PNG（可选）：
    & "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --headless=new `
        --force-device-scale-factor=2 --window-size=1180,862 `
        --screenshot="docs\\images\\architecture.png" "file:///D:/16_ai/ET5_APP/docs/images/architecture.html"
"""
from pathlib import Path

W, H = 1180, 862
MX, MW, MR = 140, 680, 820          # 主列
RX, RW = 860, 280                   # 右列（外围配套）

FONT = "'Segoe UI','Microsoft YaHei','PingFang SC',sans-serif"
MONO = "'SF Mono',Consolas,'Cascadia Mono',Menlo,monospace"

BG = "#0A0E13"
CARD = "#0E151D"
STROKE = "#1C2836"
CHIP = "#0B1219"
CHIP_STROKE = "#22303E"
TITLE = "#E6EDF3"
DIM = "#64748B"
BODY = "#8FA3B8"
FAINT = "#5E7186"
ARROW = "#33475B"

C1, C2, C3, C4, C5 = "#22D3EE", "#34D399", "#FBBF24", "#A78BFA", "#60A5FA"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t(x, y, s, size=11, fill=BODY, weight=400, anchor="start", font=MONO, op=None):
    o = f' opacity="{op}"' if op is not None else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" '
        f'font-weight="{weight}" text-anchor="{anchor}"{o}>{esc(s)}</text>'
    )


def r(x, y, w, h, fill, stroke=None, rx=0, extra=""):
    s = f' stroke="{stroke}"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{s}{extra}/>'


p = []

# ---------- 背景 ----------
p.append(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
p.append(
    '<defs>'
    '<pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse">'
    '<path d="M34 0H0V34" fill="none" stroke="#111A23" stroke-width="1"/></pattern>'
    '<marker id="arw" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
    f'<path d="M0,1 L7,4 L0,7 z" fill="{ARROW}"/></marker>'
    '<marker id="arwV" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
    '<path d="M0,1 L7,4 L0,7 z" fill="#6D5AA8"/></marker>'
    '<marker id="arwB" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto">'
    '<path d="M0,1 L7,4 L0,7 z" fill="#2F5A80"/></marker>'
    '</defs>'
)
p.append(f'<rect width="{W}" height="{H}" fill="url(#grid)" opacity="0.55"/>')

# ---------- 标题 ----------
p.append(t(64, 48, "星途智控 · EXEED Control", 21, TITLE, 600, font=FONT))
p.append(t(64, 72, "单文件 PWA · 四层调用链 + 双通道适配 · 状态机驱动", 12.5, DIM, 400, font=FONT))
p.append(t(1140, 48, "v0.1", 12, C1, 600, "end"))
p.append(t(1140, 72, "Powered by yingpwu", 11, "#46586B", 400, "end"))

# ---------- 五层卡片 ----------
LAYERS = [
    (100, 136, "① 视图层 · View", "顶部一键场景条 + 底部 6 Tab；hash 路由直达；纯模板字符串整块渲染", C1),
    (260, 120, "② 动作层 · A.*", "语义动作：只决定做什么，不画界面、也不直接发请求", C2),
    (404, 120, "③ 指令管道 · exec()", "所有控车动作的唯一入口：加锁 → 下发 → 回写 → 提示 → 落库", C3),
    (548, 130, "④ 适配层 · CarAdapter", "唯一与车对接的地方，切通道不改一行视图", C4),
    (702, 120, "⑤ 状态层 · S / DEFAULT", "全量车况单一来源，localStorage 持久化", C5),
]
for y, h, title, sub, color in LAYERS:
    p.append(r(MX, y, MW, h, CARD, STROKE, 14))
    p.append(r(MX + 1, y + 18, 3, h - 36, color, rx=1.5))
    p.append(t(MX + 26, y + 32, title, 13.5, TITLE, 600, font=FONT))
    p.append(t(MX + 26, y + 52, sub, 11.5, DIM, 400, font=FONT))

# ---------- 行 1：五个视图 ----------
VIEWS = [("首页", "viewHome()"), ("控车", "viewControl()"), ("充电", "viewCharge()"),
         ("报告", "viewReport()"), ("钥匙", "viewKey()"), ("安防", "viewSec()")]
for i, (name, fn) in enumerate(VIEWS):
    x = 154 + i * 110
    p.append(r(x, 162, 100, 52, CHIP, CHIP_STROKE, 10))
    p.append(t(x + 12, 184, name, 13, TITLE, 600, font=FONT))
    p.append(t(x + 12, 202, fn, 9.2, FAINT))
p.append(t(166, 228, "顶部一键场景条：通勤出发 / 露营 / 洗车 / 接娃 / 小憩 —— 一次批量下发一组指令", 10.6, FAINT, font=FONT))

# ---------- 行 2：动作层 ----------
ACTS = [
    ("A.lock()", "门锁"), ("A.winSet(i,v)", "单窗"), ("A.winAll(v)", "四窗批量"), ("A.climate()", "空调"),
    ("A.charge()", "充电"), ("A.key()", "钥匙"), ("A.sentry()", "安防"), ("A.sheet()", "弹层"),
]
for i, (fn, tag) in enumerate(ACTS):
    x = 154 + (i % 4) * 165
    y = 318 + (i // 4) * 32
    p.append(r(x, y, 155, 24, CHIP, CHIP_STROKE, 8))
    p.append(t(x + 12, y + 16, fn, 10.4, TITLE, 400))
    p.append(t(x + 143, y + 16, tag, 9.8, "#46586B", 400, "end", FONT))

# ---------- 行 3：指令管道 ----------
PIPE = [("exec.busy 锁", "同一时刻只放行一条"), ("乐观更新", "先改 S，再等回执"),
        ("失败回滚", "还原状态 + toast"), ("日志 + 落库", "save() 写 localStorage")]
for i, (k, v) in enumerate(PIPE):
    x = 154 + i * 166
    p.append(r(x, 462, 154, 46, CHIP, CHIP_STROKE, 9))
    p.append(t(x + 12, 481, k, 10.4, TITLE))
    p.append(t(x + 12, 498, v, 9.4, DIM, font=FONT))

# ---------- 行 4：适配层双通道 ----------
p.append(r(154, 606, 320, 54, CHIP, CHIP_STROKE, 10))
p.append(t(174, 626, "mock 通道（默认）", 10.6, C4, 600))
p.append(t(174, 644, "本地模拟 0.4–0.9s 时延 + 随机失败", 9.8, DIM, font=FONT))
p.append(r(486, 606, 320, 54, CHIP, CHIP_STROKE, 10))
p.append(t(506, 626, "http 通道（真实网关）", 10.6, C4, 600))
p.append(t(506, 644, "POST /vehicles/{vin}/commands → 202", 9.4, DIM))

# ---------- 行 5：状态层 ----------
p.append(r(154, 760, 652, 24, CHIP, CHIP_STROKE, 6))
p.append(t(166, 776, "S = DEFAULT · 门锁 / 四窗 / 天窗 / 尾门 / 空调 / 座椅 / 电量 / 油量 / 胎压 / 定位 / 告警 / 钥匙", 9.6, BODY))
p.append(r(154, 792, 652, 24, CHIP, CHIP_STROKE, 6))
p.append(t(166, 808, "localStorage['exeed_app_v4'] · 视图每次渲染统一从 S 读，不持有局部真值", 9.6, BODY))

# ---------- 主链路箭头 ----------
for y1, y2, label in [
    (236, 258, "onclick"),
    (380, 402, "exec(cmd, label, fn, okText)"),
    (524, 546, "send(cmd, payload)"),
    (678, 700, "回写 S · save()"),
]:
    p.append(f'<line x1="480" y1="{y1}" x2="480" y2="{y2}" stroke="{ARROW}" stroke-width="1.4" marker-end="url(#arw)"/>')
    p.append(t(494, (y1 + y2) // 2 + 4, label, 9.8, FAINT))

# ---------- 状态回到视图（重渲染） ----------
p.append('<path d="M140,762 H104 V168 H134" fill="none" stroke="#2F5A80" stroke-width="1.3" '
         'stroke-dasharray="5 5" marker-end="url(#arwB)"/>')
p.append('<text x="96" y="470" transform="rotate(-90 96 470)" font-family="%s" font-size="10" '
         'fill="#3E5266" text-anchor="middle">状态回读 · 重渲染</text>' % FONT)

# ---------- 右列：外围配套 ----------
CARDS = [
    (100, 136, "交付形态", C1, ["exeed-app.html · 单文件", "≈165 KB · 零外部依赖", "离线可开 · 可发布 doubao.link"]),
    (260, 120, "指令命名约定", C2, ["doors.lock · windows.set", "adas.hotspot.set · nav.route", "sentry.set · vehicle.find", "与 CarAdapter.send 严格对齐"]),
    (404, 120, "并发与批量", C3, ["exec.busy 同时只放行一条", "四窗连发会被丢弃", "→ 批量 window_set_all", "A.winAll(v) 一次写四窗"]),
    (548, 130, "docs/ 接口契约", C4, ["OpenAPI 3.0.3 · 49 paths", "三段式鉴权 → controlTicket", "202 + commandId 轮询 20s", "统一响应包 + 错误码表"]),
    (702, 120, "tools/ 工程链", C5, ["shot.py · 430×932@2x 截图 + 主题", "build_hero.py · 底图内联", "smoke.py · 46 项回归"]),
]
for y, h, title, color, lines in CARDS:
    p.append(r(RX, y, RW, h, "#0C1218", "#1A2530", 12, ' stroke-dasharray="4 4"'))
    p.append(t(RX + 22, y + 28, title, 11.5, color, 600, font=FONT))
    for i, ln in enumerate(lines):
        p.append(t(RX + 22, y + 50 + i * 20, ln, 9.6, BODY))

# docs 契约 → http 通道
p.append('<path d="M858,633 H812" fill="none" stroke="#6D5AA8" stroke-width="1.3" '
         'stroke-dasharray="5 5" marker-end="url(#arwV)"/>')

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
    + "".join(p)
    + "</svg>"
)

out = Path(__file__).resolve().parent.parent / "docs" / "images"
out.mkdir(parents=True, exist_ok=True)
(out / "architecture.svg").write_text(svg, encoding="utf-8")

# 供无头 Chrome 截图的包装页（宽高与 SVG 一致，devicetofactor=2 出 2x PNG）
(out / "architecture.html").write_text(
    '<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;'
    f"background:{BG}}}</style></head><body>"
    '<img src="architecture.svg" width="1180" height="862" alt="architecture"></body></html>',
    encoding="utf-8",
)

print("ok ->", out / "architecture.svg")

