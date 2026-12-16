import os
from unittest.mock import patch

import pytest
import strata
import workshop


@pytest.mark.parametrize("base", [
    "http://service.example/v1", "https://user:pass@service.example/v1",
    "https://service.example/v1?secret=x", "https://service.example",
])
def test_invalid_service(base):
    with patch.dict(os.environ, STRATA_BASE_URL=base, STRATA_MODEL="q", STRATA_API_KEY="k"):
        with pytest.raises(ValueError):
            strata.settings()


def test_tool_output_is_checked():
    with pytest.raises(RuntimeError):
        workshop.validate_receipt("CORNER CAFE 2026-0918-0457 18.10")


def test_config_routes_every_role(tmp_path, monkeypatch):
    monkeypatch.setattr(workshop, "settings", lambda: ("https://example.invalid/v1", "secret-value", "q"))
    monkeypatch.setattr(workshop.shutil, "which", lambda cmd: cmd)
    monkeypatch.setattr(workshop.subprocess, "run", lambda *args, **kwargs: None)
    with patch.dict(os.environ):
        workshop.configure(tmp_path)
    raw = (tmp_path / "openclaw.json").read_text(encoding="utf8")
    assert "secret-value" not in raw
    cfg = workshop.json.loads(raw)
    assert list(cfg["models"]["providers"]) == ["strata"]
    assert cfg["agents"]["defaults"]["model"]["fallbacks"] == []
    roles = cfg["agents"]["list"]
    assert {r["id"] for r in roles} == set(workshop.ROLES)
    assert all(r["model"] == "strata/q" for r in roles)
    assert all(r["tools"]["allow"] == ["read"] for r in roles
               if r["id"] in ("readability", "performance"))


def test_provider_mismatch(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENCLAW_CONFIG_PATH", str(tmp_path / "openclaw.json"))
    monkeypatch.setattr(workshop.subprocess, "check_output", lambda *args, **kwargs:
                        '{"meta":{"agentMeta":{"provider":"other"}}}')
    with pytest.raises(RuntimeError, match="route"):
        workshop.turn("openclaw", "main", "hello")
