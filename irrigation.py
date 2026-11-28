"""Transparent demo heuristics for irrigation demand and channel scheduling."""

CROP_RULES = {
    "wheat": {"target": 72.0, "min": 58.0, "et_base": 4.2},
    "corn": {"target": 75.0, "min": 62.0, "et_base": 5.0},
    "rice": {"target": 82.0, "min": 70.0, "et_base": 5.8},
    "vegetable": {"target": 70.0, "min": 55.0, "et_base": 4.8},
}
CROP_KC = {
    "wheat": {"seedling": 0.45, "vegetative": 0.85, "midseason": 1.15, "late": 0.65},
    "corn": {"seedling": 0.40, "vegetative": 0.80, "midseason": 1.20, "late": 0.60},
    "rice": {"seedling": 1.05, "vegetative": 1.10, "midseason": 1.20, "late": 0.90},
    "vegetable": {"seedling": 0.60, "vegetative": 1.00, "midseason": 1.05, "late": 0.80},
}
STAGE_NAMES = {"seedling": "苗期", "vegetative": "生长期", "midseason": "中期", "late": "后期"}
DEFAULT_WEATHER = {"temperature": 25.0, "humidity": 55.0, "rain": 0.0, "forecast_rain": 0.0}


def estimate_need(field, weather=None):
    """Return heuristic irrigation liters and run time in seconds."""
    weather = {**DEFAULT_WEATHER, **(weather or {})}
    crop = CROP_RULES.get(field.get("crop"), CROP_RULES["vegetable"])
    soil_mo = min(100.0, max(0.0, float(field["soil_mo"])))
    temperature_factor = max(0.7, (float(weather["temperature"]) - 15) * 0.035 + 1)
    humidity_factor = max(0.75, 1.15 - (float(weather["humidity"]) - 40) * 0.004)
    effective_rain = max(0.0, float(weather["rain"])) + max(0.0, float(weather["forecast_rain"])) * 0.7
    deficit_ratio = max(0.0, (crop["target"] - soil_mo) / 100)
    need = crop["et_base"] * temperature_factor * humidity_factor * 12 * deficit_ratio * 2.2
    need = max(0.0, need - effective_rain * 3)
    flow_lpm = max(float(field.get("flow", 1.5)), 0.1)
    return round(need, 1), int(min(3600, round(need / flow_lpm * 60)))


def estimate_water_balance(field, weather=None):
    """Estimate daily crop water balance in mm and liters using demo heuristics.

    This simplified temperature/humidity estimate is for demonstrating a
    transparent balance workflow, not an FAO-56 ET0 replacement or field advice.
    """
    weather = {**DEFAULT_WEATHER, **(weather or {})}
    crop = field.get("crop", "vegetable")
    stage = field.get("growth_stage", "vegetative")
    kc = CROP_KC.get(crop, CROP_KC["vegetable"]).get(stage, 1.0)
    temp = float(weather["temperature"])
    humidity = float(weather["humidity"])
    et0_mm = max(0.0, (temp + 5.0) * 0.12 * (1.0 - humidity / 200.0))
    etc_mm = et0_mm * kc
    rain_mm = max(0.0, float(weather["rain"])) + max(0.0, float(weather["forecast_rain"])) * 0.7
    effective_rain_mm = rain_mm * 0.8
    target = CROP_RULES.get(crop, CROP_RULES["vegetable"])["target"]
    soil_deficit_mm = max(0.0, (target - float(field["soil_mo"])) / 100.0 * 20.0)
    net_need_mm = max(0.0, etc_mm + soil_deficit_mm - effective_rain_mm)
    area_m2 = max(1.0, float(field.get("area_m2", 100.0)))
    return {
        "et0_mm": round(et0_mm, 2), "kc": kc, "etc_mm": round(etc_mm, 2),
        "effective_rain_mm": round(effective_rain_mm, 2),
        "soil_deficit_mm": round(soil_deficit_mm, 2),
        "net_need_mm": round(net_need_mm, 2),
        "recommended_liters": round(net_need_mm * area_m2, 1),
        "area_m2": area_m2, "growth_stage": stage,
        "stage_name": STAGE_NAMES.get(stage, "生长期"),
        "model_note": "演示用简化水量平衡估算，需用当地实测数据校准",
    }


def generate_schedule(fields, weather=None, channel_capacity=5.0):
    """Prioritize urgent fields and allocate a shared channel flow budget."""
    remaining = max(0.0, float(channel_capacity))
    schedule = []
    for field in fields:
        crop = CROP_RULES.get(field.get("crop"), CROP_RULES["vegetable"])
        soil_mo = min(100.0, max(0.0, float(field["soil_mo"])))
        need, duration = estimate_need(field, weather)
        schedule.append({
            **field, "need_liters": need, "duration_seconds": duration,
            "urgency": max(0.0, crop["min"] - soil_mo),
            "deficit": max(0.0, crop["target"] - soil_mo),
            "status": "建议灌溉" if need > 0 else "土壤适宜", "allocated_lpm": 0.0,
        })
    schedule.sort(key=lambda item: (item["urgency"], item["deficit"]), reverse=True)
    for item in schedule:
        if item["need_liters"] <= 0 or remaining <= 0:
            continue
        requested_lpm = item["need_liters"] * 60 / max(item["duration_seconds"], 1)
        item["allocated_lpm"] = round(min(remaining, requested_lpm), 2)
        remaining = max(0.0, remaining - item["allocated_lpm"])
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
    if float(field.get("battery", 100)) < 15:
        alerts.append({"level": "warning", "text": "传感器电量偏低"})
    if field.get("offline"):
        alerts.append({"level": "danger", "text": "传感器离线"})
    return alerts


def savings_metrics(traditional_liters, smart_liters):
    traditional = max(0.0, float(traditional_liters))
    smart = max(0.0, float(smart_liters))
    saved = max(0.0, traditional - smart)
    rate = saved / traditional * 100 if traditional else 0.0
    return {"saved_liters": round(saved, 1), "saving_rate": round(rate, 1)}
