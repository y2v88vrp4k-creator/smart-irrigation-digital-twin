# 运行说明

## 本地启动

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell 使用：.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

打开 http://127.0.0.1:5000。当前服务仅监听本机地址，适合本地演示。

## Docker 启动

```bash
docker compose up --build
```

## 验证

```bash
pytest -q
```

## 演示流程

1. 调整温度、湿度和降雨量并更新。
2. 观察建议排序、田块颜色和预警。
3. 点击“执行灌溉”查看模拟结果与用水统计。
4. 点击“模拟田间变化”刷新模拟传感器数据。
5. 重置按钮恢复传感器、天气和用水数据。

## API

- `GET /api/state`：系统状态
- `POST /api/telemetry`：上传传感器数据，例如 `{"field_id":"field-1","soil_mo":38,"water_level":62}`
- `POST /api/weather`：更新天气数据，例如 `{"temperature":27,"humidity":48,"rain":0}`
- `POST /api/execute/<field_id>`：模拟单田块灌溉
- `POST /api/simulate`：推进模拟传感器数据
- `POST /api/reset`：恢复演示初始状态

接口对数值范围做校验。该原型没有用户认证、持久化或真实泵阀驱动；不要暴露公网，也不要直接用于真实灌溉。
