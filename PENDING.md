# Pending

- [x] `get_data()` contract taken from Fortinet docs (float or None; `from CustomMetricPlugin import CustomMetricPlugin`; SSH helper returns `(rc, stdout, stderr)`). Not yet verified on a real OnSight.
- [ ] Test the plugin on the OnSight 100F (upload via Create Custom Plugins).
- [ ] SSH authentication method (secret password vs. key) and username source.
- [x] Real samples (5 healthy models, FortiSwitchOS 7.6.6) in `tests/samples/`; parser adjusted.
- [x] Real failure signature received: `PSE Controller: BCM59XXX (0xff)` (firmware looked normal). Also: failed switch shows every port `Disabled` in `get switch poe inline` (implemented; false alarm if an admin disables PoE everywhere). Still missing: a full real capture of a failed switch.
- [ ] Decide whether to use `diagnose switch poe status <port>` (needs a port name; not used today).
- [ ] Plugin definition file (XML/JSON) once the expected format is confirmed.
- [ ] Confirm `textkey` organization prefix.
