import getpass
import json
import os
import re
import time
import uuid
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

import requests


API_BASE = "https://api.getpostman.com"
TIMEOUT_SECONDS = 30
PAGE_SIZE = 100
RONDA_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE", "CONNECT"}

# The API key is read without echoing it to the terminal. The workspace ID is
# not secret and can be entered normally. The key is never printed or exported.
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


def new_id():
    return str(uuid.uuid4())


def as_text(value):
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def unwrap_collection(payload):
    """Postman GET /collections/:id returns {"collection": {...}}."""
    if not isinstance(payload, dict):
        raise ValueError("Collection response is not a JSON object.")
    collection = payload.get("collection", payload)
    if not isinstance(collection, dict) or not isinstance(collection.get("item", []), list):
        raise ValueError("Collection response does not contain a Postman item list.")
    return collection


def values_to_ronda_map(payload, wrapper_key=None):
    """Convert Postman's values list to Ronda's simple name/value object."""
    if not isinstance(payload, dict):
        return {}
    source = payload.get(wrapper_key, payload) if wrapper_key else payload
    if not isinstance(source, dict):
        return {}
    entries = source.get("values", source.get("variable", []))
    if isinstance(entries, dict):
        return {str(key): as_text(value) for key, value in entries.items()}
    result = {}
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict) or not entry.get("key") or entry.get("enabled") is False:
            continue
        result[str(entry["key"])] = as_text(entry.get("value"))
    return result


def ronda_url(raw):
    raw = as_text(raw) or "/"
    if re.match(r"^(https?://|\{\{[^}]+\}\})", raw, flags=re.IGNORECASE):
        return raw
    return "{{baseUrl}}" + (raw if raw.startswith("/") else "/" + raw)


def auth_values(auth):
    if not isinstance(auth, dict):
        return {}
    entries = auth.get(auth.get("type", ""), [])
    if not isinstance(entries, list):
        return {}
    return {entry.get("key"): entry.get("value") for entry in entries if isinstance(entry, dict)}


def apply_postman_auth(request, auth):
    if not isinstance(auth, dict) or not auth.get("type") or auth.get("type") in ("inherit", "noauth"):
        return
    values = auth_values(auth)
    kind = auth["type"]
    if kind == "bearer":
        request["authType"] = "Bearer"
        request["authToken"] = as_text(values.get("token"))
    elif kind == "basic":
        request["authType"] = "Basic"
        request["authUsername"] = as_text(values.get("username"))
        request["authPassword"] = as_text(values.get("password"))
    elif kind == "apikey":
        request["authType"] = "API Key"
        request["authKey"] = as_text(values.get("key")) or "X-API-Key"
        request["authToken"] = as_text(values.get("value"))
        request["authWhere"] = as_text(values.get("in")) or "header"


def script_text(events, listen):
    for event in events if isinstance(events, list) else []:
        if not isinstance(event, dict) or event.get("listen") != listen:
            continue
        code = event.get("script", {}).get("exec", [])
        if isinstance(code, list):
            return "\n".join(as_text(line) for line in code)
        return as_text(code)
    return ""


