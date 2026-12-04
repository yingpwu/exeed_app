# 01 · 车辆与状态

## 1. 车辆列表

```http
GET /vehicles
Authorization: Bearer <token>
```

```json
{
  "code": 0,
  "data": {
    "items": [
      {
        "vin": "LVTDB21B5RD0TEST",
        "plateNo": "辽B·8T5E5",
        "brand": "EXEED",
        "series": "星途 ET5",
        "trim": "增程 Max 四驱",
        "modelYear": 2026,
        "powerType": "EREV",
        "color": "星夜黑",
        "nickname": "小黑",
        "role": "owner",
        "online": true,
        "boundAt": "2026-03-11T02:10:00Z",
        "coverUrl": "https://cdn.exeed-owner.example.com/vehicle/et5-black.png"
      }
    ],
    "total": 1
  }
}
```

`powerType`：`BEV` 纯电 / `EREV` 增程 / `ICE` 燃油。前端据此决定是否展示油量、增程器相关控件。
`role`：`owner` 车主 / `admin` 管理员 / `driver` 可驾驶 / `viewer` 仅查看。

## 2. 整车状态

```http
GET /vehicles/{vin}/status?fields=battery,doors,climate
Authorization: Bearer <token>
```

`fields` 可选，缺省返回全部；分字段拉取可降低弱网下的包体（全量约 3 KB）。

```json
{
  "code": 0,
  "data": {
    "vin": "LVTDB21B5RD0TEST",
    "online": true,
    "lastSeenAt": "2026-12-04T03:22:11Z",
    "powerMode": "ready",
    "gear": "P",
    "speedKph": 0,
    "odometerKm": 12864,
    "battery": {
      "soc": 68,
      "rangeEvKm": 202,
      "rangeTotalKm": 1180,
      "fuelPct": 43,
      "sohPct": 97.2,
      "cycles": 214,
      "cellDeltaC": 3,
      "voltage12v": 12.6,
      "tempC": 26
    },
    "doors": {
      "locked": true,
      "childLock": false,
      "frontLeft": "closed",
      "frontRight": "closed",
      "rearLeft": "closed",
      "rearRight": "closed",
      "trunk": "closed",
      "hood": "closed"
    },
    "windows": { "frontLeft": 0, "frontRight": 0, "rearLeft": 0, "rearRight": 0 },
    "sunroof": { "openPct": 0, "shadePct": 0 },
    "climate": {
      "on": false,
      "targetTempC": 24,
      "fanLevel": 3,
      "mode": "face",
      "defrost": false,
      "recirculation": true,
      "seatHeatDriver": 0,
      "seatVentDriver": 0,
      "seatHeatPassenger": 0,
      "seatVentPassenger": 0,
      "wheelHeat": false,
      "cabinTempC": 29,
      "outsideTempC": 24
    },
    "tires": {
      "unit": "bar",
      "fl": 2.4, "fr": 2.4, "rl": 2.4, "rr": 2.3,
      "warning": false,
      "warningWheel": null
    },
    "charging": {
      "plugged": true,
      "charging": false,
      "powerKw": 0,
      "limitPct": 90,
      "sessionKwh": 18.4,
      "remainMinutes": null,
      "schedule": { "enabled": false, "startTime": "23:30", "repeat": "daily" },
      "batteryPreheat": false,
      "gunLocked": true
    },
    "location": {
      "lat": 38.87312,
      "lng": 121.60123,
      "heading": 90,
      "accuracyM": 5,
      "address": "大连市沙河口区星海广场",
      "parkingSpot": "B2 · A-17",
      "updatedAt": "2026-12-04T03:21:50Z"
    },
    "security": {
      "sentryOn": false,
      "sentrySensitivity": 2,
      "geofence": { "enabled": false, "radiusM": 500, "lat": 38.8731, "lng": 121.6012, "name": "大连 · 星海广场" },
      "alarmActive": false
    },
    "key": {
      "bleConnected": true,
      "rssi": -62,
      "proximityUnlock": true,
      "awayLock": true,
      "proximityRangeM": 2.0
    },
    "capabilities": [
      "doors.lock", "doors.unlock", "windows.set", "sunroof.set",
      "trunk.open", "climate.set", "climate.seat.set", "climate.wheelHeat.set",
      "light.flash", "horn.honk", "vehicle.find",
      "charge.start", "charge.limit.set", "charge.schedule.set",
      "sentry.set", "geofence.set", "camera.stream", "key.share"
    ],
    "firmware": { "version": "OS 3.2.1", "otaAvailable": true, "otaVersion": "OS 3.3.0" },
    "updatedAt": "2026-12-04T03:22:11Z"
  }
}
```

