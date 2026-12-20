from app.main import active_anomalies, should_dispatch_anomaly


def test_persistent_anomaly_triggers_once_until_conditions_return_to_normal():
    active_anomalies.clear()
    abnormal = {"temperature": 105, "vibration": 2, "pressure": 6}
    normal = {"temperature": 60, "vibration": 2, "pressure": 6}

    assert should_dispatch_anomaly("CNC-001", abnormal) is True
    assert should_dispatch_anomaly("CNC-001", abnormal) is False
    assert should_dispatch_anomaly("CNC-001", normal) is False
    assert should_dispatch_anomaly("CNC-001", abnormal) is True
    active_anomalies.clear()
