"""test_diagnostics: anonymized diagnostics download."""

import json
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.powerocean_single_phase.const import DOMAIN
from custom_components.powerocean_single_phase.diagnostics import (
    async_get_config_entry_diagnostics,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
RAW_RESPONSE = (FIXTURES_DIR / "response_modified.json").read_text("utf-8")

SN = "SN_INVERTERBOX01"
DATA = {
    "device_id": SN,
    "email": "test@example.com",
    "password": "password123",
    "model_id": "83",
}


@pytest.fixture(autouse=True)
def enable_custom_integrations_fixture(enable_custom_integrations):
    """Enable custom integrations in HA tests."""
    return


async def _set_up(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        version=2,
        minor_version=2,
        unique_id=f"PowerOcean {SN}",
        title="PowerOcean",
        data=DATA,
        options={"friendly_name": "PowerOcean", "scan_interval": 10},
    )
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.powerocean_single_phase.ecoflow.HAEcoflowApi.async_authorize",
            return_value=None,
        ),
        patch(
            "custom_components.powerocean_single_phase.ecoflow.HAEcoflowApi.fetch_raw",
            return_value=json.loads(RAW_RESPONSE),
        ),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def test_diagnostics(hass: HomeAssistant) -> None:
    entry = await _set_up(hass)
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    dumped = json.dumps(diagnostics)

    # No credentials, no serial numbers
    for secret in ("test@example.com", "password123", "SN_BATTERIEPACK01", SN):
        assert secret not in dumped
    assert diagnostics["entry"]["data"]["email"] == "**REDACTED**"

    # The raw response is included, with placeholders
    quota = diagnostics["api_response"]["data"]["quota"]
    assert set(quota) == set(json.loads(RAW_RESPONSE)["data"]["quota"])
    assert diagnostics["api_response"]["data"]["systemName"] == "**REDACTED**"

    # Devices with their structure and current values
    devices = diagnostics["devices"]
    assert devices["SN_MAIN"]["datapoints"]["JTS1_EMS_CHANGE_REPORT_bpSoc"] == 5
    batteries = [d for d in devices.values() if d["model"] == "PowerOcean Battery"]
    assert len(batteries) == 2
    assert all(b["via_device"] == "SN_MAIN" for b in batteries)
    assert diagnostics["coordinator"]["last_update_success"] is True


async def test_diagnostics_use_no_deprecated_home_assistant_api(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """Home Assistant reports deprecated calls via its logger helpers.frame."""
    entry = await _set_up(hass)
    caplog.clear()

    await async_get_config_entry_diagnostics(hass, entry)

    reports = [
        r.getMessage()
        for r in caplog.records
        if r.name == "homeassistant.helpers.frame"
    ]
    assert reports == []
