"""FortiMonitor OnSight custom metric plugin: FortiSwitch PoE controller health.

Single file on purpose: upload it as-is to /usr/share/onsight/custom-metrics/.
Collects CLI output over SSH and parses it with tolerant regexes so it works
across FortiSwitch models / FortiSwitchOS versions.

PENDING (see PENDING.md): confirm get_data() return format against
TemplatePlugin.py, SSH auth method, and parser against real device output.
"""
import re

try:  # Present on the OnSight; absent when running unit tests locally.
    from plugin_base import MetricPlugin as _Base  # PENDING: confirm real import from TemplatePlugin.py
except Exception:  # pragma: no cover
    _Base = object

COMMANDS = {
    "system": "get system status",
    "hardware": "get hardware status",
    "inline": "get switch poe inline",
    "status": "diagnose switch poe status",
}

# PoE controller firmware versions that Fortinet documents as "controller in error".
BAD_POE_FIRMWARE = {"0.0.0.0", "15.15.15.15"}
FAULT_WORDS = re.compile(r"fault|error|overload|over[- ]?current|short|denied|fail|invalid", re.I)


def _num(pattern, text):
    m = re.search(pattern, text, re.I)
    return float(m.group(1)) if m else None


def parse_poe(outputs):
    """outputs: dict with keys system/hardware/inline/status (missing or '' allowed).

    Returns a dict of metric values plus 'reason' (why status is 0, or '').
    """
    system = outputs.get("system") or ""
    hardware = outputs.get("hardware") or ""
    inline = outputs.get("inline") or ""
    status = outputs.get("status") or ""

    model = None
    m = re.search(r"Version:\s*(FortiSwitch\S*)", system, re.I) or re.search(
        r"Model name:\s*(\S+)", hardware, re.I)
    if m:
        model = m.group(1)

    m = re.search(r"poe\s+firmware\s+version\s*:?\s*([0-9][0-9.]*)", hardware, re.I)
    fw = m.group(1) if m else None

    budget = _num(r"power\s*budget\D{0,20}?([\d.]+)", inline)
    consumed = _num(r"power[\s-]*consum\w*\D{0,20}?([\d.]+)", inline)

    port_rows = [l for l in (inline + "\n" + status).splitlines()
                 if re.match(r"\s*(port|internal)\S*\s", l, re.I)]
    faults = sum(1 for l in port_rows if FAULT_WORDS.search(l))

    has_poe_data = bool(fw or budget is not None or port_rows)
    poe_capable = bool((model and re.search(r"poe", model, re.I)) or has_poe_data)

    reason = ""
    if not poe_capable:
        ok = 1  # nothing to monitor on a non-PoE switch
    elif fw in BAD_POE_FIRMWARE:
        ok, reason = 0, "PoE controller firmware %s (error state)" % fw
    elif not has_poe_data:
        ok, reason = 0, "no PoE data returned by switch"
    elif budget == 0:
        ok, reason = 0, "PoE power budget is 0"
    else:
        ok = 1

    util = round(consumed * 100.0 / budget, 1) if budget and consumed is not None else 0.0
    return {
        "poe_controller_status": ok,
        "poe_power_budget_w": budget or 0.0,
        "poe_power_consumed_w": consumed or 0.0,
        "poe_power_utilization_pct": util,
        "poe_ports_fault": faults,
        "poe_firmware_version": fw or "unknown",
        "model": model or "unknown",
        "poe_capable": poe_capable,
        "reason": reason,
    }


class PoEControllerPlugin(_Base):
    textkey = "com.fmon.fortiswitch.poe"  # PENDING: confirm org prefix

    METRICS = [
        ("poe_controller_status", "PoE controller status", "1 = OK, 0 = failed", None),
        ("poe_power_budget_w", "PoE power budget", "Total PoE budget", "W"),
        ("poe_power_consumed_w", "PoE power consumed", "PoE power in use", "W"),
        ("poe_power_utilization_pct", "PoE power utilization", "Consumed / budget", "%"),
        ("poe_ports_fault", "PoE ports in fault", "Ports reporting a PoE fault", None),
        ("poe_firmware_version", "PoE firmware version", "PoE controller firmware", None),
    ]

    def get_metadata(self):
        return [{"metric_textkey": k, "name": n, "description": d, "unit": u,
                 "resource_options": []} for k, n, d, u in self.METRICS]

    def get_data(self, textkey, option, instance_id, hostname, device_type,
                 device_sub_type, tags, attributes):
        # PENDING: auth. Using the OnSight secret store helper; username default is a placeholder.
        username = (attributes or {}).get("ssh_username", "admin")
        outputs = {}
        for key, cmd in COMMANDS.items():
            try:
                outputs[key] = self.execute_ssh_with_secret_password(cmd, hostname, username)
            except Exception:
                outputs[key] = ""
        result = parse_poe(outputs)
        # PENDING: confirm return format (single value vs. dict) from TemplatePlugin.py.
        return result.get(textkey)
