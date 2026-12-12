# Revisa el panel.json de un panel con MCP contra las reglas de «MCP para
# paneles» de Deska (subconjunto de JSON Schema, profundidad, maxLength,
# maxItems, nombres y textos), antes de cargarlo en Deska.
# Uso: python3 scripts/simulador/revisar-manifiesto.py panel-agents/panel.json
import json
import re
import sys
from pathlib import Path

m = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
errs = []
NAME = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
PROP = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,39}$")
ENUM = re.compile(r"^[A-Za-z0-9 ._-]{1,64}$")
ALLOWED = {
    "object": {"type", "properties", "required", "additionalProperties", "description"},
    "string": {"type", "maxLength", "enum", "format", "description"},
    "integer": {"type", "minimum", "maximum", "description"},
    "number": {"type", "minimum", "maximum", "description"},
    "boolean": {"type", "description"},
    "array": {"type", "items", "maxItems", "description"},
}


def node(n, path, depth):
    if depth > 4:
        errs.append(f"{path}: depth {depth} > 4")
    t = n.get("type")
    if t not in ALLOWED:
        errs.append(f"{path}: type {t!r}")
        return
    extra = set(n) - ALLOWED[t]
    if extra:
        errs.append(f"{path}: keywords {extra}")
    if t == "object":
        props = n.get("properties", {})
        if len(props) > 32:
            errs.append(f"{path}: >32 props")
        for k, v in props.items():
            if not PROP.match(k):
                errs.append(f"{path}.{k}: bad name")
            node(v, f"{path}.{k}", depth + 1)
        for r in n.get("required", []):
            if r not in props:
                errs.append(f"{path}: required {r} missing")
        if n.get("additionalProperties", False) is not False:
            errs.append(f"{path}: additionalProperties")
    if t == "string":
        ml = n.get("maxLength")
        if not isinstance(ml, int) or not 1 <= ml <= 4000:
            errs.append(f"{path}: maxLength")
        for e in n.get("enum", []):
            if not ENUM.match(e) or len(e) > (ml or 0):
                errs.append(f"{path}: enum {e}")
    if t == "array":
        mi = n.get("maxItems")
        if not isinstance(mi, int) or not 1 <= mi <= 100:
            errs.append(f"{path}: maxItems")
        node(n["items"], f"{path}[]", depth + 1)


a = m["agent"]
assert "agent" in m["permissions"] and m["sdk"] >= 8 and "network" not in m
assert (
    set(a) <= {"summary", "actions"} and 1 <= len(a["summary"]) <= 200 and "\n" not in a["summary"]
)
assert 1 <= len(a["actions"]) <= 16
for act in a["actions"]:
    assert set(act) <= {"name", "kind", "description", "input", "output"}, act["name"]
    if not NAME.match(act["name"]):
        errs.append(act["name"] + ": name")
    if not 1 <= len(act["description"]) <= 300 or "\n" in act["description"]:
        errs.append(act["name"] + ": description")
    node(act["input"], act["name"] + ".input", 1)
    if act["kind"] == "read":
        node(act["output"], act["name"] + ".output", 1)
    elif "output" in act:
        errs.append(act["name"] + ": output in write")
print("\n".join(errs) or "manifest ok")
