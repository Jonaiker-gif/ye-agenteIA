"""Check publishable files against this machine's private credentials without printing them."""
import json
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from dotenv import dotenv_values

root = Path(__file__).resolve().parents[1]
values = dotenv_values(root / ".env")
secrets = [values.get("GOOGLE_API_KEY")]
for name in ("DATABASE_URL", "INGEST_DATABASE_URL"):
    value = values.get(name)
    if value:
        secrets.extend([value, urlparse(value).password])
for path in (root / "output/private").glob("*.json"):
    data = json.loads(path.read_text(encoding="utf-8"))
    entries = data if isinstance(data, list) else [data]
    secrets.extend(d.get("password") for d in entries if isinstance(d, dict))
secrets = [value.encode() for value in secrets if value and len(value) >= 12]
files = subprocess.check_output(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root).split(b"\0")
bad = []
for name in files:
    if not name:
        continue
    path = root / name.decode("utf-8")
    if path.is_file() and any(value in path.read_bytes() for value in secrets):
        bad.append(path.relative_to(root).as_posix())
if bad:
    raise SystemExit("Credenciales detectadas en: " + ", ".join(sorted(set(bad))))
print("OK: archivos publicables sin coincidencias con las credenciales privadas locales.")
