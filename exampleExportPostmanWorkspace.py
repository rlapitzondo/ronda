import getpass
import json
import os
import re
import time
from pathlib import Path

import requests


API_BASE = "https://api.getpostman.com"
TIMEOUT_SECONDS = 30
PAGE_SIZE = 100

# The API key is read without echoing it to the terminal. The workspace ID is
# not secret and can be entered normally.
API_KEY = getpass.getpass("Postman API key (input hidden): ").strip()
if not API_KEY:
    raise SystemExit("An API key is required.")

WORKSPACE_ID = input("Postman workspace ID: ").strip()
if not WORKSPACE_ID:
    raise SystemExit("A workspace ID is required.")

# Keep exports outside the source repository by default. This can be changed
# with POSTMAN_EXPORT_DIR, for example to an encrypted or otherwise protected folder.
OUTPUT_DIR = Path(
    os.environ.get("POSTMAN_EXPORT_DIR", str(Path.home() / "PostmanExport"))
).expanduser()
COLLECTIONS_DIR = OUTPUT_DIR / "collections"
ENVIRONMENTS_DIR = OUTPUT_DIR / "environments"
COLLECTIONS_DIR.mkdir(parents=True, exist_ok=True)
ENVIRONMENTS_DIR.mkdir(parents=True, exist_ok=True)

headers = {"X-Api-Key": API_KEY}


def safe_filename(name):
    return re.sub(r"[^\w\-_\. ]", "_", name)


# ─────────────────────────────────────────────
# 1. EXPORT ALL COLLECTIONS IN THE WORKSPACE
# ─────────────────────────────────────────────
print("=" * 50)
print("EXPORTING COLLECTIONS")
print("=" * 50)

collections = []
offset = 0
while True:
    response = requests.get(
        f"{API_BASE}/collections",
        params={"workspace": WORKSPACE_ID, "limit": PAGE_SIZE, "offset": offset},
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    page = response.json().get("collections", [])
    collections.extend(page)
    if len(page) < PAGE_SIZE:
        break
    offset += len(page)
    time.sleep(1.1)

print(f"Found {len(collections)} collections.\n")

col_ok, col_fail = 0, 0
for i, col in enumerate(collections, 1):
    print(f"[{i}/{len(collections)}] {col['name']}")
    response = requests.get(
        f"{API_BASE}/collections/{col['uid']}",
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 200:
        filepath = COLLECTIONS_DIR / f"{safe_filename(col['name'])}.json"
        with filepath.open("w", encoding="utf-8") as file:
            json.dump(response.json(), file, indent=2, ensure_ascii=False)
        col_ok += 1
        print("  ✓ Saved")
    else:
        col_fail += 1
        print(f"  ✗ FAILED (HTTP {response.status_code})")
    time.sleep(0.3)

# ─────────────────────────────────────────────
# 2. EXPORT ALL ENVIRONMENTS IN THE WORKSPACE
# ─────────────────────────────────────────────
print("\n" + "=" * 50)
print("EXPORTING ENVIRONMENTS")
print("=" * 50)

response = requests.get(
    f"{API_BASE}/environments",
    params={"workspace": WORKSPACE_ID},
    headers=headers,
    timeout=TIMEOUT_SECONDS,
)
response.raise_for_status()
environments = response.json().get("environments", [])
print(f"Found {len(environments)} environments.\n")

env_ok, env_fail = 0, 0
for i, env in enumerate(environments, 1):
    print(f"[{i}/{len(environments)}] {env['name']}")
    response = requests.get(
        f"{API_BASE}/environments/{env['uid']}",
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 200:
        filepath = ENVIRONMENTS_DIR / f"{safe_filename(env['name'])}.json"
        with filepath.open("w", encoding="utf-8") as file:
            json.dump(response.json(), file, indent=2, ensure_ascii=False)
        env_ok += 1
        print("  ✓ Saved")
    else:
        env_fail += 1
        print(f"  ✗ FAILED (HTTP {response.status_code})")
    time.sleep(0.3)

# ─────────────────────────────────────────────
# 3. EXPORT WORKSPACE GLOBAL VARIABLES
# ─────────────────────────────────────────────
print("\n" + "=" * 50)
print("EXPORTING GLOBAL VARIABLES")
print("=" * 50)

response = requests.get(
    f"{API_BASE}/workspaces/{WORKSPACE_ID}/global-variables",
    headers=headers,
    timeout=TIMEOUT_SECONDS,
)
globals_ok = response.status_code == 200
if globals_ok:
    filepath = OUTPUT_DIR / "globals.json"
    with filepath.open("w", encoding="utf-8") as file:
        json.dump(response.json(), file, indent=2, ensure_ascii=False)
    print(f"✓ Globals saved to {filepath}")
else:
    print(f"✗ Could not export globals (HTTP {response.status_code})")

# ─────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────
print("\n" + "=" * 50)
print("EXPORT SUMMARY")
print("=" * 50)
print(f"Collections : {col_ok} exported, {col_fail} failed")
print(f"Environments: {env_ok} exported, {env_fail} failed")
print(f"Globals     : {'exported' if globals_ok else 'failed'}")
print(f"\nAll output is under: {OUTPUT_DIR}")
print(f"  {COLLECTIONS_DIR}/   ← collection JSON files")
print(f"  {ENVIRONMENTS_DIR}/  ← environment JSON files")
print(f"  {OUTPUT_DIR / 'globals.json'}")
