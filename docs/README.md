# 星途智控 · 车主侧开放接口文档

本目录是「星途智控」App 的车控接口契约，用于替换前端的 `CarAdapter` 模拟层。**接口为项目自建设计稿，不是奇瑞 / 雄狮官方已公开的 API**；真机接入时需要与车厂平台对齐鉴权方式、字段命名和指令集合，业务语义可沿用本文。

```
docs/
├─ README.md              总览：鉴权、通用约定、错误码、限流、快速上手
├─ 01-vehicle-status.md   车辆列表、整车状态、字段字典、实时通道
├─ 02-control.md          全部控车指令（门锁/车窗/空调/座椅/灯光…）
├─ 03-charging-energy.md  充电控制、预约、能耗报表、电池健康
├─ 04-digital-key.md      数字钥匙、临时分享、BLE/NFC 握手
├─ 05-security-camera.md  哨兵、电子围栏、告警、千里眼视频流
├─ 06-push-events.md      事件推送（MQTT / Webhook / 厂商通道）
├─ 07-driving-report.md   驾驶周报、路线能耗、智驾报告、人工介入、介入地点提醒、分享长图
└─ openapi.yaml           OpenAPI 3.0.3 机器可读定义（49 条路径 / 55 个操作 / 22 个 schema）
```

---

## 1. 环境与基础信息

| 项 | 值 |
| --- | --- |
| 生产环境 | `https://api.exeed-owner.example.com/v1` |
| 预发环境 | `https://api-staging.exeed-owner.example.com/v1` |
| 协议 | HTTPS（TLS 1.2+，建议 1.3），仅接受 `application/json; charset=utf-8` |
| 时间 | 请求/响应中的 `ts` 为秒级 Unix 时间戳；`*At` 字段为 ISO 8601 UTC（`2026-12-04T03:22:11Z`） |
| 字符集 | UTF-8，不做 URL 编码以外的转义 |
| 版本 | 路径版本 `/v1`，破坏性变更升 `/v2`，新增字段不升版本 |

## 2. 鉴权

三段式：**账号令牌 → 车控票据 → 指令下发**。查看类接口只要令牌，写操作（控车、充电、钥匙、安防）还要票据。

### 2.1 获取令牌

```http
POST /auth/token
Content-Type: application/json

{
  "grantType": "password",
  "phone": "13800001234",
  "password": "******",
  "deviceId": "d9f2c1a0-7b3e-4c88-9a11-2f6f0e5b8c71",
  "deviceModel": "iPhone17,2",
  "appVersion": "1.0.0"
}
```

```json
{
  "accessToken": "eyJhbGciOiJFUzI1NiIs...",
  "refreshToken": "rt_9f2b...",
  "expiresIn": 7200,
  "refreshExpiresIn": 2592000,
  "userId": "u_88213",
  "needPinSetup": false
}
```

- `accessToken` 有效期 2 小时，`refreshToken` 30 天。
- 刷新：`POST /auth/refresh`，body `{"refreshToken": "rt_..."}`，返回新的 `accessToken`（`refreshToken` 轮换）。
- 多设备登录不互踢，但同一账号 30 天内最多绑定 5 台设备。

### 2.2 车控票据（PIN）

用户在 App 内设置的 6 位车控密码，用于所有写操作。

```http
POST /auth/pin/verify
Authorization: Bearer <accessToken>

{ "pin": "824913", "vin": "LVTDB21B5RD0****" }
```

```json
{ "controlTicket": "ct_7c31...", "expiresIn": 600, "scope": ["control","charge","key","security"] }
```

- 票据 10 分钟有效，可重复使用；切换 VIN 需重新校验。
- 连续 5 次 PIN 错误锁定 30 分钟，返回 `40105`。
- 写操作统一带请求头 `X-Control-Ticket: ct_...`。

### 2.3 请求头约定

| 头 | 必填 | 说明 |
| --- | --- | --- |
| `Authorization` | 是 | `Bearer <accessToken>` |
| `X-Control-Ticket` | 写操作必填 | 车控票据 |
| `X-Request-Id` | 建议 | ULID，24h 内去重，作为幂等键 |
| `X-Client-Version` | 是 | 如 `app/1.0.0 (android 14)` |
| `X-Device-Id` | 是 | 设备唯一标识 |
| `Accept-Language` | 否 | `zh-CN`，影响错误文案与地址解析语言 |

