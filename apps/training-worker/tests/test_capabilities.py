from odei_training_worker.capabilities import detect_capabilities


def test_probe_is_read_only_and_never_claims_training_started():
    result = detect_capabilities()

    assert result["schema_version"] == 1
    assert result["execution_ready"] is False
    assert result["training_started"] is False
    assert result["accelerators"]["cpu"]["available"] is True
    assert result["host"]["cpu_count"] >= 1
    assert "memory_bytes_cgroup" in result["limits"]
    assert "cpu_cores_cgroup" in result["limits"]


def test_unknown_gpu_inventory_is_not_reported_as_available(monkeypatch):
    import odei_training_worker.capabilities as capabilities

    monkeypatch.setattr(capabilities, "_run_probe", lambda command: None)
    result = capabilities.detect_capabilities()

    assert result["accelerators"]["cuda"] is None
    assert result["accelerators"]["rocm"] is None


def test_cgroup_v2_finite_and_unlimited_memory_limits(tmp_path):
    import odei_training_worker.capabilities as capabilities

    (tmp_path / "memory.max").write_text("536870912", encoding="ascii")
    assert capabilities._read_cgroup_memory_limit(tmp_path) == 536870912
    (tmp_path / "memory.max").write_text("max", encoding="ascii")
    assert capabilities._read_cgroup_memory_limit(tmp_path) is None


def test_cgroup_v1_memory_limit_ignores_unlimited_sentinel(tmp_path):
    import odei_training_worker.capabilities as capabilities

    memory = tmp_path / "memory"
    memory.mkdir()
    limit = memory / "memory.limit_in_bytes"
    limit.write_text(str((1 << 63) - 1), encoding="ascii")
    assert capabilities._read_cgroup_memory_limit(tmp_path) is None
    limit.write_text("1073741824", encoding="ascii")
    assert capabilities._read_cgroup_memory_limit(tmp_path) == 1073741824


def test_cgroup_v2_cpu_quota_is_reported_in_cores(tmp_path):
    import odei_training_worker.capabilities as capabilities

    (tmp_path / "cpu.max").write_text("150000 100000", encoding="ascii")
    assert capabilities._read_cgroup_cpu_limit(tmp_path) == 1.5
    (tmp_path / "cpu.max").write_text("max 100000", encoding="ascii")
    assert capabilities._read_cgroup_cpu_limit(tmp_path) is None


def test_cgroup_v1_cpu_quota_is_reported_in_cores(tmp_path):
    import odei_training_worker.capabilities as capabilities

    cpu = tmp_path / "cpu"
    cpu.mkdir()
    (cpu / "cpu.cfs_quota_us").write_text("200000", encoding="ascii")
    (cpu / "cpu.cfs_period_us").write_text("100000", encoding="ascii")
    assert capabilities._read_cgroup_cpu_limit(tmp_path) == 2.0


def test_vendor_probe_does_not_inherit_parent_secrets(monkeypatch):
    import subprocess
    from types import SimpleNamespace

    import odei_training_worker.capabilities as capabilities

    captured = {}
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "must-not-leak")
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-leak")
    monkeypatch.setattr(capabilities.shutil, "which", lambda name: "/usr/bin/nvidia-smi")

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured.update(kwargs)
        return SimpleNamespace(returncode=0, stdout="GPU inventory", stderr="")

    monkeypatch.setattr(capabilities.subprocess, "run", fake_run)
    result = capabilities._run_probe(["nvidia-smi", "--version"])

    assert result["available"] is True
    assert captured["command"] == ["/usr/bin/nvidia-smi", "--version"]
    assert captured["env"] == {"LC_ALL": "C"}
    assert "AWS_SECRET_ACCESS_KEY" not in captured["env"]
    assert "OPENAI_API_KEY" not in captured["env"]
    assert captured["timeout"] == 3.0
    assert captured["check"] is False
    assert captured["capture_output"] is True
