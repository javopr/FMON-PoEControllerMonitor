import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "plugins"))
from PoEControllerPlugin import parse_poe  # noqa: E402

S = os.path.join(os.path.dirname(__file__), "samples")


def load(name):
    with open(os.path.join(S, name), encoding="utf-8") as f:
        return f.read()


class ParserTests(unittest.TestCase):
    def test_healthy(self):
        r = parse_poe({"system": load("system_poe.txt"), "hardware": load("hardware_ok.txt"),
                       "inline": load("inline_ok.txt")})
        self.assertEqual(r["poe_controller_status"], 1)
        self.assertEqual(r["poe_firmware_version"], "2.1.8")
        self.assertEqual(r["poe_power_budget_w"], 370.0)
        self.assertEqual(r["poe_ports_fault"], 0)

    def test_bad_firmware(self):
        r = parse_poe({"system": load("system_poe.txt"), "hardware": load("hardware_bad.txt"),
                       "inline": ""})
        self.assertEqual(r["poe_controller_status"], 0)
        self.assertIn("15.15.15.15", r["reason"])

    def test_no_poe_data_on_poe_model(self):
        r = parse_poe({"system": load("system_poe.txt")})
        self.assertEqual(r["poe_controller_status"], 0)

    def test_non_poe_switch_is_ok(self):
        r = parse_poe({"system": "Version: FortiSwitch-124E v7.0.0,build0100"})
        self.assertEqual(r["poe_controller_status"], 1)
        self.assertFalse(r["poe_capable"])

    def test_port_fault_counted(self):
        r = parse_poe({"system": load("system_poe.txt"), "hardware": load("hardware_ok.txt"),
                       "inline": load("inline_fault.txt")})
        self.assertEqual(r["poe_ports_fault"], 1)


if __name__ == "__main__":
    unittest.main()