## 3. 异步指令模型

车控指令经 TBox 转发到车端，正常 3–8 秒完成，最慢 20 秒。因此**写操作一律异步**：

```
POST /vehicles/{vin}/commands        202 Accepted   → commandId
GET  /vehicles/{vin}/commands/{id}   200 OK         → 轮询结果
GET  /vehicles/{vin}/events/stream   SSE            → 推送结果（推荐）
```

```json
// 202
{
  "commandId": "cmd_01J9Z3K7Q8W2",
  "status": "accepted",
  "acceptedAt": "2026-12-04T03:20:01Z",
  "expiresAt": "2026-12-04T03:20:21Z"
}
```

```json
// GET 轮询结果
{
  "commandId": "cmd_01J9Z3K7Q8W2",
  "cmd": "doors.unlock",
  "status": "succeeded",
  "latencyMs": 2840,
  "finishedAt": "2026-12-04T03:20:04Z",
  "statePatch": { "doors.locked": false }
}
```

`status` 取值：

| 值 | 含义 | 前端建议 |
| --- | --- | --- |
| `accepted` | 已受理，未下发 | 显示「正在下发」 |
| `sent` | 已下发到车端 | 显示「等待车端响应」 |
| `succeeded` | 车端确认执行成功 | 就地更新 `statePatch` |
| `failed` | 车端拒绝或执行失败 | 弹 `error.message` |
| `timeout` | 20 秒未回执 | 提示「车辆未响应」，建议下拉刷新状态 |

**幂等**：相同 `X-Request-Id` 在 24h 内重复提交，返回首个 `commandId`，不重复下发。这对「网络抖动后用户连点」的场景是必须的。

## 4. 统一响应包

成功：

```json
{ "code": 0, "message": "ok", "data": { }, "requestId": "req_01J9Z3..." }
```

失败（HTTP 状态码同步语义：4xx / 5xx）：

```json
{
  "code": 40902,
  "message": "车辆行驶中，暂不能执行该操作",
  "data": null,
  "requestId": "req_01J9Z3..."
}
```

## 5. 错误码

### 通用

| code | HTTP | 说明 |
| --- | --- | --- |
| 0 | 200 | 成功 |
| 40001 | 400 | 参数校验失败（`data.field` 指出字段） |
| 40002 | 400 | 该车型不支持此指令 |
| 40003 | 400 | 指令参数超出范围 |
| 40101 | 401 | accessToken 无效或过期 |
| 40102 | 401 | refreshToken 失效，需重新登录 |
| 40103 | 401 | 未通过车控 PIN 校验 |
| 40104 | 401 | 车控票据过期 |
| 40105 | 423 | PIN 错误次数过多，账号临时锁定 |
| 40301 | 403 | 无该车辆权限 |
| 40302 | 403 | 当前角色无此操作权限（如「仅查看」成员） |
| 40401 | 404 | 车辆不存在或未绑定 |
| 40901 | 409 | 车辆离线（TBox 未连接） |
| 40902 | 409 | 车辆状态不允许（行驶中、充电中等） |
| 40903 | 409 | 同类指令正在执行 |
| 42901 | 429 | 触发限流，`Retry-After` 头给出等待秒数 |
| 50001 | 504 | 车端执行超时 |
| 50002 | 502 | TBox 无响应 |
| 50301 | 503 | 服务维护中 |

### 业务子码（`error.detail`）

| detail | 说明 |
| --- | --- |
| `window.positioning` | 车窗防夹触发，已回退 |
| `charge.gunNotConnected` | 充电枪未连接 |
| `charge.limitReached` | 电量已达充电上限 |
| `key.shareExpired` | 分享钥匙已过期 |
| `security.cameraOffline` | 摄像头离线 |
| `security.geofenceTooSmall` | 围栏半径小于 100 m |

## 6. 限流

按「用户 + 车辆 + 接口组」维度，滑动窗口：

| 接口组 | 限制 |
| --- | --- |
| 控车指令 `POST /commands` | 6 次 / 分钟 / 车，突发 3 |
| 状态查询 | 60 次 / 分钟 |
| 充电控制 | 10 次 / 分钟 |
| 钥匙分享创建 | 5 次 / 小时 |
| 千里眼取流 token | 10 次 / 分钟，单次推流 5 分钟 |

