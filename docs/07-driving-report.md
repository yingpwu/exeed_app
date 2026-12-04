# 07 · 驾驶报告与智驾分析

对应 App 的「报告」Tab：驾驶行为周报、常用路线能耗、智驾报告、人工介入分析、常遇介入地点提醒。

> 本组接口全部是**只读分析**加一类**本地设置**。统计口径由车端上传的行程（trip）与智驾事件（adas event）在服务端聚合，客户端只做展示，不在端上算分。

## 1. 数据链路

```
车端 trip / adas event ──► T+1 离线聚合 ──► reports/driving/weekly
                                      └──► routes/frequent
                                      └──► adas/report
                                      └──► adas/takeover-summary
                                      └──► adas/hotspots
                          实时事件 ──► SSE /vehicles/{vin}/events/stream（可选）
```

| 时效 | 说明 |
| --- | --- |
| 周报 | T+1，每天 03:00 重算当周累计值；当天数据标记 `partial:true` |
| 路线能耗 | T+1，按「起终点 500 m 内 + 路线相似度 > 0.8」归档为同一条常用路线 |
| 智驾 / 介入 | 事件流近实时，汇总值 T+1 |
| 热点地点 | 近 30 天滚动，同一地点 7 天内介入 ≥ 2 次才入选 |

## 2. 驾驶行为周报

```http
GET /vehicles/{vin}/reports/driving/weekly?weekStart=2026-11-30
```

`weekStart` 取周一，省略则取当前自然周。

```json
{
  "code": 0,
  "data": {
    "weekStart": "2026-11-30",
    "distanceKm": 268.4,
    "energyKwhPer100": 13.4,
    "score": 86,
    "scoreDeltaPct": -6,
    "partial": false,
    "events": { "hardAccel": 7, "hardBrake": 5, "hardTurn": 3, "speeding": 0 },
    "energyMix": [
      { "scene": "city", "pct": 52 },
      { "scene": "highway", "pct": 31 },
      { "scene": "congestion", "pct": 12 },
      { "scene": "uphill", "pct": 5 }
    ],
    "daily": [
      { "date": "2026-12-01", "distanceKm": 42.6 },
      { "date": "2026-12-02", "distanceKm": 36.1 },
      { "date": "2026-12-03", "distanceKm": 0 }
    ],
    "advice": [
      "急加速集中在 07:40–08:20 的学苑路起步段",
      "平顺给电可再省约 0.4 kWh/100km"
    ]
  }
}
```

| 字段 | 说明 |
| --- | --- |
| `score` | 0–100，由行为事件密度、平均电耗偏离、匀速占比加权；口径固定，端上不重算 |
| `scoreDeltaPct` | 与上周同口径对比，**负数为改善**（电耗降低 / 事件减少） |
| `energyMix[].scene` | `city` 城市 / `highway` 高速 / `congestion` 拥堵 / `uphill` 爬坡；`pct` 合计 100 |
| `daily[]` | 固定 7 项，周一为首；无行驶记录的日子 `distanceKm=0` |
| `partial` | 当周未结束（含今天）时为 `true`，客户端应标注「实时累计」 |

### 行为事件阈值（车端判定口径）

| 事件 | 阈值 | 去抖 |
| --- | --- | --- |
| `hard_accel` | 纵向加速度 > 0.35 g 且持续 > 0.8 s | 30 s 内合并为 1 次 |
| `hard_brake` | 纵向减速度 < −0.40 g 且持续 > 0.6 s | 30 s 内合并为 1 次 |
| `hard_turn` | 横向加速度 > 0.30 g，车速 > 30 km/h | 10 s 内合并为 1 次 |
| `speeding` | 超过路段限速 20% 且持续 > 10 s | 按路段去重 |

## 3. 行为事件明细

```http
GET /vehicles/{vin}/reports/driving/events?type=hard_accel&from=2026-11-30&to=2026-12-04&limit=20
```

