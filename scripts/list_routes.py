import importlib.util
import sys
import pathlib
import traceback

# load app.py directly by path so "from app import app" errors don't occur
app_path = pathlib.Path(__file__).resolve().parents[1] / "app.py"
spec = importlib.util.spec_from_file_location("app", str(app_path))
app_mod = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(app_mod)
except Exception:
    traceback.print_exc()
    sys.exit(1)

app = getattr(app_mod, "app", None)
if app is None:
    print("app object not found in app.py")
    sys.exit(1)

rules = []
for r in sorted(app.url_map.iter_rules(), key=lambda x: (str(x.rule), sorted(x.methods))):
    rules.append(f"{r.rule}  methods={sorted(r.methods)}  endpoint={r.endpoint}")
print("\n".join(rules))