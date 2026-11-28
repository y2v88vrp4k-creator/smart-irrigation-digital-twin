import csv
import io
import random
import time
from flask import Flask, jsonify, make_response, render_template, request

from irrigation import CROP_RULES, estimate_water_balance, generate_schedule, detect_alerts, savings_metrics

app = Flask(__name__, static_folder="static", template_folder="templates")
INITIAL_FIELDS = [
    {"id": "field-1", "name": "1号田块", "crop": "wheat", "growth_stage": "vegetative", "area_m2": 100, "soil_mo": 52.0, "soil_temp": 23.5, "water_level": 68.0, "battery": 92, "offline": False, "flow": 1.5},
    {"id": "field-2", "name": "2号田块", "crop": "corn", "growth_stage": "midseason", "area_m2": 120, "soil_mo": 74.0, "soil_temp": 24.1, "water_level": 64.0, "battery": 86, "offline": False, "flow": 1.8},
    {"id": "field-3", "name": "3号田块", "crop": "vegetable", "growth_stage": "vegetative", "area_m2": 80, "soil_mo": 84.0, "soil_temp": 22.8, "water_level": 71.0, "battery": 79, "offline": False, "flow": 1.4},
]
INITIAL_WEATHER = {"temperature": 27.0, "humidity": 48.0, "rain": 0.0, "forecast_rain": 0.0}
fields = [field.copy() for field in INITIAL_FIELDS]
weather = INITIAL_WEATHER.copy()
execution = {"active_field": None, "smart_liters": 0.0, "traditional_liters": 0.0}
irrigation_history = []


def numeric_payload(data, limits):
    values = {}
    for key, (low, high) in limits.items():
        if key in data:
            try:
                value = float(data[key])
            except (TypeError, ValueError):
                raise ValueError(f"{key} 必须是数字")
            if not low <= value <= high:
                raise ValueError(f"{key} 超出允许范围 {low}–{high}")
            values[key] = value
    return values


@app.get("/")
def index():
    return render_template("index.html", crops=CROP_RULES)


@app.get("/api/state")
def state():
    return jsonify({
        "fields": fields, "weather": weather,
        "schedule": generate_schedule(fields, weather),
        "water_balance": {field["id"]: estimate_water_balance(field, weather) for field in fields},
        "alerts": {field["id"]: detect_alerts(field) for field in fields},
        "savings": savings_metrics(execution["traditional_liters"], execution["smart_liters"]),
        "execution": execution, "history": irrigation_history[-10:][::-1],
    })


@app.get("/api/history.csv")
def history_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["时间", "田块", "作物", "灌溉量(L)", "灌前湿度(%)", "灌后湿度(%)", "方式"])
    for row in irrigation_history:
        writer.writerow([row["timestamp"], row["field_name"], row["crop"], row["liters"], row["soil_before"], row["soil_after"], row["mode"]])
    response = make_response("\ufeff" + output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=zhiguan-irrigation-history.csv"
    return response


@app.post("/api/telemetry")
def telemetry():
    data = request.get_json(silent=True) or {}
    field = next((item for item in fields if item["id"] == data.get("field_id")), None)
    if not field:
        return jsonify({"error": "未知田块"}), 404
    try:
        values = numeric_payload(data, {"soil_mo": (0, 100), "soil_temp": (-10, 70), "water_level": (0, 100), "battery": (0, 100)})
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    field.update(values)
    if "offline" in data:
        field["offline"] = bool(data["offline"])
    field["updated_at"] = int(time.time())
    return jsonify({"ok": True, "field": field})


@app.post("/api/weather")
def update_weather():
    data = request.get_json(silent=True) or {}
    try:
        weather.update(numeric_payload(data, {"temperature": (-20, 60), "humidity": (0, 100), "rain": (0, 500), "forecast_rain": (0, 500)}))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400
    return jsonify({"ok": True, "weather": weather})


@app.post("/api/execute/<field_id>")
def execute(field_id):
    field = next((item for item in fields if item["id"] == field_id), None)
    if not field:
        return jsonify({"error": "未知田块"}), 404
    if field.get("offline"):
        return jsonify({"error": "传感器离线，已阻止灌溉"}), 409
    schedule = generate_schedule([field], weather)[0]
    liters = schedule["need_liters"]
    if liters <= 0:
        return jsonify({"ok": True, "field": field, "liters": 0, "message": "当前无需灌溉"})
    soil_before = field["soil_mo"]
    field["soil_mo"] = round(min(100.0, field["soil_mo"] + liters * 0.9), 1)
    field["updated_at"] = int(time.time())
    execution["active_field"] = field_id
    execution["smart_liters"] += liters
    execution["traditional_liters"] += liters * 1.28
    irrigation_history.append({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"), "field_name": field["name"],
        "crop": field["crop"], "liters": round(liters, 1), "soil_before": soil_before,
        "soil_after": field["soil_mo"], "mode": "数字孪生模拟",
    })
    del irrigation_history[:-200]
    return jsonify({"ok": True, "field": field, "liters": liters})


@app.post("/api/simulate")
def simulate():
    for field in fields:
        field["soil_mo"] = round(max(25, min(96, field["soil_mo"] + random.uniform(-4.5, 1.5))), 1)
        field["soil_temp"] = round(max(10, min(38, field["soil_temp"] + random.uniform(-0.8, 0.8))), 1)
        field["water_level"] = round(max(10, min(95, field["water_level"] + random.uniform(-2, 2))), 1)
    return jsonify({"ok": True, "fields": fields})


@app.post("/api/reset")
def reset():
    fields[:] = [field.copy() for field in INITIAL_FIELDS]
    weather.clear()
    weather.update(INITIAL_WEATHER)
    execution.update({"active_field": None, "smart_liters": 0.0, "traditional_liters": 0.0})
    irrigation_history.clear()
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
