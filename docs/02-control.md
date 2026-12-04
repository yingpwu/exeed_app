# 02 · 控车指令

所有指令共用同一个入口，`cmd` 决定语义，`params` 随指令而定：

```http
POST /vehicles/{vin}/commands
Authorization: Bearer <token>
X-Control-Ticket: ct_...
X-Request-Id: 01J9Z3K7Q8W2
Content-Type: application/json

{ "cmd": "doors.unlock", "params": {}, "timeoutMs": 20000 }
```

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `cmd` | string | 是 | 指令名，见下表 |
| `params` | object | 是 | 指令参数，无参数传 `{}` |
| `timeoutMs` | int | 否 | 车端等待上限，默认 20000，上限 30000 |
| `dryRun` | bool | 否 | 只校验不执行，用于按钮预置灰判断 |

## 1. 指令总表

| 分组 | cmd | 说明 | 行驶中 |
| --- | --- | --- | --- |
| 门锁 | `doors.lock` | 四门上锁 + 折耳 + 布防 | 禁止 |
| | `doors.unlock` | 四门解锁 | 禁止 |
| | `doors.childLock.set` | 儿童锁开关 | 允许 |
| | `trunk.open` | 后备箱弹起 | 禁止 |
| | `trunk.close` | 后备箱关闭 | 禁止 |
| 窗 | `windows.set` | 单窗/全车窗开度 | 部分 |
| | `windows.vent` | 四窗留缝 10% | 部分 |
| | `sunroof.set` | 天窗开度 | 禁止 |
| | `sunshade.set` | 遮阳帘开度 | 允许 |
| 空调 | `climate.on` / `climate.off` | 空调开关 | 允许 |
| | `climate.set` | 温度/风量/模式/循环 | 允许 |
| | `climate.defrost` | 前后除霜 + 后视镜加热 | 允许 |
| | `climate.seat.set` | 座椅加热/通风 | 允许 |
| | `climate.wheelHeat.set` | 方向盘加热 | 允许 |
| | `climate.quickCool` | 一键降温预设 | 允许 |
| | `climate.recirculation.set` | 内外循环 | 允许 |
| 灯与寻车 | `light.flash` | 闪灯 3 次 | 允许 |
| | `horn.honk` | 鸣笛 1 声 | 禁止 |
| | `vehicle.find` | 闪灯 + 鸣笛 | 禁止 |
| | `mirror.fold` | 后视镜折叠/展开 | 禁止 |
| 车辆 | `vehicle.remoteStart` | 远程上电（增程可预热） | 禁止 |
| | `vehicle.remoteStop` | 远程下电 | 允许 |

「行驶中」判定：`speedKph > 3` 或 `gear != P`。拒绝时返回 `40902`。

## 2. 门锁与尾门

### doors.lock / doors.unlock

无参数。上锁同时执行：折叠后视镜、开启防盗布防、关闭未关车窗（车型支持时）。

```json
// 请求
{ "cmd": "doors.lock", "params": {} }

// 回执 statePatch
{ "doors.locked": true, "windows.frontLeft": 0, "windows.frontRight": 0, "windows.rearLeft": 0, "windows.rearRight": 0, "mirrorFolded": true }
```

约束：
- 车内有钥匙或钥匙在车内 1.5 m 内时，`doors.lock` 返回 `40902 / detail: "key.insideVehicle"`。
- 解锁后 60 秒无开门动作，车端自动回锁；App 应展示倒计时（可选）。

### doors.childLock.set

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `enabled` | bool | 是 | 是否开启 |
| `side` | enum | 否 | `both`（默认）/ `left` / `right` |

### trunk.open / trunk.close

```json
{ "cmd": "trunk.open", "params": { "heightPct": 100 } }
```

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `heightPct` | int | 开启高度 50–100，带记忆功能的车型生效 |

**必须二次确认**：前端在调用前弹确认框（车后有人/物风险）。服务端不做确认，只做状态校验。

## 3. 车窗与天窗

### windows.set

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `position` | enum | 是 | `frontLeft` / `frontRight` / `rearLeft` / `rearRight` / `all` |
| `openPct` | int | 是 | 0–100，步长 10 |

```json
{ "cmd": "windows.set", "params": { "position": "all", "openPct": 10 } }
```

```json
{ "statePatch": { "windows.frontLeft": 10, "windows.frontRight": 10, "windows.rearLeft": 10, "windows.rearRight": 10 } }
```

约束：
- 防夹触发会回退并返回 `50001 / detail: "window.positioning"`，此时 `statePatch` 保留实际开度。
- 车速 >3 km/h 时仅允许「关闭」方向，打开方向返回 `40902`。
- 单次开度变化 >50% 建议前端二次确认（防误触）。

