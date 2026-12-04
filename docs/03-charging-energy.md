# 03 · 充电与能耗

## 1. 充电状态

```http
GET /vehicles/{vin}/charging
```

```json
{
  "code": 0,
  "data": {
    "vin": "LVTDB21B5RD0TEST",
    "plugged": true,
    "gunLocked": true,
    "charging": false,
    "powerKw": 0,
    "chargeType": "ac",
    "soc": 68,
    "limitPct": 90,
    "sessionKwh": 18.4,
    "sessionStartAt": "2026-12-03T14:10:00Z",
    "remainMinutes": null,
    "etaFullAt": null,
    "voltage": 398,
    "current": 0,
    "batteryTempC": 26,
    "schedule": {
      "enabled": false,
      "startTime": "23:30",
      "endTime": "07:00",
      "repeat": "daily",
      "readyByTime": null
    },
    "batteryPreheat": false,
    "curve": [
      { "ts": 1764790000, "soc": 52, "powerKw": 58.2 },
      { "ts": 1764790600, "soc": 60, "powerKw": 54.0 },
      { "ts": 1764791200, "soc": 68, "powerKw": 41.6 }
    ],
    "tariff": { "type": "valley", "pricePerKwh": 0.29, "currency": "CNY" }
  }
}
```

| 字段 | 说明 |
| --- | --- |
| `chargeType` | `ac` 交流慢充 / `dc` 直流快充 |
| `curve` | 最近一次充电的采样曲线，最多 60 个点，5 分钟粒度 |
| `tariff` | 当前时段电价，用于「当前功率 = 每小时成本」的实时展示 |
| `remainMinutes` | 预计剩余时间；`charging=false` 时为 `null` |

## 2. 启停充电

```http
POST /vehicles/{vin}/commands
{ "cmd": "charge.start", "params": {} }
```

| cmd | 参数 | 说明 |
| --- | --- | --- |
| `charge.start` | `{}` | 开始充电 |
| `charge.stop` | `{}` | 停止充电（不拔枪） |

前置校验（否则 `40902`）：

| 情况 | detail |
| --- | --- |
| 未插枪 | `charge.gunNotConnected` |
| SOC 已达上限 | `charge.limitReached` |
| 电池温度 < -10°C 或 > 55°C | `charge.batteryTempOutOfRange` |
| 车辆未驻车 | `vehicle.notParked` |

回执：

```json
{ "status": "succeeded", "statePatch": { "charging.charging": true, "charging.powerKw": 58.2 } }
```

启动后 30 秒内功率可能仍为 0（握手阶段），前端应展示「正在握手…」而不是「充电失败」。

## 3. 充电上限

```http
PUT /vehicles/{vin}/charging/limit
{ "limitPct": 90 }
```

- 取值 50–100，步长 5。
- 长途出行建议 100，日常建议 80–90；低于当前 SOC 时不会立即停止充电，需显式 `charge.stop`。
- 返回 `statePatch.charging.limitPct`。

## 4. 预约充电

```http
PUT /vehicles/{vin}/charging/schedule
```

