#!/usr/bin/env python3
"""Build a rename table between two Minecraft official-mapping dumps.

Versions are joined through Fabric intermediary, which is stable across game
versions:

    official(old) <-obf-> intermediary <-obf-> official(new)

Members are matched by (obfuscated name, descriptor) inside a class, which is
unique in an obfuscated jar; short obf names alone would collide and produce
nonsense renames.

Output JSON:
{
  "classes":   {"old.Fqcn": "new.Fqcn"},
  "members":   {"old.Fqcn": {"oldName": "newName"}},
  "stats":     {...}
}
"""
import argparse
import gzip
import json
import re
from collections import defaultdict

PRIMITIVES = {"void": "V", "boolean": "Z", "byte": "B", "char": "C", "short": "S",
              "int": "I", "long": "J", "float": "F", "double": "D"}


def type_to_desc(t):
    t = t.strip()
    dims = 0
    while t.endswith("[]"):
        dims += 1
        t = t[:-2]
    base = PRIMITIVES.get(t)
    if base is None:
        base = "L%s;" % t.replace(".", "/")
    return "[" * dims + base


def params_to_desc(params):
    params = params.strip()
    if not params:
        return ""
    return "".join(type_to_desc(p) for p in params.split(","))


def remap_desc(desc, obf_to_official):
    """Rewrite a JVM descriptor that uses obfuscated class names."""
    out = []
    i = 0
    while i < len(desc):
        ch = desc[i]
        if ch == "L":
            j = desc.index(";", i)
            name = desc[i + 1:j]
            out.append("L%s;" % obf_to_official.get(name, name).replace(".", "/"))
            i = j + 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def read_proguard(path):
    """obf class -> official class; obf class -> {(kind, obf member, desc) -> official member}."""
    cls_by_obf = {}
    members = defaultdict(dict)
    cur = None
    member_re = re.compile(r"^\s+(?:\d+:\d+:)?(.+?)\s+(\S+)\s+->\s+(\S+)$")
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            if line.startswith("    "):
                m = member_re.match(line)
                if m and cur is not None:
                    sig, name, obf = m.group(1), m.group(2), m.group(3)
                    if "(" in sig:
                        ret, args = sig.split("(", 1)
                        desc = "(" + params_to_desc(args.rstrip(")")) + ")" + type_to_desc(ret)
                        kind = "m"
                    else:
                        desc = type_to_desc(sig)
                        kind = "f"
                    members[cur][(kind, obf, desc)] = name
                continue
            m = re.match(r"^(\S+) -> (\S+):$", line)
            if m:
                cur = m.group(2)
                cls_by_obf[cur] = m.group(1)
    return cls_by_obf, members


def read_tiny(path):
    """tiny v2 (official obf, intermediary) -> class maps and member maps."""
    cls = {}
    members = defaultdict(dict)
    cur = None
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        header = fh.readline().rstrip("\n").split("\t")
        if header[0] != "tiny":
            raise SystemExit("unexpected mappings header: %r" % header)
        for line in fh:
            line = line.rstrip("\n")
            if not line:
                continue
            if line.startswith("c\t"):
                parts = line.split("\t")
                cur = parts[1]
                cls[cur] = parts[2]
            elif line.startswith("\t") and cur:
                parts = line[1:].split("\t")
                if len(parts) >= 4 and parts[0] in ("f", "m"):
                    kind, desc, obf_name, inter_name = parts[0], parts[1], parts[2], parts[3]
                    members[cur][(kind, obf_name, desc)] = inter_name
    return cls, members


def build_version_map(mojmap_path, inter_path):
    """intermediary class name -> official class name,
    and (inter class, kind, inter member) -> official member name."""
    cls_by_obf, members_by_obf = read_proguard(mojmap_path)
    tiny_cls, tiny_mem = read_tiny(inter_path)

    inter_class_of_obf = tiny_cls
    official_class_of_inter = {}
    for obf, inter in tiny_cls.items():
        official = cls_by_obf.get(obf)
        if official:
            official_class_of_inter[inter] = official

    # (inter class, kind, inter member) -> official member name
    official_member = {}
    for obf_class, per_class in members_by_obf.items():
        inter_class = inter_class_of_obf.get(obf_class)
        if not inter_class:
            continue
        tiny_members = tiny_mem.get(obf_class, {})
        for (kind, obf_name, desc), official_name in per_class.items():
            candidates = []
            for (t_kind, t_obf_name, t_desc), inter_name in tiny_members.items():
                if t_kind != kind or t_obf_name != obf_name:
                    continue
                if remap_desc(t_desc, cls_by_obf) == desc:
                    candidates.append(inter_name)
            if len(candidates) == 1:
                official_member[(inter_class, kind, candidates[0])] = official_name
    return official_class_of_inter, official_member


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-mojmap", required=True)
    ap.add_argument("--new-mojmap", required=True)
    ap.add_argument("--old-inter", required=True)
    ap.add_argument("--new-inter", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    old_classes, old_members = build_version_map(args.old_mojmap, args.old_inter)
    new_classes, new_members = build_version_map(args.new_mojmap, args.new_inter)

    classes = {}
    for inter, old_official in old_classes.items():
        new_official = new_classes.get(inter)
        if new_official and new_official != old_official:
            classes[old_official] = new_official

    # group member renames per old official class
    members = defaultdict(dict)
    conflicts = set()
    for key, old_name in old_members.items():
        new_name = new_members.get(key)
        if not new_name or new_name == old_name:
            continue
        inter_class, _kind, _inter_member = key
        old_class = old_classes.get(inter_class)
        if not old_class:
            continue
        prev = members[old_class].get(old_name)
        if prev is not None and prev != new_name:
            conflicts.add((old_class, old_name))
        members[old_class][old_name] = new_name
    for cls, name in conflicts:
        members[cls].pop(name, None)

    data = {
        "classes": dict(sorted(classes.items())),
        "members": {k: dict(sorted(v.items())) for k, v in sorted(members.items())},
        "stats": {
            "classes_renamed": len(classes),
            "classes_with_member_renames": len(members),
            "member_renames": sum(len(v) for v in members.values()),
            "ambiguous_member_renames_dropped": len(conflicts),
        },
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
    print(json.dumps(data["stats"], indent=1))


if __name__ == "__main__":
    main()
