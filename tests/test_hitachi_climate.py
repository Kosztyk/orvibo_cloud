"""Hitachi profile integration checks using the upstream offline HA harness."""
import asyncio
from dataclasses import replace
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

from test_ac import (
    AC_ROW, HUB_ROW, Features, HVACMode, HomeAssistantError,
    OrviboBinaryError, climate, devices, profiles,
)


class HitachiClimateTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.hub, self.remote = devices(
            {**AC_ROW, "irDeviceId": 11232}, HUB_ROW)
        self.send = AsyncMock()
        self.entry = SimpleNamespace(
            entry_id="entry", data={"host": "test.invalid", "family_id": "family"},
            options={"selected_device_ids": ["virtual-ac"]})
        self.coord = SimpleNamespace(
            entry=self.entry,
            data=SimpleNamespace(devices=(self.remote, self.hub),
                                 binary_user_name="user", binary_password="password"),
            last_update_success=True,
            hass=SimpleNamespace(async_add_executor_job=self.send),
            tv_control_lock=asyncio.Lock())
        self.hass = SimpleNamespace(data={"orvibo_cloud": {"entry": self.coord}})
        entities = []
        await climate.async_setup_entry(self.hass, self.entry, entities.extend)
        self.entity, = entities

    async def test_passive_setup_and_capabilities(self):
        self.send.assert_not_awaited()
        self.assertIsNone(self.entity.hvac_mode)
        self.assertTrue(self.entity.available)
        self.assertEqual(self.entity._attr_min_temp, 16)
        self.assertEqual(self.entity._attr_max_temp, 32)
        self.assertEqual(self.entity._attr_fan_modes, ["auto", "low", "medium", "high"])
        self.assertFalse(self.entity._attr_supported_features & Features.SWING_MODE)
        self.assertFalse(self.entity._attr_supported_features & Features.PRESET_MODE)
        self.assertNotIn(HVACMode.AUTO, self.entity._attr_hvac_modes)

    async def test_commands_use_virtual_remote_and_correct_hub(self):
        # A second AllOne Pro of the same model must not change this route.
        other = replace(self.hub, uid="other-hub", cloud_uid="other-hardware")
        self.coord.data.devices += (other,)
        self.assertTrue(self.entity.available)
        await self.entity.async_set_hvac_mode(HVACMode.HEAT)
        await self.entity.async_set_temperature(temperature=32)
        await self.entity.async_set_fan_mode("high")
        await self.entity.async_turn_off()
        await self.entity.async_turn_on()
        self.assertEqual(self.entity.hvac_mode, HVACMode.HEAT)
        self.assertEqual(self.entity.native_target_temperature, 32)
        self.assertEqual(self.entity.fan_mode, "high")
        self.assertEqual(self.send.await_count, 5)
        for call in self.send.await_args_list:
            self.assertEqual(call.args[5:8], ("virtual-ac", "hardware", "ir control"))
            self.assertEqual(len(call.args[-1].pulses), 531)

    async def test_off_settings_do_not_transmit(self):
        await self.entity.async_set_temperature(temperature=19)
        await self.entity.async_set_fan_mode("low")
        self.send.assert_not_awaited()
        await self.entity.async_set_hvac_mode(HVACMode.COOL)
        self.assertEqual(self.entity.native_target_temperature, 19)
        self.send.assert_awaited_once()

    async def test_failed_ack_preserves_state(self):
        await self.entity.async_turn_on()
        previous = self.entity._state
        self.entity.async_write_ha_state.reset_mock()
        self.send.side_effect = OrviboBinaryError("test-only error")
        with self.assertRaises(HomeAssistantError):
            await self.entity.async_set_hvac_mode(HVACMode.COOL)
        self.assertEqual(self.entity._state, previous)
        self.entity.async_write_ha_state.assert_not_called()

    async def test_wrong_or_missing_hub_rejects_without_send(self):
        for hubs in ((), (replace(self.hub, cloud_uid="wrong"),),
                     (replace(self.hub, device_type="30"),),
                     (replace(self.hub, online=False),)):
            self.coord.data.devices = (self.remote, *hubs)
            self.assertFalse(self.entity.available)
            with self.assertRaises(HomeAssistantError):
                await self.entity.async_turn_on()
        self.send.assert_not_awaited()

    async def test_invalid_controls_do_not_transmit(self):
        for settings in (dict(mode="auto"), dict(temperature=15), dict(temperature=33),
                         dict(fan="turbo"), dict(swing="vertical"), dict(preset="eco")):
            with self.assertRaises(HomeAssistantError):
                await self.entity._async_change(**settings)
        self.send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