```json
{
  "code": 0,
  "data": [
    {
      "id": "evt_01JQ8Z3K",
      "type": "hard_accel",
      "occurredAt": "2026-12-04T08:20:11+08:00",
      "speedKph": 38,
      "accelG": 0.42,
      "lat": 38.8732,
      "lon": 121.5411,
      "roadName": "学苑路"
    }
  ]
}
```

`limit` 默认 20、上限 100；超过上限返回 `40002`。`type` 省略表示不限类型。

## 4. 常用路线能耗

```http
GET /vehicles/{vin}/routes/frequent?days=7
```

```json
{
  "code": 0,
  "data": [
    {
      "routeId": "rt_7f21",
      "from": "家 · 星海广场",
      "to": "公司 · 软件园",
      "distanceKm": 12.4,
      "trips": 8,
      "energyKwhPer100": 14.2,
      "baselineKwhPer100": 13.7,
      "polyline": "}kvaH{...}"
    }
  ]
}
```

| 字段 | 说明 |
| --- | --- |
| `trips` | 统计窗口内完成次数，≥ 2 次才计入常用路线 |
| `baselineKwhPer100` | 该路线近 90 天分位中位数，作为对比基线 |
| 排序 | 按 `trips` 降序，最多返回 5 条 |

### 单条路线分段能耗

```http
GET /vehicles/{vin}/routes/rt_7f21/energy?from=2026-11-30&to=2026-12-04
```

```json
{
  "code": 0,
  "data": {
    "routeId": "rt_7f21",
    "segments": [
      { "label": "起步 · 冷车", "distanceKm": 1.8, "energyKwhPer100": 16.8 },
      { "label": "城区", "distanceKm": 7.2, "energyKwhPer100": 12.1 },
      { "label": "快速路", "distanceKm": 3.4, "energyKwhPer100": 15.4 }
    ],
    "baselineKwhPer100": 13.7,
    "suggestion": "冷车段占比 15%，提前 3 分钟开启电池预热可降至 14.9"
  }
}
```

分段固定 3 段（起步 / 城区 / 快速路），便于前端横向对比；不同路线的段标签可能为空数组。

## 5. 智驾报告

```http
GET /vehicles/{vin}/adas/report?from=2026-11-30&to=2026-12-04
```

```json
{
  "code": 0,
  "data": {
    "adasDistanceKm": 166.4,
    "ratioPct": 62,
    "noaDistanceKm": 38,
    "autoParkCount": 12,
    "avgKmPerTakeover": 38.2,
    "ratioDeltaPct": 7,
    "daily": [
      { "date": "2026-12-01", "adasKm": 62 },
      { "date": "2026-12-02", "adasKm": 78 }
    ]
  }
}
```

| 字段 | 说明 |
| --- | --- |
| `ratioPct` | 智驾里程 / 总里程，`adasDistanceKm` 与周报 `distanceKm` 同源同窗口 |
| `avgKmPerTakeover` | 智驾里程 ÷ 介入次数；介入次数为 0 时返回 `null` |
| `ratioDeltaPct` | 与上一自然月同窗口对比，单位为百分点 |

> 注意 `ratioDeltaPct` 是**百分点差**（62 − 55 = 7），不是相对增幅。

## 6. 人工介入分析

### 汇总

```http
GET /vehicles/{vin}/adas/takeover-summary?days=7
```

```json
{
  "code": 0,
  "data": {
    "total": 14,
    "per100km": 0.42,
    "plannedPct": 92,
    "reasons": [
      { "reason": "cut_in", "count": 4 },
      { "reason": "construction", "count": 3 },
      { "reason": "ramp_merge", "count": 3 },
      { "reason": "rain", "count": 2 },
      { "reason": "lane_fade", "count": 2 }
    ]
  }
}
```

| `reason` | 含义 |
| --- | --- |
| `cut_in` | 旁车加塞 |
| `construction` | 施工围挡 / 锥桶改道 |
| `ramp_merge` | 匝道汇入、合流区 |
| `rain` | 雨天感知降级 |
| `lane_fade` | 标线模糊、临时标线 |
| `roundabout` | 环岛 |

