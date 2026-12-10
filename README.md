# FMON-PoEControllerMonitor

FortiMonitor **OnSight custom metric plugin** (Python) that checks whether the PoE controller of a FortiSwitch is working. It connects over SSH, runs read-only CLI commands and parses them in a model/version-tolerant way.

> Status: scaffold. See [PENDING.md](PENDING.md).

FortiMonitor metrics must be numeric, so firmware version and PSE chip are parsed (used for the status decision) but not exposed as metrics.

## Commands collected
`get system status`, `get hardware status`, `get switch poe inline`

## Metrics
| Metric | Meaning |
|---|---|
| `poe_controller_status` | 1 = OK, 0 = failed (the only values it returns) |
| `poe_power_budget_w` / `poe_power_consumed_w` / `poe_power_utilization_pct` | Power figures |
| `poe_ports_fault` | Ports reporting a fault |
| `poe_ports_status` | 1 = OK, 0 = all PoE ports `Disabled` |

Validated on FortiSwitch 110G, 124F, 148F, 424E and 448E (FortiSwitchOS 7.6.6). Status is 0 when all PoE ports are `Disabled` (known failure signature; also exposed as `poe_ports_status` = 0), when the PSE controller is not identified (e.g. `PSE Controller: BCM59XXX (0xff)`), when the PoE firmware is `0.0.0.0` or `15.15.15.15` (controller error state per Fortinet), when a PoE model returns no PoE data, or when the budget is 0. Ports with text in the `Error` column of `get switch poe inline` count as faults. Non-PoE switches report 1.

## Install (OnSight)
1. Upgrade the vCollector (`onsight check-upgrade` as root), or on the 100F upload via *Create Custom Plugins*.
2. Copy `plugins/PoEControllerPlugin.py` to `/usr/share/onsight/custom-metrics/`.
3. Configure SSH credentials in the OnSight secret store / `ssh-keys` directory.
4. Assign the metrics to the FortiSwitch instance and set thresholds in FortiMonitor.

## Tests
`python -m unittest discover tests`

## References
- [FortiSwitch PoE troubleshooting](https://community.fortinet.com/fortiswitch-36/troubleshooting-tip-poe-issues-136164)
- [OnSight custom plugins](https://docs.fortinet.com/document/fortimonitor/26.4.0/user-guide/529408/onsight-custom-plugins)
- [100F: create custom plugins](https://docs.fortinet.com/document/fortimonitor/7.2.11/fortimonitor-100f-administration-guide/338836/create-custom-plugins)