```json
{
  "enabled": true,
  "startTime": "23:30",
  "endTime": "07:00",
  "repeat": "daily",
  "readyByTime": "07:30"
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `enabled` | bool | 开关 |
| `startTime` | string | `HH:mm`，24 小时制，车辆本地时区 |
| `endTime` | string | `HH:mm`，可跨零点 |
| `repeat` | enum | `daily` / `weekday` / `once` |
| `readyByTime` | string \| null | 期望「出发前充满」，系统按功率反推开始时间，与 `startTime` 互斥 |

约束：
- `repeat=once` 执行后自动置 `enabled=false`。
- 结束时间早于开始时间视为跨天。
- 车辆离线时允许写入，指令在车辆上线后补发（`status=queued`）。

## 5. 电池预热

```http
POST /vehicles/{vin}/commands
{ "cmd": "battery.preheat", "params": { "enabled": true, "targetTempC": 20 } }
```

低温环境下提升快充功率与续航表现。`targetTempC` 10–30，默认 20。SOC < 20% 时拒绝。

## 6. 能耗报表

### 6.1 区间汇总

```http
GET /vehicles/{vin}/energy/summary?from=2026-11-28&to=2026-12-04&granularity=day
```

```json
{
  "code": 0,
  "data": {
    "unit": { "energy": "kWh", "distance": "km", "consumption": "kWh/100km" },
    "totals": {
      "distanceKm": 326.4,
      "energyKwh": 44.7,
      "fuelL": 0,
      "consumption": 13.7,
      "cost": 29.06,
      "costPerKm": 0.089,
      "savedVsFuel": 186.4
    },
    "buckets": [
      { "date": "2026-11-28", "distanceKm": 46.2, "energyKwh": 6.1, "consumption": 13.2, "cost": 3.97 },
      { "date": "2026-11-29", "distanceKm": 58.7, "energyKwh": 9.2, "consumption": 15.6, "cost": 5.98 },
      { "date": "2026-11-30", "distanceKm": 41.0, "energyKwh": 4.8, "consumption": 11.8, "cost": 3.12 }
    ],
    "breakdown": {
      "driving": 82,
      "climate": 11,
      "sentry": 5,
      "other": 2
    }
  }
}
```

- `granularity`：`day` / `week` / `month`。
- `breakdown` 为能耗占比（%），`sentry` 单独列出是必要的——哨兵模式 0.8 kWh/天，用户会明显感知续航损失。
- `savedVsFuel`：按同级别燃油车 8 L/100km、92# 油价计算的估算节省，仅供展示，需在 UI 标注「估算」。

### 6.2 单次行程

```http
GET /vehicles/{vin}/trips?limit=20&cursor=...
```

```json
{
  "items": [
    {
      "tripId": "tr_01J9...",
      "startAt": "2026-12-04T00:12:00Z",
      "endAt": "2026-12-04T00:48:00Z",
      "distanceKm": 22.6,
      "durationMin": 36,
      "avgSpeedKph": 37.7,
      "maxSpeedKph": 92,
      "energyKwh": 2.9,
      "consumption": 12.8,
      "startAddress": "星海广场 B2",
      "endAddress": "大连北站",
      "efficiencyScore": 88
    }
  ]
}
```

隐私提示：行程默认只在车机本地聚合，上传时**不含连续轨迹点**，只有起终点与聚合指标。

## 7. 电池健康

```http
GET /vehicles/{vin}/battery/health
```

```json
{
  "code": 0,
  "data": {
    "sohPct": 97.2,
    "cycles": 214,
    "ratedCapacityKwh": 34.5,
    "remainingCapacityKwh": 33.5,
    "cellDeltaC": 3,
    "cellVoltageMax": 4.02,
    "cellVoltageMin": 3.98,
    "fastChargeRatio": 0.34,
    "warranty": { "type": "首任车主终身质保", "expiresAt": null },
    "trend": [
      { "month": "2026-09", "sohPct": 98.1 },
      { "month": "2026-10", "sohPct": 97.8 },
      { "month": "2026-11", "sohPct": 97.5 },
      { "month": "2026-12", "sohPct": 97.2 }
    ],
    "advice": [
      "近 30 天快充占比 34%，建议日常以慢充为主",
      "电量长期高于 90%，建议日常充至 80–90%"
    ]
  }
}
```

`advice` 由服务端生成，避免每端硬编码规则；文字直接可展示。

## 8. 充电地图（可选扩展）

```http
GET /chargers/nearby?lat=38.873&lng=121.601&radiusM=3000&connector=gbdc&minPowerKw=60
```

返回结果与本项目无关的第三方数据源，接口仅定义壳层：

```json
{
  "items": [
    {
      "id": "cp_10293",
      "name": "星海广场 B2 快充站",
      "distanceM": 320,
      "total": 12, "available": 5,
      "maxPowerKw": 120,
      "pricePerKwh": 1.36,
      "priceServicePerKwh": 0.5,
      "connector": "gbdc",
      "lat": 38.8741, "lng": 121.6022
    }
  ]
}
```

## 9. 前端对应关系

| 界面元素 | 接口 |
| --- | --- |
| 电量环 / 续航 / 油量 | `GET /status` 的 `battery` |
| 插枪、充电中、功率 | `GET /charging` |
| 功率曲线 | `charging.curve` 直接绘制 |
| 开始/停止、拔枪提示 | `charge.start` / `charge.stop` |
| 充电上限滑杆 | `PUT /charging/limit` |
| 预约开关与时间 | `PUT /charging/schedule` |
| 能耗周报柱状图 | `GET /energy/summary?granularity=day` 的 `buckets` |
| 每公里成本 / 月度电费 | `totals.costPerKm` / `totals.cost` |
| SOH 与循环次数 | `GET /battery/health` |