def convert_postman_request(item, collection_auth, folder_path, inherited_auth=None):
    spec = item.get("request")
    if isinstance(spec, str):
        spec = {"url": spec}
    if not isinstance(spec, dict):
        return None, False

    url_spec = spec.get("url")
    raw = url_spec if isinstance(url_spec, str) else (url_spec or {}).get("raw", "")
    path = as_text(raw) or "/"
    parsed = None
    try:
        parsed = urlsplit(path.replace("{{", "https://ronda.invalid/{{"))
    except ValueError:
        pass

    query = (url_spec or {}).get("query", []) if isinstance(url_spec, dict) else []
    params = [
        {"key": as_text(entry.get("key")), "value": as_text(entry.get("value")), "description": "", "enabled": not entry.get("disabled", False)}
        for entry in query if isinstance(entry, dict)
    ] if isinstance(query, list) else []
    if not params and parsed and parsed.query:
        params = [
            {"key": key, "value": value, "description": "", "enabled": True}
            for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        ]

    postman_method = as_text(spec.get("method")).upper() or "GET"
    supported = postman_method in RONDA_METHODS
    method = postman_method if supported else "GET"
    item_name = as_text(item.get("name")) or "Request"
    name = f"{folder_path} / {item_name}" if folder_path else item_name
    if not supported:
        name += f" (método Postman original: {postman_method})"

    request = {
        "id": new_id(),
        "method": method,
        "name": name,
        "url": ronda_url(path),
        "params": params,
        "headers": [
            {"key": as_text(header.get("key")), "value": as_text(header.get("value")), "enabled": not header.get("disabled", False)}
            for header in spec.get("header", []) if isinstance(header, dict) and header.get("key")
        ],
        "body": "",
        "bodyMode": "raw",
        "bodyRawType": "JSON",
        "formData": [],
        "urlencodedFields": [],
        "graphqlQuery": "",
        "graphqlVariables": "{}",
        "authType": "None",
        "authToken": "",
        "authUsername": "",
        "authPassword": "",
        "authKey": "X-API-Key",
        "authWhere": "header",
        "timeout": 30000,
        "strategy": "page / limit",
        "page": 1,
        "preScript": "",
        "postScript": "",
        "scriptsEnabled": False,
    }
    if not request["headers"]:
        request["headers"] = [{"key": "Accept", "value": "application/json", "enabled": True}]

    request_auth = spec.get("auth")
    if not isinstance(request_auth, dict) or not request_auth.get("type") or request_auth.get("type") == "inherit":
        request_auth = inherited_auth if inherited_auth is not None else collection_auth
    apply_postman_auth(request, request_auth)

    events = item.get("event") or spec.get("event") or []
    request["preScript"] = script_text(events, "prerequest")
    request["postScript"] = script_text(events, "test")

    body = spec.get("body") or {}
    mode = body.get("mode")
    if mode == "raw":
        request["bodyMode"] = "raw"
        request["body"] = as_text(body.get("raw"))
        language = ((body.get("options") or {}).get("raw") or {}).get("language")
        request["bodyRawType"] = {"json": "JSON", "text": "Texto", "javascript": "JavaScript", "html": "HTML", "xml": "XML"}.get(language, "JSON")
    elif mode == "urlencoded":
        request["bodyMode"] = "urlencoded"
        request["urlencodedFields"] = [
            {"key": as_text(field.get("key")), "value": as_text(field.get("value")), "kind": "text", "enabled": not field.get("disabled", False)}
            for field in body.get("urlencoded", []) if isinstance(field, dict)
        ]
    elif mode == "formdata":
        request["bodyMode"] = "form-data"
        for field in body.get("formdata", []):
            if not isinstance(field, dict):
                continue
            source = field.get("src")
            if isinstance(source, list):
                filename = Path(as_text(source[0])).name if source else ""
            else:
                filename = Path(as_text(source)).name if source else ""
            request["formData"].append({
                "key": as_text(field.get("key")),
                "value": as_text(field.get("value")),
                "kind": "file" if field.get("type") == "file" else "text",
                "fileName": filename,
                "enabled": not field.get("disabled", False),
            })
    elif mode == "file":
        request["bodyMode"] = "binary"
        file_spec = body.get("file")
        source = file_spec.get("src") if isinstance(file_spec, dict) else file_spec
        request["binaryName"] = Path(as_text(source)).name if source else ""
    elif mode == "graphql":
        graphql = body.get("graphql") or {}
        request["bodyMode"] = "graphql"
        request["graphqlQuery"] = as_text(graphql.get("query"))
        variables = graphql.get("variables")
        request["graphqlVariables"] = variables if isinstance(variables, str) else json.dumps(variables or {}, ensure_ascii=False)
    return request, not supported


def convert_postman_collection(payload, fallback_name):
    source = unwrap_collection(payload)
    info = source.get("info") or {}
    collection = {
        "id": new_id(),
        "name": as_text(info.get("name")) or fallback_name,
        "open": True,
        "variables": values_to_ronda_map({"variable": source.get("variable", [])}),
        "requests": [],
    }
    unsupported_methods = 0
    collection_auth = source.get("auth")

    def visit(items, folder_path="", inherited_auth=None):
        nonlocal unsupported_methods
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("item"), list):
                folder_name = as_text(item.get("name"))
                nested_path = f"{folder_path} / {folder_name}" if folder_path and folder_name else (folder_name or folder_path)
                folder_auth = item.get("auth") if isinstance(item.get("auth"), dict) else inherited_auth
                visit(item["item"], nested_path, folder_auth)
                continue
            request, unsupported = convert_postman_request(item, collection_auth, folder_path, inherited_auth)
            if request:
                collection["requests"].append(request)
                unsupported_methods += int(unsupported)

    visit(source.get("item", []), inherited_auth=collection_auth)
    return collection, unsupported_methods


def default_environment():
    return {"id": new_id(), "name": "DEV", "variables": {}}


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

