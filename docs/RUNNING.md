# 运行说明

## 本地运行

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

访问：http://127.0.0.1:5000

## Docker 运行

```bash
docker compose up --build
```

## 界面演示

1. 调整环境温度、湿度和降雨量。
2. 点击“更新气象数据”。
3. 观察田块颜色、灌溉建议和实时预警变化。
4. 点击田块灌溉按钮，��看水量和节水统计变化。
5. 点击“模拟田间变化”，演示传感器变化过程。

## 数据接口

- `GET /api/state`：获取系统状态
- `POST /api/telemetry`：上传传感器数据
- `POST /api/weather`：更新气象数据
- `POST /api/execute/<field_id>`：执行田块灌溉
- `POST /api/simulate`：模拟田间变化
- `POST /api/reset`：重置实验数据
