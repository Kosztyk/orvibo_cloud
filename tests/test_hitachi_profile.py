"""Dependency-free checks for the experimental bedroom Hitachi route."""

import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest

PACKAGE = "_hitachi_profile_tests"
package = ModuleType(PACKAGE)
package.__path__ = [str(Path(__file__).resolve().parents[1] /
                       "custom_components/orvibo_cloud")]
sys.modules[PACKAGE] = package
profiles = importlib.import_module(f"{PACKAGE}.ac_profiles")


def decode(signal):
    spaces = signal.pulses[3:-1:2]
    return bytes(sum((value == 1250) << bit
                     for bit, value in enumerate(spaces[offset:offset + 8]))
                 for offset in range(0, len(spaces), 8))


class HitachiProfileTests(unittest.TestCase):
    def setUp(self):
        self.profile = profiles.IR_PROFILES[("5", "2", "11232")]

    def test_exact_profile_match_only(self):
        def device(kind, subtype, profile):
            return SimpleNamespace(device_type=kind, sub_device_type=subtype, ir_profile_id=profile)
        self.assertIs(profiles.ac_profile(device("5", "2", "11232")), self.profile)
        for args in (("5", "2", "11233"), ("5", "1", "11232"), ("6", "2", "11232")):
            self.assertIsNone(profiles.ac_profile(device(*args)))

    def test_published_off_frame(self):
        command = self.profile.command(profiles.ACState(
            "off", 25, "auto", previous_mode="heat"))
        self.assertEqual(decode(command.infrared), bytes.fromhex(
            "01 10 00 40 BF FF 00 CC 33 92 6D 13 EC 64 9B 00 FF 00 FF 00 "
            "FF 00 FF 00 FF 56 A9 C1 3E 00 FF 00 FF"))

    def test_modes_temperature_and_fan_fields(self):
        for mode, code in {"heat": 6, "cool": 3, "dry": 5, "fan_only": 1}.items():
            for temperature in range(16, 33):
                for fan, fan_code in {"auto": 5, "low": 1, "medium": 3, "high": 4}.items():
                    with self.subTest(mode=mode, temperature=temperature, fan=fan):
                        signal = self.profile.command(profiles.ACState(
                            mode, temperature, fan)).infrared
                        self.assertEqual(signal.frequency, 38000)
                        self.assertEqual(len(signal.pulses), 531)
                        frame = decode(signal)
                        self.assertEqual(frame[25], (fan_code << 4) | code)
                        self.assertEqual(frame[13] >> 2,
                                         27 if mode == "fan_only" else temperature)
                        self.assertEqual(frame[27], 0xD1)
                        for offset in range(3, 33, 2):
                            self.assertEqual(frame[offset] ^ frame[offset + 1], 255)

    def test_passive_start_and_unsupported_controls(self):
        self.assertIsNone(self.profile.default.mode)
        self.assertEqual(self.profile.hub_type, "67")
        for state in (profiles.ACState("heat", 15), profiles.ACState("heat", 33),
                      profiles.ACState("auto", 23),
                      profiles.ACState("heat", 23, "auto", "horizontal")):
            with self.assertRaises(ValueError):
                self.profile.command(state)


if __name__ == "__main__":
    unittest.main()
