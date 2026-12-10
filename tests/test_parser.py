import glob, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "plugins"))
from PoEControllerPlugin import parse_poe, PoEControllerPlugin, error_code  # noqa: E402

S = os.path.join(os.path.dirname(__file__), "samples")


def load(model):
    d = os.path.join(S, model)
    out = {}
    for k in ("system", "hardware", "inline"):
        with open(os.path.join(d, k + ".txt"), encoding="utf-8") as f:
            out[k] = f.read()
    return out


# Real captures from FortiSwitchOS 7.6.6 (hostname/serial/MAC sanitized).
EXPECTED = {
    "FS-124F": ("2.2.3", "PD69210", 370.0, 18.0, 24),
    "FS-148F": ("2.2.3", "PD69210", 740.0, 43.0, 48),
    "FS-110G": ("1.0.1.8", "RTL8239", 200.0, 3.7, 8),
    "FS-448E": ("1.2.0.8", "BCM59136", 800.0, 32.8, 48),
    "FS-424E": ("1.7.0.1", "BCM59121", 421.0, 31.9, 24),
}


class RealSamples(unittest.TestCase):
    def test_all_models_healthy(self):
        for model, (fw, pse, budget, cons, nports) in EXPECTED.items():
            with self.subTest(model=model):
                r = parse_poe(load(model))
                self.assertEqual(r["poe_controller_status"], 1, r)
                self.assertEqual(r["poe_firmware_version"], fw)
                self.assertEqual(r["poe_pse_controller"], pse)
                self.assertEqual(r["poe_power_budget_w"], budget)
                self.assertEqual(r["poe_power_consumed_w"], cons)
                self.assertGreaterEqual(r["poe_ports_total"], nports)
                self.assertEqual(r["poe_ports_fault"], 0)
                self.assertEqual(r["poe_ports_status"], 1)


class RealFailure(unittest.TestCase):
    """Real failed-controller signature (from a user screenshot): PSE Controller: BCM59XXX (0xff)."""

    def test_pse_not_identified(self):
        with open(os.path.join(S, "FS-448E-FAILED", "hardware.txt"), encoding="utf-8") as f:
            hw = f.read()
        r = parse_poe({"system": load("FS-448E")["system"], "hardware": hw, "inline": ""})
        self.assertEqual(r["poe_controller_status"], 0)
        self.assertIn("BCM59XXX", r["reason"])

    def test_pse_failure_even_if_inline_looks_fine(self):
        o = load("FS-448E")
        o["hardware"] = o["hardware"].replace("BCM59136", "BCM59XXX (0xff)")
        self.assertEqual(parse_poe(o)["poe_controller_status"], 0)


class AllPortsDisabled(unittest.TestCase):
    """Failure signature from a user screenshot: every port Status/State = Disabled."""

    def _all_disabled(self):
        import re
        o = load("FS-448E")
        o["inline"] = re.sub(r"Enabled\s+(Delivering Power|Searching)", "Disabled  Disabled", o["inline"])
        return o

    def test_all_disabled_is_failure(self):
        r = parse_poe(self._all_disabled())
        self.assertEqual(r["poe_controller_status"], 0)
        self.assertEqual(r["poe_ports_status"], 0)
        self.assertEqual(r["ports_disabled_count"], r["poe_ports_total"])
        self.assertIn("Disabled", r["reason"])

    def test_some_disabled_is_ok(self):
        o = load("FS-448E")
        o["inline"] = o["inline"].replace("port1 ", "port1 ", 1)
        o["inline"] = __import__("re").sub(r"(port1\s+)Enabled(\s+)\S+( \S+)?", r"\1Disabled\2Disabled", o["inline"], count=1)
        r = parse_poe(o)
        self.assertEqual(r["poe_controller_status"], 1)
        self.assertEqual(r["poe_ports_status"], 1)
        self.assertGreaterEqual(r["ports_disabled_count"], 1)


