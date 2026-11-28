import random
import time
from flask import Flask, jsonify, render_template, request

from irrigation import CROP_RULES, generate_schedule, detect_alerts, savings_metrics

app = Flask(__name__, static_folder="static", template_folder="templates")

fields = [
    {"id": "field-1", "name": "1号田块", "crop": "wheat", "soil_mo": 52, "soil_temp": 23.5, "water_level": 68, "battery": 92, "offline": False, "flow": 1.5},
    {"id": "field-2", "name": "2号田块", "crop": "corn", "soil_mo": 74, "soil_temp": 24.1, "water_level": 64, "battery": 86, "offline": False, "flow": 1.8},
    {"id": "field-3", "name": "3号田块", "crop": "vegetable", "soil_mo": 84, "soil_temp": 22.8, "water_level": 71, "battery": 79, "offline": False, "flow": 1.4},
]
weather = {"temperature": 27, "humidity": 48, "rain": 0}
execution = {"active_field": None, "smart_liters": 0.0, "traditional_liters": 0.0}

@app.get("/")
def index():
    return render_template("index.html", crops=CROP_RULES)

@app.get("/api/state")
def state():
    schedule = generate_schedule(fields, weather)
    all_alerts = {}
    for field in fields:
        all_alerts[field["id"]] = detect_alerts(field)
    return jsonify({
        "fields": fields,
        "weather": weather,
        "schedule": schedule,
        "alerts": all_alerts,
        "savings": savings_metrics(execution["traditional_liters"] or 50, execution["smart_liters"]),
        "execution": execution,
    })

@app.post("/api/telemetry")
def telemetry():
    data = request.get_json(silent=True) or {}
    field_id = data.get("field_id")
    field = next((item for item in fields if item["id"] == field_id), None)
    if not field:
        return jsonify({"error": "未知田块"}), 404
    allowed = {"soil_mo", "soil_temp", "water_level", "battery", "offline"}
    for key in allowed:
        if key in data:
            field[key] = data[key]
    field["updated_at"] = int(time.time())
    return jsonify({"ok": True, "field": field})

@app.post("/api/weather")
def update_weather():
    data = request.get_json(silent=True) or {}
    weather.update({key: float(data[key]) for key in ("temperature", "humidity", "rain") if key in data})
    return jsonify({"ok": True, "weather": weather})

@app.post("/api/execute/<field_id>")
def execute(field_id):
    field = next((item for item in fields if item["id"] == field_id), None)
    if not field:
        return jsonify({"error": "未知田块"}), 404
    schedule = generate_schedule([field], weather)[0]
    liters = schedule["need_liters"]
    field["soil_mo"] = min(100, field["soil_mo"] + liters * 0.9)
    execution["active_field"] = field_id
    execution["smart_liters"] += liters
    execution["traditional_liters"] += liters * 1.28
    return jsonify({"ok": True, "field": field, "liters": liters})

@app.post("/api/simulate")
def simulate():
    for field in fields:
        field["soil_mo"] = max(25, min(96, field["soil_mo"] + random.uniform(-4.5, 1.5)))
        field["soil_temp"] = round(max(10, min(38, field["soil_temp"] + random.uniform(-0.8, 0.8))), 1)
        field["water_level"] = round(max(10, min(95, field["water_level"] + random.uniform(-2, 2))), 1)
    return jsonify({"ok": True, "fields": fields})

@app.post("/api/reset")
def reset():
    execution.update({"active_field": None, "smart_liters": 0.0, "traditional_liters": 0.0})
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