col_ok, col_fail, unsupported_method_count = 0, 0, 0
ronda_collections = []
for i, col in enumerate(collections, 1):
    print(f"[{i}/{len(collections)}] {col['name']}")
    response = requests.get(
        f"{API_BASE}/collections/{col['uid']}",
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 200:
        try:
            payload = response.json()
            postman_collection = unwrap_collection(payload)
            ronda_collection, unsupported = convert_postman_collection(payload, col["name"])
            filepath = COLLECTIONS_DIR / f"{safe_filename(col['name'])}.json"
            with filepath.open("w", encoding="utf-8") as file:
                json.dump(postman_collection, file, indent=2, ensure_ascii=False)
            ronda_collections.append(ronda_collection)
            unsupported_method_count += unsupported
            col_ok += 1
            print("  ✓ Saved")
        except (ValueError, TypeError, KeyError) as error:
            col_fail += 1
            print(f"  ✗ FAILED (invalid collection data: {error})")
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
ronda_environments = []
for i, env in enumerate(environments, 1):
    print(f"[{i}/{len(environments)}] {env['name']}")
    response = requests.get(
        f"{API_BASE}/environments/{env['uid']}",
        headers=headers,
        timeout=TIMEOUT_SECONDS,
    )
    if response.status_code == 200:
        try:
            payload = response.json()
            detail = payload.get("environment", payload)
            if not isinstance(detail, dict):
                raise ValueError("Environment response is not a JSON object.")
            filepath = ENVIRONMENTS_DIR / f"{safe_filename(env['name'])}.json"
            with filepath.open("w", encoding="utf-8") as file:
                json.dump(payload, file, indent=2, ensure_ascii=False)
            ronda_environments.append({
                "id": new_id(),
                "name": as_text(detail.get("name")) or env["name"],
                "variables": values_to_ronda_map({"values": detail.get("values", [])}),
            })
            env_ok += 1
            print("  ✓ Saved")
        except (ValueError, TypeError, KeyError) as error:
            env_fail += 1
            print(f"  ✗ FAILED (invalid environment data: {error})")
    else:
        env_fail += 1
        print(f"  ✗ FAILED (HTTP {response.status_code})")
    time.sleep(0.3)

if not ronda_environments:
    ronda_environments.append(default_environment())
    print("No usable Postman environments were returned; the consolidated workspace uses an empty DEV environment.")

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
ronda_globals = {}
if globals_ok:
    globals_payload = response.json()
    filepath = OUTPUT_DIR / "globals.json"
    with filepath.open("w", encoding="utf-8") as file:
        json.dump(globals_payload, file, indent=2, ensure_ascii=False)
    ronda_globals = values_to_ronda_map(globals_payload)
    print(f"✓ Globals saved to {filepath}")
else:
    print(f"✗ Could not export globals (HTTP {response.status_code})")

# ─────────────────────────────────────────────
# 4. WRITE ONE RONDA-NATIVE WORKSPACE FILE
# ─────────────────────────────────────────────
first_collection = next((collection for collection in ronda_collections if collection["requests"]), ronda_collections[0] if ronda_collections else None)
first_request = first_collection["requests"][0] if first_collection else None
ronda_workspace = {
    "baseUrl": "http://localhost:8080",
    "environments": ronda_environments,
    "activeEnvironment": ronda_environments[0]["id"],
    "globalVariables": ronda_globals,
    "collections": ronda_collections,
    "activeCollection": first_collection["id"] if first_collection else "",
    "activeRequest": first_request["id"] if first_request else "",
    "history": [],
}
ronda_workspace_path = OUTPUT_DIR / "ronda-workspace.json"
with ronda_workspace_path.open("w", encoding="utf-8") as file:
    json.dump(ronda_workspace, file, indent=2, ensure_ascii=False)
print(f"\n✓ Consolidated Ronda workspace saved to {ronda_workspace_path}")
if col_fail:
    print(f"  WARNING: it contains {col_ok} of {len(collections)} listed collections; {col_fail} collection(s) failed and must be retried for a complete export.")
if env_fail:
    print(f"  WARNING: it contains {env_ok} of {len(environments)} listed environments; {env_fail} environment(s) failed.")
if not globals_ok:
    print("  WARNING: Postman globals failed; the consolidated workspace has an empty global variable map.")
if unsupported_method_count:
    print(f"  WARNING: {unsupported_method_count} request(s) used methods Ronda does not support; they were imported as GET and the original method is noted in the request name.")

# ─────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────
print("\n" + "=" * 50)
print("EXPORT SUMMARY")
print("=" * 50)
print(f"Collections : {col_ok} exported, {col_fail} failed")
print(f"Environments: {env_ok} exported, {env_fail} failed")
print(f"Globals     : {'exported' if globals_ok else 'failed'}")
print(f"Ronda file  : {ronda_workspace_path} ({len(ronda_collections)} collections)")
print(f"\nAll output is under: {OUTPUT_DIR}")
print(f"  {COLLECTIONS_DIR}/   ← individual Postman Collection v2.1 JSON files")
print(f"  {ENVIRONMENTS_DIR}/  ← individual environment JSON files")
print(f"  {OUTPUT_DIR / 'globals.json'}")
print(f"  {ronda_workspace_path}  ← all successful collections, environments, and globals in one Ronda import")