### windows.vent

四窗统一 10% 留缝，无参数。适合暴晒通风、车内宠物短时停留场景。

### sunroof.set / sunshade.set

| 参数 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `openPct` | int | 是 | 0–100，步长 10 |

天窗在车速 >3 km/h 或检测到雨量传感器触发时拒绝打开（`40902 / detail: "sunroof.rainDetected"`）。

## 4. 空调

### climate.on / climate.off

无参数。`climate.on` 使用上次记忆设定；冷车时若 `outsideTempC > 30`，车端自动切到最大风量 2 分钟后回落。

### climate.set

| 参数 | 类型 | 范围 | 说明 |
| --- | --- | --- | --- |
| `targetTempC` | float | 16–32，步长 0.5 | 目标温度 |
| `fanLevel` | int | 1–7 | 风量档位 |
| `mode` | enum | `face` / `feet` / `faceFeet` / `defrost` | 出风模式 |
| `recirculation` | bool | — | 内循环 |

字段全部可选，只传需要修改的项。

```json
{ "cmd": "climate.set", "params": { "targetTempC": 22, "fanLevel": 3, "mode": "face" } }
```

```json
{ "statePatch": { "climate.on": true, "climate.targetTempC": 22, "climate.fanLevel": 3, "climate.mode": "face" } }
```

### climate.defrost

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `enabled` | bool | 开/关 |
| `rear` | bool | 是否同时开后风挡与后视镜加热，默认 `true` |

### climate.seat.set

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `seat` | enum | `driver` / `passenger` |
| `heat` | int | 0–3，加热档位 |
| `vent` | int | 0–3，通风档位 |

`heat` 与 `vent` 不能同时非 0，否则返回 `40003`。前端 7 档控件映射：

| UI 档位 | 参数 |
| --- | --- |
| 冷 3 / 冷 2 / 冷 1 | `vent: 3 / 2 / 1`, `heat: 0` |
| 关 | `vent: 0`, `heat: 0` |
| 热 1 / 热 2 / 热 3 | `heat: 1 / 2 / 3`, `vent: 0` |

### climate.wheelHeat.set

`{ "enabled": true }`。到温后自动降档，车端上报 `climate.wheelHeat` 仍为 `true`。

### climate.quickCool

一键降温预设：`targetTempC=18`、`fanLevel=5`、`mode=face`、`recirculation=true`、主驾座椅通风 2 档。

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `durationMin` | int | 运行时长 5–30，默认 15，到时自动关闭 |

## 5. 灯光与寻车

| cmd | 参数 | 行为 |
| --- | --- | --- |
| `light.flash` | `times`（1–5，默认 3） | 只闪转向灯/日行灯 |
| `horn.honk` | `times`（1–3，默认 1） | 只鸣笛 |
| `vehicle.find` | `times`（1–5，默认 3） | 闪灯 + 鸣笛交替，地库寻车 |

限制：`horn.honk` / `vehicle.find` 在 22:00–07:00 之间仍允许，但服务端会在回执里带 `quietHours: true`，建议前端提示「夜间鸣笛可能扰民」。

## 6. 远程上电（增程 / 燃油）

```json
{ "cmd": "vehicle.remoteStart", "params": { "durationMin": 10, "climateSync": true } }
```

- `durationMin` 5–15，默认 10，到时自动下电。
- `climateSync=true` 时同步启动空调，沿用上次设定。
- 车内检测到钥匙、车门未关、电量 <15% 时拒绝（`40902`）。
- 增程车型额外返回 `engineOn: true`，可用于「增程器预热」。

## 7. 批量与场景

### 7.1 同车批量（一次下发，车端顺序执行）

```http
POST /vehicles/{vin}/commands/batch
```

```json
{
  "commands": [
    { "cmd": "windows.set", "params": { "position": "all", "openPct": 10 } },
    { "cmd": "sunroof.set", "params": { "openPct": 60 } },
    { "cmd": "climate.set", "params": { "targetTempC": 26, "fanLevel": 1 } }
  ],
  "onError": "continue"
}
```

`onError`：`continue` 默认，单条失败不影响后续；`abort` 遇错即停，已执行的**不回滚**。

> 车控没有事务语义，这一点必须在前端文案里说清：「部分指令可能已生效」。

响应返回 `batchId` 与逐条 `commandId`：

```json
{ "batchId": "bat_01J9...", "commands": [{ "commandId": "cmd_a..." }, { "commandId": "cmd_b..." }, { "commandId": "cmd_c..." }] }
```

查询：`GET /vehicles/{vin}/batches/{batchId}` → 各子指令状态汇总。

