import pytest
from app import app, fields, weather, execution
from irrigation import estimate_need, generate_schedule, detect_alerts, savings_metrics


@pytest.fixture(autouse=True)
def reset_state():
    app.test_client().post('/api/reset')
    yield


def test_estimate_need_returns_positive_for_dry_field():
    need, duration = estimate_need({"crop": "corn", "soil_mo": 40, "flow": 1.5})
    assert need > 0 and duration > 0


def test_schedule_prioritizes_dry_field_and_respects_capacity():
    rows = generate_schedule([
        {"id": "wet", "crop": "wheat", "soil_mo": 80, "flow": 1.5},
        {"id": "dry", "crop": "wheat", "soil_mo": 45, "flow": 1.5},
    ], channel_capacity=1.0)
    assert rows[0]["id"] == "dry"
    assert sum(row["allocated_lpm"] for row in rows) <= 1.0


def test_alerts_and_saving_metrics():
    alerts = detect_alerts({"crop": "wheat", "soil_mo": 40, "water_level": 60})
    assert any(item["level"] == "danger" for item in alerts)
    assert savings_metrics(100, 70) == {"saved_liters": 30.0, "saving_rate": 30.0}


def test_state_and_home_page():
    client = app.test_client()
    assert client.get('/').status_code == 200
    data = client.get('/api/state').get_json()
    assert len(data['fields']) == 3
    assert 'schedule' in data


def test_telemetry_validates_ranges_and_unknown_field():
    client = app.test_client()
    assert client.post('/api/telemetry', json={"field_id": "missing"}).status_code == 404
    assert client.post('/api/telemetry', json={"field_id": "field-1", "soil_mo": 120}).status_code == 400
    response = client.post('/api/telemetry', json={"field_id": "field-1", "soil_mo": 44})
    assert response.status_code == 200
    assert response.get_json()['field']['soil_mo'] == 44


def test_weather_update_and_invalid_values():
    client = app.test_client()
    assert client.post('/api/weather', json={"rain": 12}).status_code == 200
    assert weather['rain'] == 12
    assert client.post('/api/weather', json={"humidity": 101}).status_code == 400


def test_execute_updates_water_and_offline_guard():
    client = app.test_client()
    response = client.post('/api/execute/field-1')
    assert response.status_code == 200
    assert response.get_json()['liters'] > 0
    assert execution['smart_liters'] > 0
    client.post('/api/telemetry', json={"field_id": "field-1", "offline": True})
    assert client.post('/api/execute/field-1').status_code == 409


def test_reset_restores_demo_state():
    client = app.test_client()
    client.post('/api/telemetry', json={"field_id": "field-1", "soil_mo": 25})
    client.post('/api/reset')
    assert fields[0]['soil_mo'] == 52.0
