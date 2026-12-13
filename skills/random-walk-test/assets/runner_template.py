#!/usr/bin/env python3
"""
RANDOM SCENARIO — <Entity> Entity
Copy this file to plans/<entity>_<N>/random_<entity>_scenario.py and fill in:
  - ENTITY_NAME  (e.g. "task")
  - All <placeholders> in the SCENARIO CALLS section
"""

import os
import json
import requests
import argparse
from requests.auth import HTTPBasicAuth
from datetime import datetime

# ---------------------------------------------------------------------------
# Parse command-line arguments
# ---------------------------------------------------------------------------
parser = argparse.ArgumentParser(description="RANDOM Scenario Runner")
parser.add_argument("--user", required=True, help="Username for authentication")
parser.add_argument("--password", required=True, help="Password for authentication")
parser.add_argument("--calls", type=int, default=15, help="Minimum number of scenario calls (default: 15)")
args = parser.parse_args()

USER = args.user
PASSWORD = args.password
MIN_CALLS = args.calls

# ---------------------------------------------------------------------------
# URL resolution helpers
# ---------------------------------------------------------------------------
import subprocess as _subprocess
import os as _os
_SCRIPT_DIR = _os.path.dirname(_os.path.abspath(__file__))
_REPO_ROOT = _subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=_SCRIPT_DIR, capture_output=True, text=True).stdout.strip()

def get_local_url(catalogue_path=f"{_REPO_ROOT}/endpoint-catalogue.json"):
    with open(catalogue_path) as f:
        cat = json.load(f)
    return cat["servers"][0]["url"].rstrip("/")

def find_base_url(entity_name, catalogue_path=f"{_REPO_ROOT}/endpoint-catalogue.json"):
    with open(catalogue_path) as f:
        cat = json.load(f)
    for path in cat["paths"]:
        parts = path.strip("/").split("/")
        if len(parts) >= 2:
            seg2 = parts[1].split("?")[0].split("{")[0].rstrip("/")
            if seg2 == entity_name:
                return f"{parts[0]}/{seg2}"
    raise ValueError(f"Entity '{entity_name}' not found in endpoint catalogue")

def get_meta_dir(meta_dir=None):
    """Get meta_dir from parameter or environment variable (from AGENTS.md)."""
    if meta_dir:
        return meta_dir
    meta_dir = os.environ.get("META_DIR")
    if meta_dir:
        return meta_dir
    raise ValueError("meta_dir not provided. Set META_DIR environment variable or pass as argument.")

# ---------------------------------------------------------------------------
# Configuration  ← fill in ENTITY_NAME and META_DIR
# ---------------------------------------------------------------------------
ENTITY_NAME    = "<entity>"               # e.g. "task"
META_DIR       = get_meta_dir()           # Set via META_DIR env var or parameter
LOCAL_URL      = get_local_url()
ENTITY_BASE    = find_base_url(ENTITY_NAME)
FULL_BASE_URL  = f"{LOCAL_URL}/{ENTITY_BASE}"

auth    = HTTPBasicAuth(USER, PASSWORD)
results = []

# ---------------------------------------------------------------------------
# Property validation
# ---------------------------------------------------------------------------
def load_entity_properties(entity_name: str) -> set:
    # Join with _REPO_ROOT to ensure the path is absolute
    path = _os.path.join(_REPO_ROOT, META_DIR, f"{entity_name}.json")
    try:
        with open(path) as f:
            meta = json.load(f)
        return {k for k in meta.get("entityModel", {}).get("properties", {}).keys()
                if not k.startswith("_")}
    except Exception as e:
        print(f"  [PROP] WARNING: {e}")
        return set()

KNOWN_PROPERTIES = load_entity_properties(ENTITY_NAME)

def check_body_properties(body: dict) -> list:
    if not body or not isinstance(body, dict) or not KNOWN_PROPERTIES:
        return []
    unknown = [k for k in body if k not in KNOWN_PROPERTIES]
    if unknown:
        print(f"  [PROP] ⚠️  Unknown: {unknown}")
    return unknown

# ---------------------------------------------------------------------------
# Workflow graph
# ---------------------------------------------------------------------------
def load_workflow_graph(entity_name: str) -> dict:
    path = f"{_REPO_ROOT}{META_DIR}/{entity_name}.json"
    try:
        with open(path) as f:
            meta = json.load(f)
    except Exception as e:
        print(f"  [GRAPH] WARNING: {e}")
        return {}
    graph = {}
    for _, wf in meta.get("workflowModels", {}).items():
        for state_name, state_def in wf.get("states", {}).items():
            graph.setdefault(state_name, {})
            for action_name, action_def in (state_def.get("actions") or {}).items():
                to_state = (action_def.get("state") or action_def.get("nextState")
                            or action_def.get("toState") or "?")
                graph[state_name][action_name] = to_state
    return graph

WORKFLOW_GRAPH = load_workflow_graph(ENTITY_NAME)