### 7.2 服务端场景（推荐，可跨端复用）

```http
GET    /vehicles/{vin}/scenes                    # 列表，含自定义，按 order 升序
POST   /vehicles/{vin}/scenes                    # 新建自定义场景
PUT    /vehicles/{vin}/scenes/{sceneId}          # 改名 / 改动作 / 调顺序
DELETE /vehicles/{vin}/scenes/{sceneId}          # 删除自定义场景（内置只能改名）
POST   /vehicles/{vin}/scenes/{sceneId}/execute  # 执行（服务端展开成批量指令）
```

内置场景（App 顶部默认的 5 个快捷项）：

| sceneId | 名称 | 动作 |
| --- | --- | --- |
| `commute` | 通勤出发 | 空调 22°C/3 档/吹面、主驾加热 1 档、方向盘加热、上锁 |
| `camp` | 露营模式 | 空调 26°C/1 档、四窗 10%、天窗 60%、解锁（车内用电） |
| `wash` | 洗车模式 | 关窗、关天窗、上锁 |
| `pickup` | 接娃等候 | 空调 24°C/2 档、副驾通风 2 档、上锁 |
| `nap` | 车内小憩 | 空调 25°C/1 档、四窗 5%、天窗 20% |

「内置」只是「不可删除」，改名、改动作、调顺序都允许 —— 用户把「露营模式」改成「海边吹风」是正当需求，不要锁死。

自定义场景（新建 / 改名 / 调序）：

```json
POST /vehicles/{vin}/scenes
{
  "name": "下班回家",
  "order": 5,
  "steps": [
    { "cmd": "climate.set", "params": { "targetTempC": 24, "fanLevel": 3 } },
    { "cmd": "climate.seat.set", "params": { "seat": "driver", "heat": 1 } },
    { "cmd": "doors.lock", "params": {} }
  ]
}
```

```json
PUT /vehicles/{vin}/scenes/commute
{ "name": "早上上班", "order": 0 }
```

约定：

- `name` 最多 8 个字符（前端 `maxlength=8`，服务端仍需校验，超长返回 `40002`）
- `order` 是整数，允许稀疏；列表返回时按 `order ASC, createdAt ASC` 排，重排时前端可以只传被拖动的两条
- `steps` 至少 1 条，否则 `40002`；执行时按数组顺序下发，语义等同 `7.1` 的批量（失败不回滚）
- 执行走 `POST .../execute`，返回 `batchId`，前端拿到后按批量查询接口轮询
- 删除内置场景返回 `403 scene.builtin`；删除后被引用的定时任务要一并停用
- 自定义场景的创建、改名、删除都要写审计（`source=api`），因为「谁改了我的上车温度」是常见投诉点

> **原型当前做法**：`exeed-app.html` 把场景存在 `localStorage` 的 `S.scenes`（字段 `{id,name,cfg}`，`cfg` 是面向前端的语义对象，不是 `steps`），执行时由 `applyScene(cfg)` 落到 `S`。接真网关时把 `cfg` 映射成 `steps` 即可，界面不用改。多端同步时以服务端为唯一真相，冲突按 `updatedAt` 后写胜。

## 8. 前端交互建议（与 `exeed-app.html` 一致）

1. **按钮点击 → 忙碌遮罩 → 回执 → 就地更新**：不要整页刷新，用 `statePatch` 合并。
2. **失败别静默**：`40901` 提示「车辆离线」并引导下拉刷新；`40902` 提示具体原因；`50001` 提示「车辆未响应，请稍后重试」。
3. **连点保护**：同一 `cmd` 未完成前禁用按钮（服务端 `40903` 是兜底）。
4. **本地回声**：指令受理后先把 UI 置为「目标态」并加 70% 透明度，回执到了再转实心，避免 3–8 秒的空窗。
5. **审计可见**：控车记录页 `GET /vehicles/{vin}/commands?limit=20`，让用户能查「谁在什么时候开了我的车」。

## 9. 指令审计查询

```http
GET /vehicles/{vin}/commands?from=2026-12-01T00:00:00Z&to=2026-12-04T00:00:00Z&limit=50
```

```json
{
  "items": [
    {
      "commandId": "cmd_01J9Z3K7Q8W2",
      "cmd": "doors.unlock",
      "status": "succeeded",
      "operator": { "userId": "u_88213", "name": "吴**", "source": "app" },
      "latencyMs": 2840,
      "createdAt": "2026-12-04T03:20:01Z"
    }
  ],
  "nextCursor": null
}
```

`source`：`app` / `key`（数字钥匙）/ `schedule`（预约场景）/ `api`（第三方）。