`plannedPct` 为「提前接管占比」：接管时距最近障碍物的 TTC > 3 s 记为预判式，反之为紧急接管。这个指标比总次数更能说明智驾是否被信任。

### 明细

```http
GET /vehicles/{vin}/adas/takeovers?from=2026-11-30&to=2026-12-04&limit=20
```

```json
{
  "code": 0,
  "data": [
    {
      "id": "tk_01JQ90A2",
      "occurredAt": "2026-12-04T08:32:07+08:00",
      "lat": 38.8761,
      "lon": 121.5388,
      "place": "学苑路 · 施工围挡",
      "reason": "construction",
      "speedKph": 38,
      "planned": true,
      "hotspotId": "hs_31c9"
    }
  ]
}
```

`hotspotId` 不为空表示该次介入已归属到某个常遇地点，可在明细里直接跳转对应热点卡片。

## 7. 常遇介入地点

```http
GET /vehicles/{vin}/adas/hotspots?days=30
```

```json
{
  "code": 0,
  "data": [
    {
      "hotspotId": "hs_31c9",
      "name": "学苑路 · 施工围挡",
      "reason": "construction",
      "count": 4,
      "lat": 38.8761,
      "lon": 121.5388,
      "distanceKm": 1.2,
      "alertEnabled": true
    }
  ]
}
```

入选规则：近 30 天内同一地点（半径 150 m）介入 ≥ 2 次，且至少跨 2 个自然日；按 `count` 降序，最多 5 条。

`distanceKm` 相对车辆最近一次上报位置，用于列表排序展示；无定位时返回 `null`。

### 7.1 地图图层（车机端可视化）

热点在地图上是一层独立图层，与导航路线、充电站同屏叠加，进入报告页即渲染，不需要每次拉一次接口。

```json
{
  "hotspotId": "hs_31c9",
  "name": "学苑路 · 施工围挡",
  "reason": "construction",
  "count": 4,
  "lat": 38.8761,
  "lon": 121.5388,
  "segmentId": "seg_88f0",
  "segmentName": "学苑路 K1+200 ~ K1+900",
  "detourKm": 0.8,
  "alertEnabled": true,
  "avoid": true,
  "firstSeenAt": "2026-11-12T08:20:00Z",
  "lastSeenAt": "2026-12-04T08:32:00Z"
}
```

| 字段 | 说明 |
| --- | --- |
| `segmentId` / `segmentName` | 热点绑定的路段，用于「避开此路段」与导航改道；同一路段多个热点会合并成一段 |
| `detourKm` | 预估绕行代价，由路网算路给出，前端仅展示，不参与计算 |
| `avoid` | 是否已加入规避；与 `navigation/route-preference` 的 `avoidSegmentIds` 保持一致 |
| `count` | 近 30 天介入次数，图层按它分档上色 |

图层规则（车机与 App 共用）：

| 介入次数 | 颜色 | 说明 |
| --- | --- | --- |
| ≥ 4 | 红 `#ff6b70` | 常驻呼吸光圈，标「高频」 |
| 3 | 琥珀 `#ffb02e` | 常规图钉 |
| ≤ 2 | 青 `#00e5c0` | 低风险，弱化显示 |
| 已规避 | 灰 `#8b9aa4` | 虚线圈，路线绕开该点 |

- 图层按视口裁剪，缩放 < 12 级时只显示 ≥ 3 次的热点，避免城市级视图糊成一团。
- 点击图钉弹出热点卡片（次数 / 成因 / 建议 / 提醒开关 / 避开开关），与列表项共用同一份数据。
- 地图底图由车机离线地图提供；无地图数据时降级为列表，不阻塞报告页渲染。

### 7.2 路线偏好：避开此路段

```http
PUT /vehicles/{vin}/navigation/route-preference
X-Control-Ticket: ct_9f2c...
```

```json
{ "avoidHotspots": true, "avoidSegmentIds": ["seg_88f0", "seg_31c9"] }
```

