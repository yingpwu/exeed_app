# 06 · 事件推送

状态变化与告警必须主动推给 App，否则用户看到的永远是「上次刷新时」的车况。

三条通道并行，按重要性分流：

| 通道 | 用途 | 延迟 |
| --- | --- | --- |
| SSE / WebSocket | 前台实时状态与指令回执 | <1 s |
| 厂商推送（APNs / 华为 / 小米 / OPPO / vivo） | 后台告警通知 | 1–5 s |
| 短信 / 电话 | 高危告警兜底（拖车、破窗） | 5–30 s |

## 1. 订阅模型

App 启动后：

```http
POST /push/subscriptions
Authorization: Bearer <token>

{
  "deviceId": "d9f2c1a0-...",
  "platform": "ios",
  "pushToken": "a1b2c3...",
  "topics": ["alarm", "command", "charge", "ota", "security"],
  "quietHours": { "enabled": true, "from": "23:00", "to": "07:00", "exceptLevels": ["high"] }
}
```

`topics`：

| topic | 内容 |
| --- | --- |
| `alarm` | 车辆告警（震动、位移、破窗） |
| `security` | 围栏进出、哨兵开关结果 |
| `command` | 指令执行结果（前台也会收到） |
| `charge` | 充电开始/结束、预约生效 |
| `ota` | 新版本可升级、升级完成 |
| `key` | 钥匙被使用、被撤销 |
| `service` | 保养提醒、召回通知 |

退订：`DELETE /push/subscriptions/{deviceId}`。

## 2. 消息结构

```json
{
  "id": "msg_01J9D3",
  "type": "security.vibration",
  "level": "high",
  "title": "检测到异常震动",
  "body": "右后门位置震动强度超阈值，已录制 20 秒视频",
  "vin": "LVTDB21B5RD0TEST",
  "at": "2026-12-04T03:25:00Z",
  "data": {
    "eventId": "evt_01J9C2",
    "deeplink": "exeed://vehicle/LVTDB21B5RD0TEST/security/events/evt_01J9C2",
    "clipUrl": "https://cdn.../evt_01J9C2.mp4"
  },
  "collapseKey": "security.vibration",
  "ttlSec": 3600
}
```

- `deeplink` 必须带，点击直接落到对应详情页，避免用户「点进去还要找」。
- `collapseKey` 相同则覆盖旧通知，防止告警刷屏。
- `ttlSec` 过期不再投递（例如「充电完成」2 小时后没意义）。

## 3. 事件类型表

| type | level | 标题 | 去重 |
| --- | --- | --- | --- |
| `security.approach` | low | 检测到有人靠近车辆 | 5 分钟 |
| `security.vibration` | high | 检测到异常震动 | 2 分钟 |
| `security.tow` | high | 车辆发生位移 | 不合并 |
| `security.doorOpen` | high | 车门被打开 | 不合并 |
| `security.windowBreak` | high | 检测到破窗 | 不合并 |
| `security.geofenceExit` | mid | 车辆驶出围栏 | 10 分钟 |
| `security.lowSoc` | mid | 电量偏低 | 12 小时 |
| `tire.low` | mid | 胎压异常 | 6 小时 |
| `charge.started` | low | 已开始充电 | 合并 |
| `charge.completed` | low | 充电完成 | 合并 |
| `charge.interrupted` | mid | 充电中断 | 5 分钟 |
| `command.failed` | low | 指令执行失败 | 1 分钟 |
| `key.used` | low | 数字钥匙被使用 | 合并 |
| `key.revoked` | mid | 钥匙已撤销 | 不合并 |
| `ota.available` | low | 发现新版本 | 24 小时 |
| `ota.completed` | low | 升级完成 | 不合并 |
| `vehicle.offline` | mid | 车辆已离线 | 24 小时 |

## 4. Webhook（服务端到服务端）

给自有后台、家庭屏、智能家居用：

```http
POST https://your-server.com/hooks/exeed
X-Exeed-Signature: t=1764811202,v1=5f3c9a...
Content-Type: application/json
```

签名算法：

```
signed = `${timestamp}.${rawBody}`
v1 = HMAC-SHA256(secret, signed)  // hex
```

校验要求：

1. `|now - t| < 300` 秒，防重放。
2. 用**原始 body 字节**计算，不能先 JSON 反序列化再序列化。
3. 返回 2xx 视为成功；非 2xx 按 1s / 5s / 30s / 5min / 30min 重试 5 次，之后进死信队列。
4. 幂等：用 `id` 去重，同一条可能重投。

## 5. MQTT（车机侧 / 局域网场景）

```
broker: mqtts://mqtt.exeed-owner.example.com:8883
topic:  exeed/{vin}/event/{type}
qos:    1
auth:   username=userId, password=accessToken
```

Payload 与第 2 节一致。适合自建中控屏、车机端订阅。

## 6. 推送策略

| 规则 | 说明 |
| --- | --- |
| 免打扰 | 23:00–07:00 只推 `high`，`low/mid` 攒到次日 8:00 合并成一条摘要 |
| 频控 | 同一 `collapseKey` 10 分钟内最多 2 条 |
| 降级 | 厂商通道失败 → 站内信 → （高危）短信 |
| 静默 | 用户正在前台时，不弹系统通知，只更新 UI |
| 已读 | 通知点击后调 `POST /vehicles/{vin}/security/events/{id}/ack` |

## 7. 消息中心

App 内「消息」页需要历史，不能只依赖推送：

```http
GET /messages?limit=30&cursor=...&topic=alarm
```

```json
{
  "items": [
    {
      "id": "msg_01J9D3",
      "type": "security.vibration",
      "level": "high",
      "title": "检测到异常震动",
      "body": "右后门位置震动强度超阈值，已录制 20 秒视频",
      "read": false,
      "at": "2026-12-04T03:25:00Z",
      "deeplink": "exeed://..."
    }
  ],
  "unreadCount": 3
}
```

`POST /messages/read`（body：`{"ids":["msg_01J9D3"]}`）批量已读；`POST /messages/read-all`。

## 8. 前端接入检查清单

- [ ] App 启动注册 `deviceId` 与推送 token，失败不影响主流程
- [ ] 前台收到推送不弹窗，直接更新本地状态
- [ ] 点击通知解析 `deeplink`，落到具体车辆的具体页面
- [ ] 推送 token 变更（重装、换机）时重新 `POST /push/subscriptions`
- [ ] 免打扰设置与后端 `quietHours` 双向同步
- [ ] 消息中心未读数与角标一致