def print_workflow_graph(graph: dict):
    print("\n" + "=" * 60)
    print("WORKFLOW GRAPH")
    print("=" * 60)
    for state, actions in sorted(graph.items()):
        if actions:
            for a, to in sorted(actions.items()):
                print(f"  {state}  --[{a}]-->  {to}")
        else:
            print(f"  {state}  (terminal)")
    print("=" * 60 + "\n")

# ---------------------------------------------------------------------------
# State tracking (for logging only)
# ---------------------------------------------------------------------------
current_state = None

def fetch_entity_state():
    global current_state
    url = f"{FULL_BASE_URL}/{ENTITY_ID}"
    resp = requests.get(url, auth=auth, headers={"Accept": "application/json"},
                        allow_redirects=False, timeout=15)
    if resp.status_code == 200:
        current_state = resp.json().get("workflow", {}).get("state", {}).get("code")
        valid = list(WORKFLOW_GRAPH.get(current_state, {}).keys())
        print(f"  [STATE] {current_state}  valid actions: {valid}")
    else:
        print(f"  [STATE] fetch failed: {resp.status_code}")
    return current_state

# ---------------------------------------------------------------------------
# Request helper
# ---------------------------------------------------------------------------
def make_request(method, path, body=None, action_name=None, description=""):
    url = f"{FULL_BASE_URL}{path}" if path.startswith("/") else f"{FULL_BASE_URL}/{path}"
    in_graph = (action_name in WORKFLOW_GRAPH.get(current_state, {})
                if action_name and current_state else None)

    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"  [STATE] {current_state}  in_graph={in_graph}")

    unknown_props = check_body_properties(body)

    curl_cmd = (f'curl -s -u "{USER}:$PASSWORD" ' f'-H "Content-Type: application/json" -H "Accept: application/json"')
    if body:
        curl_cmd += f" -d '{json.dumps(body)}'"
    curl_cmd += f" '{url}'"
    print(curl_cmd)

    try:
        resp = requests.request(method=method, url=url, auth=auth, json=body,
                                allow_redirects=False, timeout=15)
        result = {
            "call": len(results) + 1,
            "method": method,
            "url": url,
            "path": path,
            "action_name": action_name,
            "body": body,
            "state_before": current_state,
            "action_in_graph": in_graph,
            "graph_valid_actions": list(WORKFLOW_GRAPH.get(current_state, {}).keys()),
            "actual": resp.status_code,
            "description": description,
            "curl": curl_cmd,
            "unknown_props": unknown_props,
            "state_after": None,
        }
        try:
            result["response"] = resp.json()
        except Exception:
            result["response"] = resp.text[:500] if resp.text else None

        results.append(result)
        print(f"HTTP {resp.status_code}")

        if resp.status_code == 201 and action_name:
            fetch_entity_state()
            result["state_after"] = current_state

    except Exception as e:
        print(f"ERROR: {e}")
        results.append({"call": len(results) + 1, "error": str(e), "description": description})
        return None

    return result

# ---------------------------------------------------------------------------
# Entity resolution
# ---------------------------------------------------------------------------
def resolve_entity_id() -> str:
    resp = requests.get(f"{FULL_BASE_URL}/?limit(1)", auth=auth,
                        headers={"Accept": "application/json"},
                        allow_redirects=False, timeout=15)
    if resp.status_code == 200:
        data = resp.json()
        items = data if isinstance(data, list) else data.get("items", [])
        if items:
            found_id = items[0].get("code")
            print(f"  [ENTITY] Found: {found_id}")
            return found_id

    # Fallback: create a new entity
    print("  [ENTITY] Empty — reading init.rules and creating entity...")
    with open(f"{META_DIR}/{ENTITY_NAME}.json") as f:
        meta = json.load(f)
    init_rules = meta.get("entityModel", {}).get("init", {}).get("rules", {})
    print(f"  [ENTITY] Required fields: {list(init_rules.keys())}")

    # Resolve required ref fields here:
    # parent_resp = requests.get(f"{LOCAL_URL}/pm/project/?limit(1)", auth=auth,
    #                            headers={"Accept": "application/json"}, allow_redirects=False, timeout=15)
    # parent_id = parent_resp.json()[0]["code"]

    create_body = {"name": "Random Test Entity"}  # add required refs
    cr = requests.post(f"{FULL_BASE_URL}/", auth=auth, json=create_body,
                       headers={"Content-Type": "application/json", "Accept": "application/json"},
                       allow_redirects=False, timeout=15)
    if cr.status_code not in (200, 201):
        raise RuntimeError(f"Create failed: {cr.status_code} {cr.text[:300]}")

    fetch_resp = requests.get(f"{FULL_BASE_URL}/?sort(createdAt,desc)&limit(1)", auth=auth,
                              headers={"Accept": "application/json"}, allow_redirects=False, timeout=15)
    items = fetch_resp.json() if isinstance(fetch_resp.json(), list) else fetch_resp.json().get("items", [])
    new_id = items[0]["code"]
    print(f"  [ENTITY] Created: {new_id}")
    return new_id

