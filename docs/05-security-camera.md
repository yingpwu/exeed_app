# 05 · 安防与千里眼

## 1. 哨兵模式

```http
GET /vehicles/{vin}/security/sentry
```

```json
{
  "code": 0,
  "data": {
    "enabled": false,
    "sensitivity": 2,
    "recordBefore": 5,
    "recordAfter": 15,
    "powerDrawKwhPerDay": 0.8,
    "minSoc": 20,
    "activeNow": false,
    "disabledReason": null
  }
}
```

| 字段 | 说明 |
| --- | --- |
| `sensitivity` | 1 低 / 2 中 / 3 高，对应震动阈值与移动侦测距离 |
| `recordBefore/After` | 事件前后录制秒数，总时长上限 60 s |
| `minSoc` | 低于该电量自动退出哨兵，避免亏电 |
| `disabledReason` | `lowSoc` / `notParked` / `cameraFault` / `userOff` |

开启：

```http
POST /vehicles/{vin}/commands
{ "cmd": "sentry.set", "params": { "enabled": true, "sensitivity": 2 } }
```

约束：必须 `gear=P`、四门关闭、SOC ≥ `minSoc`，否则 `40902` 并给出 `detail`。

功耗提醒必须在 UI 明示：0.8 kWh/天 ≈ 满电续航少 4–6 km，长期停放会触发 `lowSoc` 自动退出。

## 2. 电子围栏

```http
PUT /vehicles/{vin}/security/geofence
```

```json
{
  "enabled": true,
  "center": { "lat": 38.8731, "lng": 121.6012 },
  "radiusM": 500,
  "name": "大连 · 星海广场",
  "notifyOn": ["exit", "enter"]
}
```

- `radiusM` 100–2000，小于 100 返回 `40003 / detail: "security.geofenceTooSmall"`。
- 位置抖动会在边界附近产生误报，服务端做**滞回**：出界判定用 `radiusM`，回界判定用 `radiusM × 0.85`。
- `notifyOn` 支持只报出界（默认）或进出都报。

查询：

```http
GET /vehicles/{vin}/security/geofence
```

## 3. 告警事件

```http
GET /vehicles/{vin}/security/events?from=...&to=...&level=high&limit=50
```

```json
{
  "items": [
    {
      "eventId": "evt_01J9C2",
      "type": "security.vibration",
      "level": "high",
      "at": "2026-12-04T03:25:00Z",
      "location": { "lat": 38.87312, "lng": 121.60123, "address": "星海广场 B2 · A-17" },
      "description": "右后门位置震动强度超阈值",
      "clip": { "url": "https://cdn.../evt_01J9C2.mp4", "durationSec": 20, "expiresAt": "2026-12-11T03:25:00Z" },
      "snapshotUrl": "https://cdn.../evt_01J9C2.jpg",
      "acknowledged": false
    }
  ],
  "nextCursor": "c_9f2b"
}
```

事件类型：

| type | level | 触发条件 |
| --- | --- | --- |
| `security.approach` | low | 有人停留 > 15 s |
| `security.vibration` | high | 震动强度超阈值 |
| `security.tow` | high | 车身姿态异常 + 位移 |
| `security.doorOpen` | high | 非钥匙方式开门 |
| `security.windowBreak` | high | 玻璃破碎声学特征 |
| `security.geofenceExit` | mid | 驶出围栏 |
| `security.geofenceEnter` | low | 驶入围栏 |
| `security.lowSoc` | mid | SOC < 20% 且未插枪 |
| `security.tireLow` | mid | 胎压 < 1.8 bar |

确认已读：

```http
POST /vehicles/{vin}/security/events/{eventId}/ack
```

## 4. 千里眼

### 4.1 摄像头列表

```http
GET /vehicles/{vin}/security/cameras
```

```json
{
  "items": [
    { "id": "cam1", "name": "前视", "online": true, "resolution": "1920x1080", "fov": "wide" },
    { "id": "cam2", "name": "后视", "online": true, "resolution": "1920x1080", "fov": "wide" },
    { "id": "cam3", "name": "左视", "online": true, "resolution": "1280x720", "fov": "fisheye" },
    { "id": "cam4", "name": "右视", "online": false, "resolution": "1280x720", "fov": "fisheye" },
    { "id": "cam5", "name": "车内", "online": true, "resolution": "1280x720", "fov": "cabin" }
  ]
}
```

### 4.2 取流

```http
POST /vehicles/{vin}/security/cameras/{camId}/stream-token
```

```json
{
  "code": 0,
  "data": {
    "token": "st_01J9...",
    "protocol": "webrtc",
    "url": "wss://media.exeed-owner.example.com/rtc?token=st_01J9...",
    "hlsUrl": "https://media.exeed-owner.example.com/live/cam1/index.m3u8?token=st_01J9...",
    "expiresIn": 300,
    "maxDurationSec": 300
  }
}
```

- 单次推流 5 分钟，到时前端自动续取 token。
- 优先 WebRTC（延迟 <500 ms），弱网降级 HLS（延迟 3–5 s）。前端用 `protocol` 字段决策。
- 车辆必须处于**驻车且有网络**状态；行驶中不可用（法规要求）。
- 隐私：车内摄像头默认禁看，需车主二次授权并留审计。

### 4.3 抓拍

```http
POST /vehicles/{vin}/security/cameras/{camId}/snapshot
```

```json
{ "code": 0, "data": { "url": "https://cdn.../snap_01J9.jpg", "expiresAt": "2026-12-11T03:30:00Z", "width": 1920, "height": 1080 } }
```

耗时 2–4 秒（唤醒摄像头 + 编码 + 上传），前端需 loading 态。

### 4.4 事件录像

事件录像保留 7 天（可配置 3/7/30 天），URL 带签名，过期需重新申请：

```http
GET /vehicles/{vin}/security/clips/{eventId}/url
```

## 5. 防盗与账号安全

| 场景 | 处理 |
| --- | --- |
| 车辆被拖走 | `security.tow` 推送到 App + 短信 + 电话（可选） |
| 异地解锁 | 二次验证（PIN + 短信） |
| 连续 3 次控车失败 | 15 分钟内禁止该设备控车 |
| 车辆离线超 24 h | 每日一次提醒，允许关闭 |

## 6. 前端对应关系

| 界面元素 | 接口 |
| --- | --- |
| 四宫格千里眼 | `GET /security/cameras` + `POST .../stream-token` |
| 点击放大 | 同一 token，切到大画面播放器 |
| 哨兵开关与灵敏度 | `sentry.set`（异步指令）；`GET /security/sentry` 读状态 |
| 事件模拟按钮（演示用） | 前端 mock，真实环境只读 `GET /security/events` |
| 围栏半径滑杆 | `PUT /security/geofence` |
| 告警时间线 | `GET /security/events` |
| 告警已读 | `POST .../events/{id}/ack` |