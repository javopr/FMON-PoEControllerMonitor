# Pending

- [x] `get_data()` contract taken from Fortinet docs (float or None; `from CustomMetricPlugin import CustomMetricPlugin`; SSH helper returns `(rc, stdout, stderr)`). Not yet verified on a real OnSight.
- [ ] Test the plugin on the OnSight 100F (upload via Create Custom Plugins).
- [ ] SSH authentication method (secret password vs. key) and username source.
- [x] Real samples (5 healthy models, FortiSwitchOS 7.6.6) in `tests/samples/`; parser adjusted.
- [ ] Capture a real *failed* PoE controller / port fault to validate failure detection (current failure tests are derived from real captures).
- [ ] Decide whether to use `diagnose switch poe status <port>` (needs a port name; not used today).
- [ ] Plugin definition file (XML/JSON) once the expected format is confirmed.
- [ ] Confirm `textkey` organization prefix.
