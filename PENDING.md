# Pending

- [ ] Confirm `get_data()` return format and base-class import from OnSight `TemplatePlugin.py`.
- [ ] SSH authentication method (secret password vs. key) and username source.
- [ ] Replace synthetic samples in `tests/samples/` with real output (healthy + failed switch):
      `get system status`, `get hardware status`, `get switch poe inline`, `diagnose switch poe status`.
- [ ] Harden the parser against the real `get switch poe inline` format.
- [ ] Plugin definition file (XML/JSON) once the expected format is confirmed.
- [ ] Confirm `textkey` organization prefix.
