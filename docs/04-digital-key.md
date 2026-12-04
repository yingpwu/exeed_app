# 04 · 数字钥匙

数字钥匙分三层能力，接口分开设计：

1. **云端授权**（分享 / 撤销 / 有效期）——走 HTTPS
2. **近场控车**（BLE / NFC / UWB）——本地加密信道，不依赖网络
3. **使用审计**（谁、何时、用哪种方式开的车）

## 1. 钥匙列表

```http
GET /vehicles/{vin}/keys
```

```json
{
  "code": 0,
  "data": {
    "items": [
      {
        "keyId": "key_01J9A1",
        "type": "owner",
        "name": "我的 iPhone",
        "status": "active",
        "permissions": ["lock", "unlock", "drive", "trunk", "climate", "charge"],
        "createdAt": "2026-03-11T02:12:00Z",
        "lastUsedAt": "2026-12-04T00:12:31Z",
        "transport": ["ble", "nfc", "uwb"],
        "deviceId": "d9f2c1a0-..."
      },
      {
        "keyId": "key_01J9B7",
        "type": "share",
        "name": "家人 · 王婷",
        "status": "active",
        "permissions": ["lock", "unlock", "drive"],
        "createdAt": "2026-12-04T03:00:00Z",
        "expiresAt": "2026-12-11T15:59:00Z",
        "maxUses": null,
        "usedCount": 2,
        "code": "488540",
        "transport": ["ble"]
      }
    ],
    "slots": { "used": 2, "total": 8 }
  }
}
```

`type`：`owner` 主钥匙（不可删除）/ `share` 分享钥匙 / `valet` 代驾钥匙 / `card` NFC 卡片。
`status`：`active` / `expired` / `revoked` / `pending`（已生成未激活）。
`slots`：车端最多保存 8 把钥匙，超限需先撤销。

## 2. 权限模型

| permission | 含义 | 说明 |
| --- | --- | --- |
| `lock` | 上锁 | 必须 |
| `unlock` | 解锁 | 必须 |
| `drive` | 启动并驾驶 | 无此项只能开门不能开走 |
| `trunk` | 后备箱 | 代驾 / 洗车常用 |
| `climate` | 空调与座椅 | 家人常用 |
| `charge` | 充电控制 | 充电桩代充场景 |
| `key.share` | 再分享 | 仅 `owner` 可给 |

预置组合（对应 App 分享面板的三个选项）：

| 面板选项 | permissions |
| --- | --- |
| 完整控车 | `lock, unlock, drive, trunk, climate, charge` |
| 仅解锁 | `lock, unlock` |
| 解锁 + 后备箱 | `lock, unlock, trunk` |

## 3. 创建分享钥匙

```http
POST /vehicles/{vin}/keys/shares
X-Control-Ticket: ct_...
```

```json
{
  "name": "代驾 · 张师傅",
  "permissions": ["lock", "unlock", "drive"],
  "validFrom": "2026-12-04T10:00:00Z",
  "validTo": "2026-12-04T22:00:00Z",
  "maxUses": 2,
  "requirePin": true
}
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `name` | string | 是 | ≤12 字，展示用 |
| `permissions` | array | 是 | 见上表 |
| `validFrom` | string | 否 | 默认当前时间 |
| `validTo` | string | 是 | 最长 30 天 |
| `maxUses` | int | 否 | 使用次数上限，`null` 为不限 |
| `requirePin` | bool | 否 | 使用时是否要输入 6 位口令，默认 `true` |

响应：

```json
{
  "code": 0,
  "data": {
    "keyId": "key_01J9B7",
    "code": "488540",
    "expiresAt": "2026-12-04T22:00:00Z",
    "qrPayload": "exeed://key?t=share&v=LVTDB21B5RD0TEST&k=key_01J9B7&c=488540&exp=1764892800&sig=7f3a9c...",
    "shareUrl": "https://exeed-owner.example.com/k/7f3a9c",
    "checkCode": "488540",
    "status": "pending"
  }
}
```

- `code` 6 位数字口令，人眼可读、口头可转述；连续输错 5 次该钥匙自锁。
- `qrPayload` 供二维码渲染，包含签名，接收方扫码后调 `POST /keys/activate` 领取密钥包。
- `shareUrl` 走微信/短信分享；落地页需登录本人账号才能激活，防止链接外传。

## 4. 激活（接收方）

```http
POST /keys/activate
Authorization: Bearer <接收方 token>

