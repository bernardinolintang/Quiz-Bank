import importlib.util, pathlib, traceback, sys

app_path = pathlib.Path(__file__).resolve().parents[1] / "app.py"
spec = importlib.util.spec_from_file_location("app", str(app_path))
mod = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(mod)
except Exception:
    traceback.print_exc()
    sys.exit(1)

app = getattr(mod, "app", None)
if app is None:
    print("ERROR: app object not found in app.py")
    sys.exit(1)

print("Imported app OK. URL rules:")
for r in sorted(app.url_map.iter_rules(), key=lambda x: (str(x.rule), sorted(x.methods))):
    print(f"{r.rule}  methods={sorted(r.methods)}  endpoint={r.endpoint}")
print("\nRegistered blueprints:")
print(sorted(app.blueprints.keys()))