```json
{
  "code": 0,
  "data": {
    "avoidHotspots": true,
    "avoidSegmentIds": ["seg_88f0", "seg_31c9"],
    "estimate": { "baseKm": 12.4, "distanceKm": 13.2, "durationMin": 28, "detourKm": 0.8 }
  }
}
```

| 参数 | 约束 | 说明 |
| --- | --- | --- |
| `avoidHotspots` | 布尔 | 总开关；关闭后保留已勾选路段，但规划时不生效 |
| `avoidSegmentIds` | 字符串数组，≤ 20 | 要绕开的路段；包含无效 id 时忽略并在响应里回显实际生效列表 |

行为约定：

- **只在规划阶段改道**：行驶中遇到已规避路段只做提醒，不强制重新规划，避免导航抖动。
- 绕行代价超过 `detourKm` 的 3 倍或耗时增加 > 15 min 时，返回 `warning: "route.detourTooLong"`，前端提示「绕行较远，是否仍避开」。
- 该偏好与车机导航账号级同步；手机端修改后车机在下一次在线心跳时生效（≤ 30 s）。
- 写操作同步生效，不走 `POST /commands`；必须带 `X-Control-Ticket`，否则 `40103`。

## 8. 介入提醒设置

### 读取

```http
GET /vehicles/{vin}/adas/hotspots/settings
```

```json
{
  "code": 0,
  "data": { "enabled": true, "radiusM": 300, "channel": ["hud", "app_push"] }
}
```

### 修改

```http
PUT /vehicles/{vin}/adas/hotspots/settings
X-Control-Ticket: ct_9f2c...
```

```json
{ "enabled": true, "radiusM": 500, "channel": ["hud", "app_push", "voice"] }
```

| 参数 | 约束 | 说明 |
| --- | --- | --- |
| `enabled` | 布尔 | 总开关，关闭后所有地点都不提醒 |
| `radiusM` | 100–1000，步长 100 | 提前提醒半径；超出范围返回 `40002` |
| `channel` | 枚举数组 | `hud` 抬头显示 / `app_push` App 推送 / `voice` 语音播报 |

设置类写操作为**同步生效**，不走 `POST /commands` 的异步指令模型；但必须带 `X-Control-Ticket`，否则 `40103`。

### 单点静音 / 恢复

```http
PUT /vehicles/{vin}/adas/hotspots/hs_31c9
X-Control-Ticket: ct_9f2c...
```

```json
{ "alertEnabled": false }
```

```json
{
  "code": 0,
  "data": { "hotspotId": "hs_31c9", "alertEnabled": false }
}
```

静音只影响提醒，不影响该地点的介入统计与周报。

## 9. 错误码

除 `docs/README.md` 的通用错误码外，本组补充：

| code | message | 触发 |
| --- | --- | --- |
| `40401` | `report.notReady` | 周报尚未生成（新车或 T+1 未完成），带 `retryAfter` |
| `40402` | `route.notFound` | `routeId` 不存在或已过期归档 |
| `40903` | `adas.disabled` | 车辆未开通智驾或账号无权限查看 ADAS 数据 |
| `40002` | `param.invalid` | `radiusM` 越界、`limit` 超上限、`weekStart` 不是周一 |

## 10. 前端对接

当前原型 `CarAdapter.send` 只覆盖写指令，报告页数据是 `S.drive` 里的本地模拟。接真实网关时在适配层补一个读通道即可，视图不用动：

```js
const CarAdapter = {
  async send(cmd, payload) { /* 现有写通道 */ },

  async query(path, params) {
    if (S.adapter.mode === 'mock') return null;            // 模拟模式直接用 S.drive
    const qs = new URLSearchParams(params || {}).toString();
    const r = await fetch(`${S.adapter.base}${path}${qs ? '?' + qs : ''}`, {
      headers: { Authorization: 'Bearer ' + token }
    });
    if (!r.ok) throw new Error('报告接口返回 ' + r.status);
    return (await r.json()).data;
  }
};
```

对应关系：