{ "qrPayload": "exeed://key?...", "code": "488540" }
```

```json
{
  "code": 0,
  "data": {
    "keyId": "key_01J9B7",
    "vin": "LVTDB21B5RD0TEST",
    "vehicleName": "星途 ET5",
    "permissions": ["lock", "unlock", "drive"],
    "expiresAt": "2026-12-04T22:00:00Z",
    "keyBundle": "base64(AES-GCM 加密的钥匙包)",
    "bundleKdf": "hkdf-sha256",
    "transport": "ble"
  }
}
```

`keyBundle` 是**离线可用**的关键：内含设备证书、BLE 长期密钥、有效期与权限位，由 TBox 公钥加密，手机端解密后存 Keychain/Keystore，之后无网也能开车门。

## 5. 撤销

```http
DELETE /vehicles/{vin}/keys/shares/{keyId}
X-Control-Ticket: ct_...
```

- 撤销在**云端立即生效、车端 60 秒内同步**。离线车辆上线后补同步。
- 如果需要「立刻失效」，调用 `POST /keys/shares/{keyId}/revoke?urgent=true`，服务端通过数据通道推 `key.revoke` 指令，耗时 3–8 秒。
- 撤销后已缓存的离线钥匙包仍然可能开门，因此**撤销通知必须同时下发到车端黑名单**，车端校验本地黑名单后才执行。

## 6. BLE 近场协议（需与车端对齐）

### 6.1 服务与特征值

| 用途 | UUID（示例，需与 TBox 确认） | 属性 |
| --- | --- | --- |
| 主服务 | `0000fe50-0000-1000-8000-00805f9b34fb` | — |
| 认证 | `0000fe51-...` | write / notify |
| 指令 | `0000fe52-...` | write-with-response |
| 状态 | `0000fe53-...` | notify |
| 测距（UWB） | `0000fe54-...` | notify |

### 6.2 握手流程

```
手机                          车端
 |--- 扫描广播(含 VIN 后6位) --->|
 |<-- 连接，读 DeviceInfo --------|
 |--- AUTH_REQ(nonce_c, cert_m) ->|
 |<-- AUTH_CHL(nonce_v) ----------|
 |--- AUTH_RSP(sig, mac) -------->|    sig = ECDSA-P256(priv_m, SHA256(nonce_c||nonce_v||vin))
 |<-- AUTH_OK(sessionId) ---------|    会话密钥 = HKDF(ECDH(priv_m, pub_v), salt=nonce_c||nonce_v)
 |--- CMD(AES-256-GCM 密文) ----->|
 |<-- ACK(状态 + 新的 nonce) ------|
```

要点：

- 每次连接重新握手，会话密钥不落盘，连接断开即销毁。
- 指令密文结构：`{cmd, params, ts, seq, nonce}`，`seq` 单调递增防重放，车端拒绝 `ts` 偏差 >30 秒的包。
- 车端在 `AUTH_OK` 后下发权限位与有效期，手机端据此置灰无权按钮，**不要只依赖 UI 隐藏**。

### 6.3 靠近解锁 / 离车落锁

由手机端做 RSSI 平滑（近 3 秒中位数），避免信号抖动导致反复开关锁：

| 事件 | 条件 | 动作 |
| --- | --- | --- |
| 靠近解锁 | 平滑 RSSI > -65 dBm 且持续 1.5 s，且当前已上锁 | `doors.unlock` |
| 离车落锁 | RSSI < -85 dBm 且持续 3 s，且主驾门已关 | `doors.lock` |

灵敏度设置对应阈值偏移：低灵敏 `-58 / -92`，中 `-65 / -85`，高 `-72 / -80`（单位 dBm）。
`GET/PUT /vehicles/{vin}/keys/proximity` 读写该配置与 `rangeM`。

## 7. NFC 卡片钥匙

- 卡片由车端写入密钥，云端只登记 `cardUid` 与权限。
- 手机 NFC 模拟需走 SE（Secure Element）或 HCE 白名单，本项目暂只支持实体卡登记：

```http
POST /vehicles/{vin}/keys/cards
{ "cardUid": "04A2B19C7F6180", "name": "备用卡" }
```

## 8. 使用记录

```http
GET /vehicles/{vin}/keys/logs?limit=50&cursor=...
```

```json
{
  "items": [
    {
      "logId": "kl_01J9...",
      "at": "2026-12-04T00:12:31Z",
      "keyId": "key_01J9A1",
      "keyName": "我的 iPhone",
      "transport": "ble",
      "action": "unlock",
      "result": "success",
      "distanceM": null,
      "ip": null
    },
    {
      "logId": "kl_01J9...",
      "at": "2026-12-03T11:41:02Z",
      "keyId": "key_01J9B7",
      "keyName": "家人 · 王婷",
      "transport": "ble",
      "action": "drive",
      "result": "success",
      "durationMin": 26,
      "distanceKm": 14.2
    }
  ]
}
```

`transport`：`ble` / `nfc` / `uwb` / `cloud`（远程）/ `card`。

## 9. 安全底线

1. 钥匙包与私钥只能存系统安全区，禁止导出。
2. 分享钥匙默认 `requirePin=true`，除非用户显式关闭。
3. 同一车辆同时生效的 `drive` 权限钥匙建议上限 3 把，超出提示。
4. 撤销、权限变更必须写审计日志并推送通知给车主。
5. 手机丢失场景：`POST /keys/{keyId}/lost` 冻结该设备全部钥匙，仅保留实体卡。