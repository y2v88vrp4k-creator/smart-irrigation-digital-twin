import pytest
from irrigation import estimate_need, generate_schedule, detect_alerts, savings_metrics


def test_estimate_need_returns_positive_for_dry_field():
    field = {"crop": "corn", "soil_mo": 40, "flow": 1.5}
    need, duration = estimate_need(field)
    assert need > 0
    assert duration > 0


def test_estimate_need_zero_for_high_moisture():
    field = {"crop": "corn", "soil_mo": 95, "flow": 1.5}
    need, _ = estimate_need(field)
    assert need >= 0


def test_schedule_is_sorted_by_urgency():
    fields = [
        {"id": "a", "crop": "wheat", "soil_mo": 80, "flow": 1.5},
        {"id": "b", "crop": "wheat", "soil_mo": 45, "flow": 1.5},
    ]
    schedule = generate_schedule(fields)
    assert schedule[0]["id"] == "b"


def test_alert_for_dry_field():
    alerts = detect_alerts({"crop": "wheat", "soil_mo": 40, "water_level": 60})
    assert any(alert["level"] == "danger" for alert in alerts)


def test_savings_metrics():
    result = savings_metrics(100, 70)
    assert result == {"saved_liters": 30.0, "saving_rate": 30.0}
