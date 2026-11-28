# 智灌云——智慧灌溉数字孪生系统

面向小型农田和灌区的智能灌溉教学原型，包含作物需水估算、共享渠道调度、天气/降雨影响、异常告警、历史记录及数字孪生展示。

## 新增功能
- 按作物和生育阶段设置 Kc，展示简化 ET₀、ETc 和田间水量平衡。
- 将当前降雨及预报降雨折算为有效雨量，调整灌溉建议。
- 按田块面积将净需水深换算为升数。
- 记录模拟灌溉事件并导出 CSV。
- 传感器电量、离线、渠道水位及土壤异常告警。

功能思路参考了公开项目 [HAsmartirrigation](https://github.com/altmenorg/HAsmartirrigation) 和 [NeverDry](https://github.com/never-dry/NeverDry)，采用独立实现，详情见 [docs/REFERENCE_AND_FEATURES.md](docs/REFERENCE_AND_FEATURES.md)。

## 启动
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
打开 http://127.0.0.1:5000；运行测试：`pytest -q`。

## API
- `GET /api/state`：田块、建议、水量平衡、告警、历史概览
- `POST /api/telemetry`：接收传感器遥测
- `POST /api/weather`：更新温度、湿度、当前/预报降雨
- `POST /api/execute/<field_id>`：模拟执行灌溉并记录历史
- `GET /api/history.csv`：导出模拟灌溉 CSV
- `POST /api/simulate`、`POST /api/reset`

## 重要边界
需水算法是可解释的演示启发式，不是已校准的农艺模型。灌溉历史暂存在内存中，应用重启会清空。执行接口只模拟水分变化，没有驱动真实泵阀。接入实物前需完成田间标定、电气隔离、急停、缺水保护和超时关闭等安全验证。
