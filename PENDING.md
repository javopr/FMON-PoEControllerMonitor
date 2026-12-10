# Pending

- [ ] Confirm `get_data()` return format and base-class import from OnSight `TemplatePlugin.py`.
- [ ] SSH authentication method (secret password vs. key) and username source.
- [x] Real samples (5 healthy models, FortiSwitchOS 7.6.6) in `tests/samples/`; parser adjusted.
- [ ] Capture a real *failed* PoE controller / port fault to validate failure detection (current failure tests are derived from real captures).
- [ ] Decide whether to use `diagnose switch poe status <port>` (needs a port name; not used today).
- [ ] Plugin definition file (XML/JSON) once the expected format is confirmed.
- [ ] Confirm `textkey` organization prefix.
