# Pending / status

## Where we are (2026-12-10)
- Plugin `plugins/PoEControllerPlugin.py` is done and tested locally (15 tests, real captures from 5 FortiSwitch models, FortiSwitchOS 7.6.6).
- Plugin is uploaded to the OnSight 100F and recognized by FortiMonitor as `FortiSwitch-PSE_Controller`; template `ACSW_v5` has `PoE debug stage` (every 2 min) and is applied to `019-SWCME-01` (10.31.19.15).
- `poe_debug` returns **2.0** on that switch: the SSH helper raises an error, because the OnSight has **no SSH credential** for the switches. Everything else (parsing, metrics, template) is waiting on this.
- The switches' SSH user is `admin` (FortiGates use a different user).

## Next steps
- [ ] **SSH authentication (blocking).** Chosen direction: SSH key.
  - [x] Private + public key uploaded to OnSight *Custom Extensions → SSH Keys* (by the user).
  - [ ] Load the public key on a test switch (FortiSwitchOS CLI, run on the switch):
        `config system admin` / `edit "admin"` / `set ssh-public-key1 "ssh-rsa AAAA..."` / `next` / `end`
        (no native FortiManager method without a custom command was found; prefer a dedicated read-only user; check `set accprofile ?`).
  - [ ] Switch the plugin from `execute_ssh_with_secret_password` to `execute_ssh(cmd, hostname, username, private_key_file)` using the uploaded key file name (**need the exact file name** from the user).
  - [ ] Re-upload `dist/PoEControllerPlugin.py`, wait ~10 min and read `poe_debug` (1 = OK; 22 secret not found, 24 timeout, 25 auth, 26 network, 27 other SSH).
  - Fallbacks if keys do not work: password in the OnSight secret store (docs only describe CLI `onsight set-secret`, not available on the 100F CLI), ask Fortinet support how a custom metric authenticates over SSH on the 100F, or SNMP (loses the `PSE Controller: BCM59XXX (0xff)` signal).
- [ ] Verify `poe_controller_status` = 1 on a healthy switch, then add `poe_ports_status` and the numeric metrics to the template with alerts.
- [ ] Remove the temporary `poe_debug` metric from the template once SSH works (or keep it, it is cheap).
- [ ] Clean up old metrics left on `019-SWCME-01` (`PSE-Controller`, `PSE-Ports`: removing a template preserves metrics).
- [ ] Capture a full real failed switch (`get hardware status` + `get switch poe inline`) to validate failure detection; current failure tests are derived from real captures plus two real signatures (`PSE Controller: BCM59XXX (0xff)`, all ports `Disabled`).
- [ ] Plugin definition file (XML/JSON) only if the 100F needs one (the Python plugin upload worked without it).
- [ ] Decide the `textkey` naming (currently `FortiSwitch-PSE_Controller`, docs suggest `com.org.app` form; the old `com.fmon.fortiswitch.poe` still shows as a stale entry in *Add Monitoring*).

## Things to know
- `dist/` is git-ignored: build it with `python build_deploy.py admin <secret_repo>`; the repo keeps the placeholder `SECRET_REPO = "local"`.
- Known false alarm: an admin disabling PoE on every port makes both status metrics 0.
- `get onsight logs` on the OnSight CLI **uploads** the logs (~157 MB) to the vendor cloud; it does not print them. Do not use it to read logs.
- The OnSight 100F CLI is restricted (no file access); plugins/secrets are managed from its web console (*Custom Extensions*).
- Docs gaps: the exact local secrets format for the 100F and any GUI procedure for it are not in the public docs.
