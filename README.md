# FMON-PoEControllerMonitor

FortiMonitor **OnSight custom metric plugin** (Python) that checks whether the PoE controller of a FortiSwitch is working. It connects over SSH, runs read-only CLI commands and parses them in a model/version-tolerant way.

> Status: scaffold. See [PENDING.md](PENDING.md).

FortiMonitor metrics must be numeric, so firmware version and PSE chip are parsed (used for the status decision) but not exposed as metrics.


## Commands collected
`get system status`, `get hardware status`, `get switch poe inline`

## Metrics
| Metric | Type | Meaning |
|---|---|---|
| `poe_controller_status` | 1 / 0 | 1 = OK, 0 = not OK |
| `poe_ports_status` | 1 / 0 | 1 = OK, 0 = not OK |
| `poe_power_budget_w` | number (W) | Total PoE power budget |
| `poe_power_consumed_w` | number (W) | PoE power in use |
| `poe_power_utilization_pct` | number (%) | Consumed / budget |
| `poe_ports_fault` | number (count) | Ports with text in the `Error` column |

Validated on FortiSwitch 110G, 124F, 148F, 424E and 448E (FortiSwitchOS 7.6.6).

## Output values
A metric value is always a number or **no data** (never text). **No data** means the OnSight could not collect (SSH failed / commands returned nothing); it is not a PoE failure.

### `poe_controller_status`
| Value | Meaning | When |
|---|---|---|
| **1** | OK | No failure signal. Also 1 on a switch without PoE (nothing to monitor). |
| **0** | Not OK | Any of, checked in this order: |
| | | 1. PSE controller not identified, e.g. `PSE Controller: BCM59XXX (0xff)` (the PoE firmware version can still look normal) |
| | | 2. PoE firmware `0.0.0.0` or `15.15.15.15` (controller error state per Fortinet) |
| | | 3. PoE-capable switch returns no PoE data |
| | | 4. All ports `Disabled` in `get switch poe inline` |
| | | 5. Power budget is 0 |
| no data | Not measured | SSH failed or no command output |

### `poe_ports_status`
| Value | Meaning | When |
|---|---|---|
| **1** | OK | At least one port is not `Disabled` (some ports disabled is normal: e.g. 7 of 10 disabled on a 110G still gives 1). Also 1 on a switch without PoE. |
| **0** | Not OK | **All** ports are `Disabled`, or a PoE-capable switch returns no port table |
| no data | Not measured | SSH failed or no command output |

Healthy switch: both = 1. Controller failure like the captured example (every port `Disabled`): both = 0.

Known false alarm: if an administrator disables PoE on every port on purpose, both metrics go to 0.

### Numeric metrics
`poe_power_budget_w`, `poe_power_consumed_w`, `poe_power_utilization_pct` and `poe_ports_fault` return the number as reported (0 or more), or no data.

### `poe_debug` (temporary diagnostic)
| Code | Meaning |
|---|---|
| 1 | SSH worked and returned data |
| 2 | SSH helper raised an unclassified error |
| 3 | Command exit code was not 0 |
| 4 | Command succeeded but returned nothing |
| 21 | `execute_ssh_with_secret_password` does not exist on this OnSight |
| 22 | Secret / repository / key not found |
| 24 | Timeout |
| 25 | Authentication failed (user or password) |
| 26 | Network error (refused / unreachable) |
| 27 | Other SSH error |

## Plugin identifier
The plugin `textkey` is set in `plugins/PoEControllerPlugin.py` (class attribute `textkey`). It is shown in FortiMonitor as the application name in *Add Monitoring*. Changing it, or any `metric_textkey`, makes FortiMonitor treat it as a new plugin/metric: re-upload the `.py` and re-add it to templates.

## Install (OnSight)
1. Upgrade the vCollector (`onsight check-upgrade` as root), or on the 100F upload via *Create Custom Plugins*.
2. Copy `plugins/PoEControllerPlugin.py` to `/usr/share/onsight/custom-metrics/`.
3. Configure SSH credentials in the OnSight secret store / `ssh-keys` directory.
4. Assign the metrics to the FortiSwitch instance and set thresholds in FortiMonitor.

## Deploy
The repo keeps a placeholder SSH user (`DEFAULT_SSH_USERNAME`). `python build_deploy.py <ssh_user>` writes `dist/PoEControllerPlugin.py` (git-ignored) with your real user; upload that file to the OnSight. `execute_ssh_with_secret_password` needs a stored secret for that user and each switch hostname in the OnSight *Secrets*.

## Tests
`python -m unittest discover tests`

## References
- [FortiSwitch PoE troubleshooting](https://community.fortinet.com/fortiswitch-36/troubleshooting-tip-poe-issues-136164)
- [OnSight custom plugins](https://docs.fortinet.com/document/fortimonitor/26.4.0/user-guide/529408/onsight-custom-plugins)
- [100F: create custom plugins](https://docs.fortinet.com/document/fortimonitor/7.2.11/fortimonitor-100f-administration-guide/338836/create-custom-plugins)
