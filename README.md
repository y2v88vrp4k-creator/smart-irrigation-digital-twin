# 智灌云——智慧灌溉数字孪生系统

面向小型农田和灌区的智能灌溉原型。系统包含作物需水决策、田块与渠道数字孪生、灌溉设备控制、异常预警和节水统计。

## 功能

- 模拟或接入 ESP32 土壤传感器与水位传感器
- 根据作物、土壤、环境和当前湿度计算需水量
- 根据多田块需求和渠道容量生成灌溉顺序
- 控制微型水泵、阀门和舵机闸门
- Web 数字孪生界面实时展示田块、渠道和执行状态
- 缺水、积水、传感器异常和渠道异常预警
- 灌溉用水量、湿度达标率和节水率统计

## 快速启动

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

浏览器打开 `http://127.0.0.1:5000`。

## 测试

```bash
pytest -q
```

## ESP32 接口

发送传感器数据：

```http
POST /api/telemetry
Content-Type: application/json

{
  "field_id": "field-1",
  "soil_mo": 38,
  "soil_temp": 24,
  "water_level": 62,
  "battery": 88
}
```

控制指令通过 `/api/execute/<field_id>` 下发模拟或真实设备动作。

## 目录

- `app.py`：Web 服务与 API
- `irrigation.py`：需水、调度和预警算法
- `hardware/`：ESP32 固件示例
- `templates/`：数字孪生页面
- `tests/`：算法测试
