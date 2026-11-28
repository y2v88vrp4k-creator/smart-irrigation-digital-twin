"""Rule-based irrigation estimates for a classroom/demo prototype.

This is deliberately a transparent heuristic, not a crop-specific agronomic
recommendation. Calibrate thresholds and water volumes with local field data
before using it to control real irrigation equipment.
"""

CROP_RULES = {
    "wheat": {"target": 72.0, "min": 58.0, "et_base": 4.2},
    "corn": {"target": 75.0, "min": 62.0, "et_base": 5.0},
    "rice": {"target": 82.0, "min": 70.0, "et_base": 5.8},
    "vegetable": {"target": 70.0, "min": 55.0, "et_base": 4.8},
}
DEFAULT_WEATHER = {"temperature": 25.0, "humidity": 55.0, "rain": 0.0}


def estimate_need(field, weather=None):
    """Return estimated irrigation liters and run time in seconds."""
    weather = {**DEFAULT_WEATHER, **(weather or {})}
    crop = CROP_RULES.get(field.get("crop"), CROP_RULES["vegetable"])
    soil_mo = min(100.0, max(0.0, float(field["soil_mo"])))

    temperature_factor = max(0.7, (float(weather["temperature"]) - 15) * 0.035 + 1)
    humidity_factor = max(0.75, 1.15 - (float(weather["humidity"]) - 40) * 0.004)
    rainfall = max(0.0, float(weather["rain"]))
    deficit_ratio = max(0.0, (crop["target"] - soil_mo) / 100)

    need = crop["et_base"] * temperature_factor * humidity_factor * 12
    need = max(0.0, need * deficit_ratio * 2.2 - rainfall * 3)
    flow_lpm = max(float(field.get("flow", 1.5)), 0.1)
    duration = min(3600, round(need / flow_lpm * 60))
    return round(need, 1), int(duration)


def generate_schedule(fields, weather=None, channel_capacity=5.0):
    """Prioritize urgent fields and allocate a shared channel flow budget."""
    capacity = max(0.0, float(channel_capacity))
    schedule = []
    for field in fields:
        crop = CROP_RULES.get(field.get("crop"), CROP_RULES["vegetable"])
        soil_mo = min(100.0, max(0.0, float(field["soil_mo"])))
        need, duration = estimate_need(field, weather)
        schedule.append({
            **field,
            "need_liters": need,
            "duration_seconds": duration,
            "urgency": max(0.0, crop["min"] - soil_mo),
            "deficit": max(0.0, crop["target"] - soil_mo),
            "status": "建议灌溉" if need > 0 else "土壤适宜",
            "allocated_lpm": 0.0,
        })

    schedule.sort(key=lambda item: (item["urgency"], item["deficit"]), reverse=True)
    remaining = capacity
    for item in schedule:
        if item["need_liters"] <= 0 or remaining <= 0:
            continue
        requested_lpm = item["need_liters"] * 60 / max(item["duration_seconds"], 1)
        allocated = min(remaining, requested_lpm)
        item["allocated_lpm"] = round(allocated, 2)
        remaining = max(0.0, remaining - allocated)
    return schedule


def detect_alerts(field):
    crop = CROP_RULES.get(field.get("crop"), CROP_RULES["vegetable"])
    soil_mo = float(field["soil_mo"])
    water_level = float(field.get("water_level", 50))
    alerts = []
    if soil_mo < crop["min"]:
        alerts.append({"level": "danger", "text": "土壤严重缺水"})
    elif soil_mo < crop["target"]:
        alerts.append({"level": "warning", "text": "土壤湿度偏低"})
    if soil_mo > 92:
        alerts.append({"level": "danger", "text": "可能积水"})
    if water_level < 15:
        alerts.append({"level": "danger", "text": "渠道水位不足"})
    if water_level > 92:
        alerts.append({"level": "warning", "text": "渠道水位过高"})
    if field.get("offline"):
        alerts.append({"level": "danger", "text": "传感器离线"})
    return alerts


def savings_metrics(traditional_liters, smart_liters):
    traditional = max(0.0, float(traditional_liters))
    smart = max(0.0, float(smart_liters))
    saved = max(0.0, traditional - smart)
    rate = saved / traditional * 100 if traditional else 0.0
    return {"saved_liters": round(saved, 1), "saving_rate": round(rate, 1)}
