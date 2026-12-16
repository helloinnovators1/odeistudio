from odei_training_worker.capabilities import detect_capabilities


def test_probe_is_read_only_and_never_claims_training_started():
    result = detect_capabilities()

    assert result["schema_version"] == 1
    assert result["execution_ready"] is False
    assert result["training_started"] is False
    assert result["accelerators"]["cpu"]["available"] is True
    assert result["host"]["cpu_count"] >= 1


def test_unknown_gpu_inventory_is_not_reported_as_available(monkeypatch):
    import odei_training_worker.capabilities as capabilities

    monkeypatch.setattr(capabilities, "_run_probe", lambda command: None)
    result = capabilities.detect_capabilities()

    assert result["accelerators"]["cuda"] is None
    assert result["accelerators"]["rocm"] is None