### 字段字典

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `powerMode` | enum | `off` 熄火 / `acc` 附件 / `on` 通电 / `ready` 可行驶 / `charging` 充电中 |
| `gear` | enum | `P` `R` `N` `D` |
| `speedKph` | int | 车速，控车约束依赖此值（>3 km/h 视为行驶中） |
| `battery.soc` | int | 动力电池 SOC，0–100 |
| `battery.rangeEvKm` | int | 纯电续航（CLTC 折算） |
| `battery.rangeTotalKm` | int | 综合续航，纯电车型与 `rangeEvKm` 相同 |
| `battery.fuelPct` | int \| null | 燃油余量，纯电车型为 `null` |
| `battery.sohPct` | float | 电池健康度 |
| `battery.cellDeltaC` | int | 电芯最大温差，>5 建议提示检查 |
| `battery.voltage12v` | float | 12V 蓄电池电压，<11.8 提示亏电风险 |
| `doors.*` | enum | `closed` / `open` |
| `windows.*` | int | 开度百分比 0–100 |
| `sunroof.openPct` | int | 天窗开度 0–100 |
| `sunroof.shadePct` | int | 遮阳帘开度 0–100 |
| `climate.mode` | enum | `face` 吹面 / `feet` 吹脚 / `faceFeet` 吹面+吹脚 / `defrost` 除霜 |
| `climate.seatHeat*` / `seatVent*` | int | 0–3 档；加热与通风互斥，同一座椅只能一个非 0 |
| `tires.unit` | enum | `bar` / `psi` / `kpa` |
| `charging.repeat` | enum | `daily` / `weekday` / `once` |
| `key.rssi` | int | 蓝牙信号强度，负值越大越近（-50 很近，-90 很远） |

### 状态新鲜度

- `online=false` 时返回**最后一次缓存状态**，并在 `lastSeenAt` 标注时间；前端需灰显实时控件并提示「车辆离线，显示的是 X 分钟前状态」。
- `updatedAt` 与 `lastSeenAt` 的差值 > 60 秒时，App 应视为陈旧数据。

## 3. 实时通道

### 3.1 SSE（推荐，兼容性最好）

```http
GET /vehicles/{vin}/events/stream?topics=state,command,alarm
Authorization: Bearer <token>
Accept: text/event-stream
```

```
event: state
data: {"patch":{"battery.soc":67,"climate.cabinTempC":24},"ts":1764811202}

event: command
data: {"commandId":"cmd_01J9Z3K7Q8W2","status":"succeeded","statePatch":{"doors.locked":false}}

event: alarm
data: {"eventId":"evt_01J9...","type":"security.vibration","level":"high","at":"2026-12-04T03:25:00Z"}
```

- 服务端每 25 秒发一次 `: ping` 心跳，客户端 60 秒无数据则重连（指数退避 1s/2s/5s/10s）。
- `Last-Event-ID` 支持断点续传，最多回放 5 分钟。
- `patch` 使用**扁平路径**，前端按点路径合并进本地状态即可，避免整包替换导致 UI 抖动。

### 3.2 WebSocket（可选）

```
wss://ws.exeed-owner.example.com/v1/vehicle?vin=...&token=...
```

消息体与 SSE `data` 一致，多包一层 `{"topic":"state","data":{...}}`。适合同时订阅多台车。

## 4. 状态解读辅助接口

App 首页的「健康提醒」需要一个后端判定，避免每端各写一套规则：

```http
GET /vehicles/{vin}/health
```

```json
{
  "code": 0,
  "data": {
    "score": 96,
    "items": [
      { "level": "info", "code": "tire.pressure.low", "wheel": "rr", "message": "右后轮胎压 2.3 bar，低于建议值 2.4", "action": "control" },
      { "level": "warn", "code": "battery.cellDelta", "message": "电芯温差 3°C，处于正常区间上沿", "action": "detail" }
    ],
    "nextServiceKm": 15000,
    "nextServiceAt": "2027-03-01"
  }
}
```

`level`：`info` / `warn` / `danger`；`action` 用于前端跳转：`control` 跳控车页、`detail` 跳电池详情、`service` 跳预约维保。