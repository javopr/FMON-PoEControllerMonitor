"""FortiMonitor OnSight custom metric plugin: FortiSwitch PoE controller health.

Single file on purpose: upload it as-is to /usr/share/onsight/custom-metrics/.
Collects CLI output over SSH and parses it with tolerant regexes so it works
across FortiSwitch models / FortiSwitchOS versions.

get_data() must return a float (or None when no value is available), so only
numeric metrics are exposed. SSH helpers return (return_code, stdout, stderr).
"""
import re

import json

try:  # Present on the OnSight; absent when running unit tests locally.
    from CustomMetricPlugin import CustomMetricPlugin as _Base
except Exception:  # pragma: no cover
    _Base = object

# SSH user used on the switches. Override per instance with the "ssh_username" attribute,
# or change it in a local deploy copy (see README, "Deploy").
DEFAULT_SSH_USERNAME = "admin"
# OnSight secret repository searched by execute_ssh_with_secret_password ("local" = default store).
SECRET_REPO = "local"

COMMANDS = {
    "system": "get system status",
    "hardware": "get hardware status",
    "inline": "get switch poe inline",
}

# PoE controller firmware versions that Fortinet documents as "controller in error".
BAD_POE_FIRMWARE = {"0.0.0.0", "15.15.15.15"}
FAULT_WORDS = re.compile(r"fault|error|overload|over[- ]?current|short|denied|fail|invalid", re.I)


def _num(pattern, text):
    m = re.search(pattern, text, re.I)
    return float(m.group(1)) if m else None


def _parse_port_table(text):
    """Parse the 'get switch poe inline' table (Interface Status State ... Error).

    Columns are separated by 2+ spaces; the Error column may be empty.
    """
    rows = []
    for line in text.splitlines():
        cols = re.split(r"\s{2,}", line.strip())
        if len(cols) >= 7 and re.match(r"(port|internal)\S*$", cols[0], re.I):
            rows.append({"port": cols[0], "status": cols[1], "state": cols[2],
                         "error": cols[7] if len(cols) > 7 else ""})
    return rows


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

    ports = _parse_port_table(inline)
    disabled = sum(1 for p in ports if p["status"].lower() == "disabled")
    faults = sum(1 for p in ports if p["error"] or FAULT_WORDS.search(p["state"]) or FAULT_WORDS.search(p["status"]))

    m = re.search(r"PSE\s+Controller\s*:\s*([^\r\n]+)", hardware, re.I)
    pse_raw = m.group(1).strip() if m else None
    pse = pse_raw.split()[0] if pse_raw else None
    # Failed controller shows an unidentified chip, e.g. "BCM59XXX (0xff)".
    pse_failed = bool(pse_raw and re.search(r"XXX|\(0xff\)", pse_raw, re.I))

    has_poe_data = bool(fw or budget is not None or ports)
    poe_capable = bool((model and re.search(r"poe", model, re.I)) or has_poe_data)

    reason = ""
    if not poe_capable:
        ok = 1  # nothing to monitor on a non-PoE switch
    elif pse_failed:
        ok, reason = 0, "PSE controller not identified: %s" % pse_raw
    elif fw in BAD_POE_FIRMWARE:
        ok, reason = 0, "PoE controller firmware %s (error state)" % fw
    elif not has_poe_data:
        ok, reason = 0, "no PoE data returned by switch"
    elif ports and disabled == len(ports):
        ok, reason = 0, "all %d PoE ports are Disabled" % len(ports)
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
        "poe_pse_controller": pse or "unknown",
        "poe_ports_total": len(ports),
        "poe_ports_status": 0 if (poe_capable and (not ports or disabled == len(ports))) else 1,
        "ports_disabled_count": disabled,
        "model": model or "unknown",
        "poe_capable": poe_capable,
        "reason": reason,
    }


def error_code(exc):
    """Map an SSH helper exception to a diagnostic code for the poe_debug metric."""
    text = ("%s %s" % (type(exc).__name__, exc)).lower()
    if "auth" in text or "permission denied" in text or "password" in text:
        return 25  # authentication failed / password problem
    if "timeout" in text or "timed out" in text:
        return 24  # timeout
    if isinstance(exc, KeyError) or "secret" in text or "not found" in text or "no such" in text:
        return 22  # secret / repo / key not found
    if "refused" in text or "unreachable" in text or "no route" in text or isinstance(exc, OSError):
        return 26  # network: refused / unreachable
    if "ssh" in text:
        return 27  # other SSH error
    return 2  # unclassified error


class PoEControllerPlugin(_Base):
    textkey = "FortiSwitch-PSE_Controller"  # PENDING: confirm org prefix

    METRICS = [
        ("poe_controller_status", "PoE controller status", "1 = OK, 0 = failed", None),
        ("poe_power_budget_w", "PoE power budget", "Total PoE budget", "W"),
        ("poe_power_consumed_w", "PoE power consumed", "PoE power in use", "W"),
        ("poe_power_utilization_pct", "PoE power utilization", "Consumed / budget", "%"),
        ("poe_ports_status", "PoE ports status", "1 = OK, 0 = all PoE ports Disabled (or no port data on a PoE switch)", None),
        ("poe_debug", "PoE debug stage", "Diagnostic: 1 ok, 2 unclassified error, 3 non-zero exit, 4 empty output, 21 helper missing, 22 secret not found, 24 timeout, 25 auth failed, 26 network, 27 other SSH", None),
        ("poe_ports_fault", "PoE ports in fault", "Ports reporting a PoE fault", None),
    ]

    def get_metadata(self):
        return [{"metric_textkey": k, "name": n, "description": d, "unit": u,
                 "resource_options": []} for k, n, d, u in self.METRICS]

    CACHE_TTL = 30  # seconds; get_data() is called once per metric, share one SSH round-trip

    def _collect(self, hostname, username):
        """Run the commands; return {"debug": <stage code>, "result": parsed dict or None}."""
        outputs, any_ok, raised, bad_rc = {}, False, 0, False
        for key, cmd in COMMANDS.items():
            try:
                rc, out, _err = self.execute_ssh_with_secret_password(cmd, hostname, username, SECRET_REPO)
                outputs[key] = out or ""
                if rc == 0 and out:
                    any_ok = True
                elif rc != 0:
                    bad_rc = True
            except AttributeError:
                outputs[key], raised = "", 21
            except Exception as exc:
                outputs[key], raised = "", (raised or error_code(exc))
        if any_ok:
            stage = 1
        elif raised:
            stage = raised
        else:
            stage = 3 if bad_rc else 4
        return {"debug": stage, "result": parse_poe(outputs) if any_ok else None}

    def get_data(self, textkey, option, instance_id, hostname, device_type,
                 device_sub_type, tags, attributes):
        username = (attributes or {}).get("ssh_username", DEFAULT_SSH_USERNAME)
        key = "poe:%s" % hostname
        data = None
        if hasattr(self, "get_cache"):
            cached = self.get_cache(key)
            data = json.loads(cached) if cached else None
        if data is None:
            data = self._collect(hostname, username)
            if hasattr(self, "set_cache"):
                self.set_cache(key, json.dumps(data), ttl=self.CACHE_TTL)
        if textkey == "poe_debug":
            return float(data["debug"])
        result = data["result"]
        if result is None:
            return None  # switch unreachable: no data, not a PoE failure
        value = result.get(textkey)
        return float(value) if isinstance(value, (int, float)) else None