class DerivedFailures(unittest.TestCase):
    """Failure cases derived (edited) from real captures: no real failed switch yet."""

    def test_bad_firmware(self):
        o = load("FS-124F")
        o["hardware"] = o["hardware"].replace("2.2.3", "15.15.15.15")
        r = parse_poe(o)
        self.assertEqual(r["poe_controller_status"], 0)
        self.assertIn("15.15.15.15", r["reason"])

    def test_zero_firmware(self):
        o = load("FS-124F")
        o["hardware"] = o["hardware"].replace("2.2.3", "0.0.0.0")
        self.assertEqual(parse_poe(o)["poe_controller_status"], 0)

    def test_no_poe_data_on_poe_model(self):
        r = parse_poe({"system": load("FS-124F")["system"]})
        self.assertEqual(r["poe_controller_status"], 0)

    def test_zero_budget(self):
        o = load("FS-124F")
        o["inline"] = o["inline"].replace("370.00W", "0.00W")
        self.assertEqual(parse_poe(o)["poe_controller_status"], 0)

    def test_error_column_counted(self):
        o = load("FS-124F")
        o["inline"] = o["inline"].replace(
            "port2       Enabled   Searching         0.00           0.00                   Low        0       ",
            "port2       Enabled   Searching         0.00           0.00                   Low        0       Short circuit")
        self.assertEqual(parse_poe(o)["poe_ports_fault"], 1)

    def test_non_poe_switch_is_ok(self):
        r = parse_poe({"system": "Version: FortiSwitch-124E v7.0.0,build0100"})
        self.assertEqual(r["poe_controller_status"], 1)
        self.assertFalse(r["poe_capable"])


class PluginTests(unittest.TestCase):
    class Fake(PoEControllerPlugin):
        def __init__(self, outputs):
            self.outputs, self.calls = outputs, 0

        def execute_ssh_with_secret_password(self, cmd, hostname, username, repo="local"):
            self.calls += 1
            return 0, self.outputs.get(cmd, ""), ""

    def test_get_data_returns_float(self):
        o = load("FS-124F")
        p = self.Fake({"get system status": o["system"], "get hardware status": o["hardware"],
                       "get switch poe inline": o["inline"]})
        args = (None, 1, "h", "snmp", None, [], {})
        self.assertEqual(p.get_data("poe_controller_status", *args), 1.0)
        self.assertEqual(p.get_data("poe_power_budget_w", *args), 370.0)

    def test_debug_codes(self):
        o = load("FS-124F")
        ok = self.Fake({"get system status": o["system"], "get hardware status": o["hardware"],
                        "get switch poe inline": o["inline"]})
        args = (None, 1, "h", "snmp", None, [], {})
        self.assertEqual(ok.get_data("poe_debug", *args), 1.0)
        self.assertEqual(self.Fake({}).get_data("poe_debug", *args), 4.0)

        class Boom(self.Fake):
            def execute_ssh_with_secret_password(self, *a, **k):
                raise RuntimeError("auth failed")
        self.assertEqual(Boom({}).get_data("poe_debug", *args), 25.0)

        class Weird(self.Fake):
            def execute_ssh_with_secret_password(self, *a, **k):
                raise RuntimeError("boom")
        self.assertEqual(Weird({}).get_data("poe_debug", *args), 2.0)

        class NoHelper(PoEControllerPlugin):
            def __init__(self):
                pass
        self.assertEqual(NoHelper().get_data("poe_debug", *args), 21.0)

    def test_error_codes(self):
        class AuthenticationException(Exception):
            pass
        self.assertEqual(error_code(AuthenticationException("bad")), 25)
        self.assertEqual(error_code(Exception("Permission denied (password)")), 25)
        self.assertEqual(error_code(TimeoutError("timed out")), 24)
        self.assertEqual(error_code(KeyError("admin")), 22)
        self.assertEqual(error_code(Exception("secret repo not found")), 22)
        self.assertEqual(error_code(ConnectionRefusedError("refused")), 26)
        self.assertEqual(error_code(Exception("SSHException: banner")), 27)
        self.assertEqual(error_code(RuntimeError("boom")), 2)

    def test_unreachable_returns_none(self):
        p = self.Fake({})
        self.assertIsNone(p.get_data("poe_controller_status", None, 1, "h", "snmp", None, [], {}))


if __name__ == "__main__":
    unittest.main()
