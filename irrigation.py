from datetime import datetime, timezone

CROP_RULES = {
    "wheat": {"target": 72, "min": 58, "et_base": 4.2},
    "corn": {"target": 75, "min": 62, "et_base": 5.0},
    "rice": {"target": 82, "min": 70, "et_base": 5.8},
    "vegetable": {"target": 70, "min": 55, "et_base": 4.8},
}


def estimate_need(field, weather=None):
    """Estimate irrigation water (liters) and water duration."""
    weather = weather or {"temperature": 25, "humidity": 55, "rain": 0}
    crop = CROP_RULES.get(field["crop"], CROP_RULES["vegetable"])
    soil_mo = float(field["soil_mo"])

    temperature_factor = max(0.7, float(weather["temperature"] - 15) * 0.035 + 1)
    humidity_factor = max(0.75, 1.15 - float(weather["humidity"] - 40) * 0.004)
    rainfall = max(0, float(weather["rain"]))

    deficit_ratio = max(0.0, (crop["target"] - soil_mo) / 100)
    need = crop["et_base"] * temperature_factor * humidity_factor * 12
    need *= deficit_ratio * 2.2
    need = max(0, need - rainfall * 3)

    duration = round(need / max(field.get("flow", 1.5), 0.1) * 60)
    return round(need, 1), int(min(duration, 3600))


def generate_schedule(fields, weather=None, channel_capacity=5.0):
    """Prioritize fields by urgency and share channel capacity fairly."""
    schedule = []
    for field in fields:
        crop = CROP_RULES.get(field["crop"], CROP_RULES["vegetable"])
        need, duration = estimate_need(field, weather)
        urgency = max(0, crop["min"] - field["soil_mo"])
        deficit = max(0, crop["target"] - field["soil_mo"])
        schedule.append({
            **field,
            "need_liters": need,
            "duration_seconds": duration,
            "urgency": urgency,
            "deficit": deficit,
            "status": "灌溉中" if need > 0 else "土壤适宜",
        })

    schedule.sort(key=lambda item: (item["urgency"], item["deficit"]), reverse=True)
    remaining = channel_capacity
    for item in schedule:
        allocated = min(remaining, max(item["need_liters"] / 12, 0.5) if item["need_liters"] > 0 else 0)
        item["allocated_lpm"] = round(allocated, 2)
        remaining = max(0, remaining - allocated)
    return schedule


def detect_alerts(field):
    crop = CROP_RULES.get(field["crop"], CROP_RULES["vegetable"])
    alerts = []
    soil_mo = float(field["soil_mo"])
    water_level = float(field.get("water_level", 50))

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
    saved = max(0, traditional_liters - smart_liters)
    rate = saved / traditional_liters * 100 if traditional_liters else 0
    return {"saved_liters": round(saved, 1), "saving_rate": round(rate, 1)}