| 前端字段 | 接口 |
| --- | --- |
| `S.drive.week` | `GET /reports/driving/weekly` |
| `S.drive.routes[i].cons` | `GET /routes/frequent` 的 `energyKwhPer100` |
| `S.drive.routes[i].seg` | `GET /routes/{routeId}/energy` 的 `segments[].energyKwhPer100` |
| `S.drive.adas` | `GET /adas/report` |
| `S.drive.takeover.reasons` | `GET /adas/takeover-summary` 的 `reasons` |
| `S.drive.takeover.list` | `GET /adas/takeovers` |
| `S.drive.hotspot.list` | `GET /adas/hotspots` |
| `S.drive.hotspot.on` / `radius` | `GET/PUT /adas/hotspots/settings` |
| 单点开关 | `PUT /adas/hotspots/{hotspotId}` |
| 地图图层（图钉 / 颜色分档） | `GET /adas/hotspots` 的 `lat/lon`、`count`、`avoid` |
| 「避开此路段」开关 / 路线偏好 | `PUT /navigation/route-preference` |
| 绕行里程与耗时（地图页脚） | `route-preference` 响应的 `estimate`，原型本地按 `detourKm` 累加 |

## 11. 周报分享长图

分享图有两种落地方式，**互不冲突**：客户端渲染（原型当前做法，零依赖、不上传车辆数据）+ 服务端渲染（H5 外分享、需要统一字体与水印时用）。

### 11.1 客户端渲染（当前实现）

页面内 `buildWeekPoster()` 用 `Canvas 2D` 按 1080×1920 画一张 9:16 长图，数据全部取自 `S.drive`，`canvas.toDataURL('image/png')` 后直接放进弹层预览，再通过 `<a download>` 保存。

- 入口：报告页「驾驶周报」卡片底部「生成周报长图」→ `A.shareWeek()`，导出的文件名为 `exeed-week-report-YYYY-MM-DD.png`
- 好处：不需要后端出图服务，离线可用；缺点：字体依赖设备，安卓与 iOS 的思源/苹方字重略有差异
- 回归：`python tools/smoke.py` 里的「长图可生成 / 长图尺寸 1080x1920」，`python tools/poster.py` 可单独导出 `docs/images/09-share.png`

### 11.2 服务端渲染（可选）

```http
GET /vehicles/{vin}/reports/driving/weekly/poster?weekStart=2026-12-01&theme=dark&ratio=9x16
Authorization: Bearer {access_token}
Accept: image/png
```

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `weekStart` | string(date) | 否 | 周起始（周一），缺省为最近一个已生成周报 |
| `theme` | string | 否 | `dark`（默认）/ `light`，与 App 深色科技风对齐 |
| `ratio` | string | 否 | `9x16`（竖版长图，默认，1080×1920）/ `1x1`（方图，1080×1080，用于头像与群聊） |
| `locale` | string | 否 | `zh-CN`（默认）/ `en-US` |

响应为二进制图片流：

```http
HTTP/1.1 200 OK
Content-Type: image/png
Content-Length: 746642
Cache-Control: public, max-age=86400
ETag: "w2026-12-01-dark-9x16"
```

约定：

- 同一 `weekStart` + `theme` + `ratio` 结果稳定，可用 `ETag` 缓存；周报数据修订时换 `ETag`
- 图上不出现 VIN、手机号、精确位置，只保留城市粒度（隐私合规要求，见 `docs/README.md`）
- 未生成周报返回 `40401 report.notReady`（JSON），不要返回空白图
- 二维码/邀请码等增长位由服务端参数控制，客户端不接受任意跳转链接

### 11.3 分享文案

长图之外建议同时返回一段可直接粘贴的文案，避免前端各自拼接：

```json
{
  "code": 0,
  "data": {
    "title": "我的 ET5 本周驾驶周报",
    "text": "86 分 / 268.4 km / 13.4 kWh/100km，急加速 7 次，智驾占比 62%。",
    "hashtags": ["星途ET5", "驾驶周报"],
    "posterPath": "/vehicles/LVTDB21B5RD0****/reports/driving/weekly/poster?weekStart=2026-12-01"
  }
}
```

文案里的数字必须与周报接口同源，避免用户截图与文字对不上。
