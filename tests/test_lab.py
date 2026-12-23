import pytest
from pydantic import ValidationError

from app.devices import collect
from app.inventory import INVENTORY
from app.schemas import Command, JobRequest
from app.storage import save_output


def test_command_allowlist():
    with pytest.raises(ValidationError):
        JobRequest(command="configure terminal", devices=["switch01"])


def test_duplicate_device_validation():
    with pytest.raises(ValidationError):
        JobRequest(command=Command.INTERFACE_STATUS, devices=["switch01", "switch01"])


def test_mock_collection(monkeypatch):
    monkeypatch.setenv("DEVICE_MODE", "mock")
    monkeypatch.setenv("SIMULATED_DELAY_SECONDS", "0")
    from app.config import get_settings
    get_settings.cache_clear()
    output = collect(INVENTORY["switch01"], Command.INTERFACE_STATUS)
    assert "SIMULATED OUTPUT" in output
    assert "show interface status" in output
    get_settings.cache_clear()


def test_output_file(tmp_path, monkeypatch):
    monkeypatch.setenv("RESULTS_DIR", str(tmp_path))
    from app.config import get_settings
    get_settings.cache_clear()
    path = save_output("test-job", "switch01", "interface_status", "sample")
    assert (tmp_path / path).read_text() == "sample"
    get_settings.cache_clear()