超限返回 `42901`，带 `Retry-After: 12`。

## 7. 安全要求（接入方必须实现）

1. 令牌与票据只存 Keychain / Keystore，不落明文日志。
2. 截图、日志、崩溃上报中脱敏 VIN 后 8 位、手机号、位置。
3. 控车类请求禁止重放：`X-Request-Id` + 服务端 5 分钟时间窗校验。
4. 异地登录、换设备、连续失败需二次验证。
5. 所有写操作留审计：`userId / vin / cmd / params / 结果 / IP / 时间`，保留 180 天。

## 8. 快速上手（curl）

```bash
BASE=https://api.exeed-owner.example.com/v1
VIN=LVTDB21B5RD0TEST

# 1. 登录
TOKEN=$(curl -s -X POST $BASE/auth/token \
  -H 'Content-Type: application/json' \
  -d '{"grantType":"password","phone":"13800001234","password":"***","deviceId":"dev-1","appVersion":"1.0.0"}' \
  | jq -r .data.accessToken)

# 2. 车控票据
TICKET=$(curl -s -X POST $BASE/auth/pin/verify \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d "{\"pin\":\"824913\",\"vin\":\"$VIN\"}" | jq -r .data.controlTicket)

# 3. 查状态
curl -s $BASE/vehicles/$VIN/status -H "Authorization: Bearer $TOKEN" | jq .data.battery

# 4. 解锁
CMD=$(curl -s -X POST $BASE/vehicles/$VIN/commands \
  -H "Authorization: Bearer $TOKEN" -H "X-Control-Ticket: $TICKET" \
  -H 'Content-Type: application/json' -H 'X-Request-Id: 01J9Z3K7Q8W2' \
  -d '{"cmd":"doors.unlock","params":{}}' | jq -r .data.commandId)

# 5. 轮询结果
sleep 4
curl -s $BASE/vehicles/$VIN/commands/$CMD -H "Authorization: Bearer $TOKEN" | jq .data.status
```

## 9. 与前端代码的对应关系

`exeed-app.html` 里只有一处需要改：