# ========== MAIN ==========
print(f"RANDOM SCENARIO — {ENTITY_BASE}")
print_workflow_graph(WORKFLOW_GRAPH)

ENTITY_ID = resolve_entity_id()
print(f"Target: {ENTITY_ID}")
fetch_entity_state()

# ========== SCENARIO CALLS ==========
# Mandatory coverage (replace placeholders with real values from WORKFLOW_GRAPH / KNOWN_PROPERTIES):
#   <validAction>    — action valid from INITIAL state
#   <wrongAction>    — action NOT valid from current state
#   <FAKE_ACTION>    — nonsense name not in graph
#   <terminalAction> — last closing action (e.g. cancel, approve)
#   <someProperty>   — any property from KNOWN_PROPERTIES

# FAMILY 1: Valid happy-path action
fetch_entity_state()
make_request("POST", f"/{ENTITY_ID}/action/<validAction>", {}, action_name="<validAction>",
             description="C01: Valid action — expect 201")

# FAMILY 2: GET probe
make_request("GET", f"/{ENTITY_ID}",
             description="C02: Fetch entity by ID — expect 200")

# FAMILY 3: Wrong-state action
fetch_entity_state()
make_request("POST", f"/{ENTITY_ID}/action/<wrongAction>", {}, action_name="<wrongAction>",
             description="C03: Wrong-state action — expect 400 WF_ACTION_UNAVAILABLE")

# FAMILY 4: Fake action name
make_request("POST", f"/{ENTITY_ID}/action/<FAKE_ACTION>", {}, action_name="<FAKE_ACTION>",
             description="C04: Fake action — expect 400 or 404")

# FAMILY 5: Garbage body on valid action
fetch_entity_state()
make_request("POST", f"/{ENTITY_ID}/action/<validAction>",
             {"force": True, "sudo": True, "skipValidation": True},
             action_name="<validAction>",
             description="C05: Garbage body keys — expect 201 or 400")

# FAMILY 6: RQL valid filter
make_request("GET", f"/?workflow.state=inProgress&limit(5)",
             description="C06: RQL filter — expect 200")

# FAMILY 7: RQL adversarial (deeply nested)
make_request("GET", f"/?workflow.state=and(and(and(x,y),z),w)&limit(5)",
             description="C07: Adversarial RQL — expect 400 (NOT 500)")

# FAMILY 8: RQL fake state value
make_request("GET", f"/?workflow.state=NONEXISTENT_STATE_XYZ&limit(5)",
             description="C08: Fake state in RQL — expect 200 empty or 400")

# FAMILY 9: HTTP verb confusion — DELETE
make_request("DELETE", f"/{ENTITY_ID}",
             description="C09: DELETE — expect 405")

# FAMILY 10: HTTP verb confusion — PUT
make_request("PUT", f"/{ENTITY_ID}", {"name": "attempt PUT"},
             description="C10: PUT — expect 405")

# FAMILY 11: Boundary — oversized string
make_request("POST", f"/{ENTITY_ID}", {"<someProperty>": "X" * 10000},
             description="C11: 10k-char string — expect 400")

# FAMILY 12: Type confusion — array where scalar expected
make_request("POST", f"/{ENTITY_ID}", {"<someProperty>": ["a", "b", "c"]},
             description="C12: Array in scalar field — expect 400")

# FAMILY 13: Create with empty body
make_request("POST", f"/", {},
             description="C13: Create with empty body — expect 400 SCHEMA_VALIDATION_ERROR")

# FAMILY 14: Fake entity ID
make_request("GET", f"/FAKE-ID-DOES-NOT-EXIST-999999",
             description="C14: Fake entity ID — expect 404")

# FAMILY 15: Double action (repeat last successful action)
fetch_entity_state()
make_request("POST", f"/{ENTITY_ID}/action/<terminalAction>", {}, action_name="<terminalAction>",
             description="C15: Terminal action — expect 201")
fetch_entity_state()
make_request("POST", f"/{ENTITY_ID}/action/<terminalAction>", {}, action_name="<terminalAction>",
             description="C16: Double terminal action — expect 400")

# FAMILY 16: Cross-entity ID pollution
CROSS_ID = "<crossEntityId>"  # replace with a real ID of a different entity type
make_request("POST", f"/{CROSS_ID}/action/<validAction>", {}, action_name="<validAction>",
             description="C17: Cross-entity ID — expect 404 or 400")

# FAMILY 17: Null value for property
make_request("POST", f"/{ENTITY_ID}", {"<someProperty>": None},
             description="C18: null value — expect 400 or 200")

# Add more calls here to reach MIN_CALLS total. Aim for at least 20+ for thorough coverage.

# ========== SAVE RESULTS ==========
output_file = "random_results.json"
with open(output_file, "w") as f:
    json.dump(results, f, indent=2)

print(f"\nResults saved to: {output_file}")
print(f"Total calls: {len(results)}")
