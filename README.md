# 星途智控 · EXEED Control（重做版 App 原型）

画面在线预览:[<https://yingpwu.github.io/exeed_app/exeed-app.html>](https://yingpwu.github.io/exeed_app/exeed-app.html)

**v0.1** 

单文件手机端网页 App（PWA），从零重做星途官方 App 的控车部分，补齐官方 App 没做透的远程控车、能耗与充电、数字钥匙、安防四块能力。

- 入口文件：`exeed-app.html`（自包含，无外部依赖，可离线打开）
- 演示数据：全部本地模拟，指令带 0.4–0.9s 模拟时延
- 设计：深色科技风，430px 移动端布局，适配安全区
- 深链：`exeed-app.html#home|#control|#charge|#report|#key|#sec` 直达对应 Tab
- 代码仓库：`git@github.com:yingpwu/exeed_app.git`（GitHub: yingpwu/exeed_app）

## 功能预览

下图为 430×932 真机视口实拍（无头 Chrome 渲染真实页面，非设计稿占位图）。

| 首页 | 控车 | 充电与能耗 |
| --- | --- | --- |
| <img src="docs/images/01-home.png" width="250"> | <img src="docs/images/02-control.png" width="250"> | <img src="docs/images/03-charge.png" width="250"> |
| 续航与实车线稿车况图（ET5 真车侧视转成青色线稿），点车窗/天窗/尾门/门锁直接操作，下接快捷四键、千里眼预览、今日用车 | 门锁与儿童锁、四窗 + 天窗无级开度、四窗全关/留缝 10%/全开批量控制、尾门、空调 16–32℃/7 档风量/吹面吹脚除霜、主副驾冷暖座椅、方向盘加热、寻车 | 电量环与三项续航、插枪与启停、功率曲线、充电上限、充电功率可调、预约充电、电池预热、能耗周报与每公里成本 |

| 数字钥匙 | 安防中心 | 页脚版本信息 |
| --- | --- | --- |
| <img src="docs/images/04-key.png" width="250"> | <img src="docs/images/05-security.png" width="250"> | <img src="docs/images/08-footer.png" width="250"> |
| 蓝牙/UWB 钥匙卡、靠近解锁与离车落锁、感应距离、临时钥匙分享（权限 + 有效期 + 口令 + 二维码）、授权列表与使用记录 | 四路千里眼、哨兵模式三档灵敏度、事件模拟、电子围栏半径、告警时间线 | 页面底部固定展示 `v0.1` 与 Powered by yingpwu |

| 驾驶周报 | 智驾与介入分析 |
| --- | --- |
| <img src="docs/images/06-report.png" width="250"> | <img src="docs/images/07-report-adas.png" width="250"> |
| 86 分驾驶评分、能耗分布堆叠条（城市/高速/拥堵/爬坡）、近 7 日里程柱状、急加速 7 / 急刹 5 / 急转 3 与高发时段建议，底部一键生成分享长图 | 智驾里程占比 62%、平均无接管里程 38.2 km、NOA 与自动泊车、介入 14 次的原因分布、常遇介入地点开关与提醒半径 |

报告页可以把本周数据导成一张 9:16 长图（1080×1920，本地 Canvas 渲染、不发请求，手机上长按即存）：

| 周报分享长图（页面内导出） |
| --- |
| <img src="docs/images/09-share.png" width="250"> |

顶部「一键场景」不再是写死的 5 个：点右侧「配置」可以改名、增删动作、调顺序，新建自己的场景（冬日暖车、充电等待…），改完立刻出现在场景条上，并存在本机：

| 场景管理 | 场景编辑 |
| --- | --- |
| <img src="docs/images/10-scenes.png" width="250"> | <img src="docs/images/11-scene-edit.png" width="250"> |
| 五个默认场景可改名、上下调序、删除；底部新建 | 场景名 + 空调温度风量、座椅加热通风、方向盘、车窗开度、天窗、车门、除霜、哨兵逐项开关 |

报告页把「常遇介入地点」做成了地图图层：图钉按介入次数分红 / 琥珀 / 青，已规避的点变灰并打虚线圈，路线图上直接绕行；点图钉可看成因并一键「避开此路段」，路线偏好里能总开关、逐段勾选、一键避让高风险：

| 介入热点地图 | 路线偏好 |
| --- | --- |
| <img src="docs/images/12-hotmap.png" width="250"> | <img src="docs/images/13-route-pref.png" width="250"> |
| 5 个热点叠加在通勤路线上，已规避段显示为灰点 + 绕行曲线，页脚同步 12.4 → 13.2 km / 28 min | 自动规避总开关、规避段数 / 绕行里程 / 耗时，逐段开关与「一键避让高风险」 |

右上角齿轮里新增「外观主题」，三套主题在同一个单文件里，点一下即时生效并记在本机：

| 白天 · 首页 | 自动配色 · 报告 | 设置 · 主题选择 |
| --- | --- | --- |
| <img src="docs/images/14-theme-light.png" width="250"> | <img src="docs/images/15-theme-vivid.png" width="250"> | <img src="docs/images/16-theme-settings.png" width="250"> |
| 浅灰白底 + 纯白卡片 + 深青主色（#00a389），线稿车改用正片叠底 + 反相，浅底上也清晰 | 深底 + 按「电量 × 时段」实时算出的强调色，高亮、曲线、地图一起换色 | 三张主题卡即时切换，状态存 `localStorage` |

- **深色（默认）**：深空黑 + 青绿，夜间与座舱屏同色系。
- **白天**：浅灰白底，强光下车机不反光刺眼；主色换成更深的青，保证白底对比度。
- **自动配色**：每次进入按当前电量与时间生成色相（`--acc` 由 JS 写进 `body.style`），所以早晚各一次上车颜色都不一样，切回深色或白天会清掉内联变量。

三套主题共用一套 CSS 令牌（`--card-a/--card-b`、`--acc`、`--track`、`--mapline` …），切换只改 `body[data-theme]` 和几个派生变量，视图与动作层零改动；图表与地图 SVG 都从变量取色，换主题不用重画代码：

| 白天 · 充电与能耗 |
| --- |
| <img src="docs/images/17-theme-light-charge.png" width="250"> |
| 功率曲线、上限虚线、滑块轨道与 7 日柱全部读 `--acc` / `--track`，浅底自动变深青 |

截图由 [`tools/shot.py`](tools/shot.py) 生成（CDP 设定 430×932@2x 视口，逐个 hash 路由抓取），页面改版后重跑即可刷新：

```powershell
python -m pip install websocket-client
python tools\shot.py
# 只导周报长图（1080x1920）
python tools\poster.py
```

首页车辆图不是矢量绘制，而是把 ET5 真车侧视图转成同风格青色线稿（`assets/et5-hero.png` 为源图，`assets/et5-hero-lossy.webp` 为 54 KB 内联版）。底图以 `data:` URI 内联进 `ET5_HERO` 常量，页面用 `mix-blend-mode:screen` 让纯黑背景透出卡片底色，因此仍是单文件、可离线。换底图后重跑：

```powershell
python tools\build_hero.py
```

`carHero()` 在底图上叠了四个透明热区（车窗、天窗、尾门、门锁），坐标用百分比定位，与底图比例解耦，换图只需微调 `left/top/width/height`。

改完跑一遍冒烟检查（46 项：四窗全控、场景配置、充电功率、热点地图与路线偏好、三套主题切换与持久化），全绿再发布：

```powershell
python tools\smoke.py
```

## 功能结构

底部 6 个 Tab + 顶部「一键场景」快捷条。

| 模块 | 内容 |
| --- | --- |
| 首页 | 续航/电量、ET5 实车线稿车况图（点车窗、天窗、后备箱、门锁直接操作）、四键快捷操作、千里眼预览、今日用车、最近动态 |
| 控车 | 门锁与儿童锁、四窗 + 天窗无级开度、后备箱（二次确认）、空调（16–32℃ / 7 档风量 / 吹面吹脚除霜 / 一键降温）、主副驾座椅三档冷暖、方向盘加热、闪灯鸣笛寻车 |
| 充电 | 电量环、插枪与启停、实时功率曲线（叠加设定上限）、充电功率上限滑杆与 60/80/100/120 预设、充电上限、预约充电（时间 + 重复规则）、电池预热、能耗周报、每公里成本、SOH 与循环次数 |
| 报告 | 驾驶周报（评分、能耗分布、7 日里程、急加速/急刹/急转弯）、常用路线能耗与分段明细、智驾报告（占比、NOA、自动泊车、无接管里程）、人工介入分析与原因分布、常遇介入地点提醒（总开关 + 半径 + 单点静音）、一键导出 9:16 分享长图 |
| 钥匙 | 蓝牙/UWB 数字钥匙卡、靠近解锁、离车落锁、感应距离、临时钥匙分享（权限 + 有效期 + 6 位口令 + 二维码）、授权列表与使用记录 |
| 安防 | 四路千里眼看车、哨兵模式（三档灵敏度）、事件模拟（靠近/位移/震动）、电子围栏半径、告警时间线 |

一键场景：默认「通勤出发、露营模式、洗车模式、接娃等候、车内小憩」五个，点右侧「配置」可改名、逐项开关空调/座椅/方向盘/车窗/天窗/车门/除霜/哨兵、调顺序、新建或删除，配置存本机。

## 架构分层

<img src="docs/images/architecture.png" width="100%">

单文件里是一条**自下而上的四层调用链**，外加一个状态机兜住全部车况。依赖方向单向：视图只调动作，动作只走管道，管道只经适配层，适配层回写状态 —— 视图永远不直接发请求，动作永远不直接改 DOM。

| 层 | 职责 | 关键实现 | 换掉它的代价 |
| --- | --- | --- | --- |
| ① 视图层 | 6 个 Tab + 顶部场景条，整块重渲染 | `viewHome()` … `viewReport()` … `viewSec()`，纯模板字符串 | — |
| ② 动作层 | 语义动作，只决定做什么 | `A.lock()` / `A.winSet(i,v)` / `A.winAll(v)` / `A.climate()` / `A.charge()` / `A.routeSheet()` / `A.hotToggle()` / `A.key()` / `A.sentry()` / `A.sheet()` | 低 |
| ③ 指令管道 | 加锁、乐观更新、失败回滚、提示、落库 | `exec(cmd,label,fn,okText)`，`exec.busy` 单指令互斥 | 低 |
| ④ 适配层 | 唯一与车对接的地方，mock / http 双通道 | `CarAdapter.send(cmd,payload)` | 只改这一层即可接真车 |
| ⑤ 状态层 | 全量车况单一来源 | `S = DEFAULT`，`save()` → `localStorage['exeed_app_v4']` | — |

两个关键解耦点：

- **换车厂只动 ④**。`http` 通道按 `docs/` 的异步指令模型发 `POST /vehicles/{vin}/commands`，拿 `commandId` 轮询结果；指令名点号式（`doors.lock`、`windows.set`、`climate.seat.set`），与 `CarAdapter.send` 严格对齐，视图零改动。
- **批量必须合并成一条指令**。`exec.busy` 同一时刻只放行一条，连发 `A.winSet()` 四次只有第一条生效（四窗全关「只关一扇」就是这么来的）。四窗统一走 `window_set_all` / `A.winAll(v)`，一次写 `S.windows`。

图上右侧是外围配套：`docs/` 提供 OpenAPI 契约（虚线箭头指向 `http` 通道），`tools/` 是截图、底图内联与回归的工程链。图由 [`tools/draw_arch.py`](tools/draw_arch.py) 生成（同时输出 SVG 源 `docs/images/architecture.svg` 与 2x PNG），改分层或加模块后重跑：

```powershell
python tools\draw_arch.py
```

## 代码结构（单文件内分段）

按上面的分层对应到 `exeed-app.html` 内部的段落顺序：

1. `:root` 令牌 + 组件样式（卡片、开关、分段、滑块、标签栏、抽屉），`body[data-theme=light|vivid]` 两套主题覆盖块
2. `ICON` / `ic()`：内联 SVG 线性图标
3. `DEFAULT` / `S` / `save()`：车辆状态机，`localStorage` 持久化
4. `CarAdapter.send(cmd, payload)`：**车控适配层**，`mock` 直接改本地状态，`http` 走真实网关
5. `exec(cmd,label,fn,okText)`：统一指令管道（忙碌遮罩 → 下发 → 状态回写 → 提示 → 落库）
6. `A.*`：所有动作，视图里的 `onclick` 只调这一层（含 `sceneManage()` / `sceneEdit()` / `sceneSave()` 这套场景配置）
7. `view*()`：六个视图，纯模板字符串渲染（`viewReport()` 的柱状图与堆叠条全部用 CSS，不依赖 Canvas）
8. `buildWeekPoster()`：周报 9:16 长图，Canvas 2D 逐块绘制（评分环、能耗堆叠、7 日柱、行为与智驾指标），导出 PNG 走 `A.shareWeek()`
9. `applyScene(cfg)` / `sceneDesc(cfg)`：场景执行器与文案生成，`S.scenes` 里存 `{id,name,cfg}`，顶部场景条与配置弹层都读它
10. `carHero()` / `drawCam()` / `drawPower()` / `drawWeek()`：实车线稿底图 + 热区、摄像头画面与图表，原生 Canvas/SVG
11. `themeApply()` / `A.themeSet()` / `cssv()`：主题应用与切换，`S.ui.theme` 存 `dark|light|vivid`，vivid 时按电量与时间生成 `--acc` 等内联变量，Canvas 通过 `cssv()` 读色

## 接口文档

`docs/` 下是从鉴权到控车、充电、钥匙、安防、报告、推送的完整接口契约（设计稿，非奇瑞/雄狮已公开 API，真机接入需与车厂对齐）。

| 文件 | 内容 |
| --- | --- |
| [docs/README.md](docs/README.md) | 总览：环境域名、三段式鉴权、异步指令模型、统一响应包、错误码、限流、curl 快速上手 |
| [docs/01-vehicle-status.md](docs/01-vehicle-status.md) | 车辆列表、整车状态全字段字典、状态新鲜度、SSE 实时通道、健康检查 |
| [docs/02-control.md](docs/02-control.md) | 全部控车指令参数表、请求与回执示例、行驶中约束、批量指令、内置场景 |
| [docs/03-charging-energy.md](docs/03-charging-energy.md) | 充电状态与曲线、启停/上限/预约/预热、能耗汇总、行程、电池健康、充电地图 |
| [docs/04-digital-key.md](docs/04-digital-key.md) | 钥匙槽位与权限、分享与撤销、BLE GATT 握手、靠近解锁 RSSI 阈值、使用记录 |
| [docs/05-security-camera.md](docs/05-security-camera.md) | 哨兵模式、电子围栏、告警事件、千里眼取流 token、抓拍与事件录像 |
| [docs/06-push-events.md](docs/06-push-events.md) | 订阅模型、消息结构、事件类型全表、Webhook 签名校验、MQTT topic、推送策略、消息中心 |
| [docs/07-driving-report.md](docs/07-driving-report.md) | 驾驶周报与事件阈值口径、常用路线与分段能耗、智驾报告、人工介入汇总与明细、常遇介入地点与提醒设置、分享长图（客户端 Canvas + 服务端出图接口）、错误码、前端对接 |
| [docs/openapi.yaml](docs/openapi.yaml) | OpenAPI 3.0.3 机器可读规范，49 条路径 / 55 个操作 / 22 个 schema |

校验与预览：

```powershell
python -m pip install openapi-spec-validator pyyaml
python -c "from openapi_spec_validator import validate; import yaml; validate(yaml.safe_load(open('docs/openapi.yaml',encoding='utf-8'))); print('ok')"
# 本地起文档站（可选）
npx @redocly/cli preview-docs docs/openapi.yaml
```

## 接入真实车辆

右上角齿轮 → 车控通道切到 `HTTP`，填网关地址。

> 下面这段是原型期的**单端点草案**（`POST {base}/vehicle/command`，一次性返回 state）。正式契约以 `docs/` 为准：拆成 `/auth/token` → `/auth/pin/verify` → `POST /vehicles/{vin}/commands` 异步指令 + `GET .../commands/{id}` 轮询，指令名改为点号式（`doors.lock`、`windows.set`、`climate.seat.set`…）。对接时在 `CarAdapter.send` 里把旧参数名映射成新指令即可，视图层不用动。

对照关系：

| 原型草案 cmd | docs 正式指令 |
| --- | --- |
| `lock` / `unlock` | `doors.lock` / `doors.unlock` |
| `window_set` | `windows.set` |
| `sunroof_set` | `sunroof.set` |
| `trunk` | `trunk.open` / `trunk.close` |
| `climate` / `climate_temp` / `climate_fan` / `climate_mode` | `climate.on` / `climate.off` / `climate.set` |
| `seat_L` / `seat_R` | `climate.seat.set` |
| `wheel_heat` / `defrost` / `quick_cool` | `climate.wheelHeat.set` / `climate.defrost` / `climate.quickCool` |
| `light_flash` / `horn` / `find_car` | `light.flash` / `horn.honk` / `vehicle.find` |
| `charge_start` / `charge_limit` / `charge_sched` | `charge.start` / `PUT /charging/limit` / `PUT /charging/schedule` |
| `sentry` / `geofence` | `sentry.set` / `PUT /security/geofence` |
| `key_prox` / `key_away` | `key.proximity.set` / `key.awayLock.set` |
| `hotspot_on` / `hotspot_radius` / `hotspot_mute` | `PUT /adas/hotspots/settings`（总开关 + 半径）/ `PUT /adas/hotspots/{hotspotId}`（单点静音） |
| `nav_to` | `nav.route`（发起导航）/ `nav.poi`（地点详情） |

原型草案（保留作参考）：

```
POST {base}/vehicle/command
{
  "cmd": "lock | unlock | window_set | sunroof_set | trunk | climate | climate_temp
        | climate_fan | climate_mode | seat_L | seat_R | wheel_heat | defrost
        | quick_cool | light_flash | horn | find_car | charge_start | charge_limit
        | charge_sched | sentry | geofence | key_prox | key_away",
  "vin": "LVTDB21B5RD0****",
  "payload": { "value": 0, "target": "FL" },
  "ts": 1764800000,
  "nonce": "a1b2c3"
}
→ { "ok": true, "state": { ...VehicleState }, "latency": 380 }
```

三种落地路径，按可行性排序：

1. **车厂开放平台**：申请车主 API（奇瑞/雄狮），把返回状态映射进 `S`，`CarAdapter.send` 改成真实请求 —— 改动只在适配层，视图不动。
2. **车机侧**：车机 ADB + 自建服务，App 通过内网穿透调用，能拿到更细的空调/座椅档位。
3. **蓝牙直连**：手机 BLE 模拟数字钥匙，只能覆盖锁车、解锁、后备箱等基础指令，需要抓包逆向特征值。

## 已知限制

- 车辆数据、能耗、告警、摄像头画面、驾驶报告均为本地模拟，千里眼是 Canvas 绘制的示意画面，接真实视频流需替换为 HLS / WebRTC 播放器。
- PWA 安装（添加到桌面）需要 HTTPS 环境；本地 `file://` 打开只有页面功能，没有安装入口。
- 场景配置存在 `localStorage`，换设备/换浏览器不会同步；多端同步要接 `docs/02` 的 `GET/POST/PUT /scenes`。
- 报告页的周报为静态样张（评分 86 / 里程 268.4 km），未与「今日用车」「行程」数据联动重算；介入提醒只做 UI 开关，不会真的触发定位与推送。
- 分享长图由本机 Canvas 绘制，字体随设备变化（iOS 苹方 / 安卓思源），对外统一投放时建议走 `docs/07` 的服务端出图接口。

## 后续可做

- 远程启动 / 增程器预热（带 10 分钟倒计时）
- 家庭多账号与权限分级（管理员 / 仅查看 / 仅解锁）
- 充电地图与沿途补能规划
- OTA 升级包管理与版本回滚
- 介入热点图层下钻：点地图上的路段看历史介入视频片段与车端感知截图
- 周报分享到车友群 / 朋友圈：接入服务端出图 + 分享文案接口（`GET /reports/driving/weekly/poster`）
- 场景支持定时触发（"每天 7:40 通勤出发"）与跨端同步（`/scenes` 服务端存储）