```js
const CarAdapter = {
  mode: 'http',                 // 'mock' | 'http'
  base: 'https://api.exeed-owner.example.com/v1',

  async send(cmd, payload) {    // cmd 即本文的指令名，payload 为 params
    const r = await fetch(`${this.base}/vehicles/${VIN}/commands`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`,
        'X-Control-Ticket': ticket,
        'X-Request-Id': ulid()
      },
      body: JSON.stringify({ cmd, params: payload })
    });
    const { data } = await r.json();
    return this.wait(data.commandId);   // 轮询或走 SSE
  }
};
```

视图层（`viewHome / viewControl / ...`）不需要任何改动：所有按钮都已经走 `exec(cmd, ...)` → `CarAdapter.send`。

### 9.1 外观主题（纯前端，不占接口）

主题只存在客户端，不写服务端状态：`S.ui.theme ∈ {dark, light, vivid}`，落 `localStorage['exeed_app_v4']`，由 `themeApply()` 写到 `document.body.dataset.theme` 与 `meta[name=theme-color]`；`vivid` 的强调色按「电量 × 当前时间」在本地算出色相写入内联 CSS 变量，不发请求、不需要后端存偏好。

如果后续要做「换手机也保持主题」，可以只在账号偏好里加一个可选字段（本文暂不占用接口）：

```json
// GET/PUT /users/me/preferences（未纳入本版 OpenAPI）
{ "ui": { "theme": "dark" } }
```

其余视觉能力（功率曲线、热点地图、日/夜间配色）全部读 CSS 令牌，接入真实数据后无需改动。

## 10. 接口总览

| 方法 | 路径 | 用途 | 文档 |
| --- | --- | --- | --- |
| POST | `/auth/token` | 登录 | 00 |
| POST | `/auth/refresh` | 刷新令牌 | 00 |
| POST | `/auth/pin/verify` | 换取车控票据 | 00 |
| GET | `/vehicles` | 我的车辆 | 01 |
| GET | `/vehicles/{vin}/status` | 整车状态 | 01 |
| GET | `/vehicles/{vin}/health` | 健康检查 | 01 |
| GET | `/vehicles/{vin}/events/stream` | SSE 状态与回执 | 01 |
| POST | `/vehicles/{vin}/commands` | 下发指令 | 02 |
| GET | `/vehicles/{vin}/commands/{commandId}` | 指令结果 | 02 |
| GET | `/vehicles/{vin}/commands` | 指令审计 | 02 |
| POST | `/vehicles/{vin}/commands/batch` | 批量指令 | 02 |
| GET | `/vehicles/{vin}/scenes` | 场景列表（含自定义） | 02 |
| POST | `/vehicles/{vin}/scenes` | 新建自定义场景 | 02 |
| PUT | `/vehicles/{vin}/scenes/{sceneId}` | 场景改名 / 改动作 / 调顺序 | 02 |
| DELETE | `/vehicles/{vin}/scenes/{sceneId}` | 删除自定义场景 | 02 |
| POST | `/vehicles/{vin}/scenes/{sceneId}/execute` | 执行场景 | 02 |
| GET | `/vehicles/{vin}/charging` | 充电状态 | 03 |
| PUT | `/vehicles/{vin}/charging/limit` | 充电上限 | 03 |
| PUT | `/vehicles/{vin}/charging/power` | 充电功率上限调整 | 03 |
| GET | `/vehicles/{vin}/navigation/route-preference` | 读取路线偏好（介入热点规避） | 07 |
| PUT | `/vehicles/{vin}/navigation/route-preference` | 避开此路段 / 自动规避开关 | 07 |
| PUT | `/vehicles/{vin}/charging/schedule` | 预约充电 | 03 |
| GET | `/vehicles/{vin}/energy/summary` | 能耗汇总 | 03 |
| GET | `/vehicles/{vin}/trips` | 行程列表 | 03 |
| GET | `/vehicles/{vin}/battery/health` | 电池健康 | 03 |
| GET | `/chargers/nearby` | 附近充电站 | 03 |
| GET | `/vehicles/{vin}/keys` | 钥匙列表 | 04 |
| POST | `/vehicles/{vin}/keys/shares` | 创建分享钥匙 | 04 |
| DELETE | `/vehicles/{vin}/keys/shares/{keyId}` | 撤销钥匙 | 04 |
| PUT | `/vehicles/{vin}/keys/proximity` | 靠近解锁设置 | 04 |
| GET | `/vehicles/{vin}/keys/logs` | 钥匙使用记录 | 04 |
| GET | `/vehicles/{vin}/security/sentry` | 哨兵状态 | 05 |
| PUT | `/vehicles/{vin}/security/geofence` | 电子围栏 | 05 |
| GET | `/vehicles/{vin}/security/events` | 告警列表 | 05 |
| POST | `/vehicles/{vin}/security/events/{eventId}/ack` | 告警已读 | 05 |
| GET | `/vehicles/{vin}/security/clips/{eventId}/url` | 事件录像地址 | 05 |
| GET | `/vehicles/{vin}/security/cameras` | 摄像头列表 | 05 |
| POST | `/vehicles/{vin}/security/cameras/{camId}/stream-token` | 千里眼取流 | 05 |
| GET | `/vehicles/{vin}/reports/driving/weekly` | 驾驶行为周报 | 07 |
| GET | `/vehicles/{vin}/reports/driving/weekly/poster` | 周报分享长图（服务端渲染，可选） | 07 |
| GET | `/vehicles/{vin}/reports/driving/events` | 行为事件明细 | 07 |
| GET | `/vehicles/{vin}/routes/frequent` | 常用路线能耗 | 07 |
| GET | `/vehicles/{vin}/routes/{routeId}/energy` | 路线分段能耗 | 07 |
| GET | `/vehicles/{vin}/adas/report` | 智驾报告 | 07 |
| GET | `/vehicles/{vin}/adas/takeover-summary` | 人工介入汇总 | 07 |
| GET | `/vehicles/{vin}/adas/takeovers` | 介入事件明细 | 07 |
| GET | `/vehicles/{vin}/adas/hotspots` | 常遇介入地点 | 07 |
| GET | `/vehicles/{vin}/adas/hotspots/settings` | 介入提醒设置 | 07 |
| PUT | `/vehicles/{vin}/adas/hotspots/settings` | 修改提醒设置 | 07 |
| PUT | `/vehicles/{vin}/adas/hotspots/{hotspotId}` | 单点静音 | 07 |
| POST | `/push/subscriptions` | 推送订阅 | 06 |
| GET | `/messages` | 消息中心 | 06 |