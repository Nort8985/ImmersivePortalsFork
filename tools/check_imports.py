#!/usr/bin/env python3
"""Check every Minecraft/Fabric/3rd-party import in the ported tree against the
1.21.11 official mappings and suggest a rename where one is known.

This is a compile-free sanity check: it catches classes that were moved,
renamed or deleted between the source version (1.21.1) and 1.21.11.
"""
import argparse
import gzip
import json
import os
import re
from collections import Counter, defaultdict

IMPORT_RE = re.compile(r"(?m)^\s*import\s+(?:static\s+)?([A-Za-z0-9_.$]+)\s*;")


def load_classes(path):
    names = set()
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith("    ") or line.startswith("#") or not line.strip():
                continue
            m = re.match(r"^(\S+) -> (\S+):$", line)
            if m:
                names.add(m.group(1))
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="src/ported/java")
    ap.add_argument("--mappings", default=".ci/mappings/mojmap-1.21.11.txt.gz")
    ap.add_argument("--rename", default=".ci/rename.json")
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    mc_classes = load_classes(args.mappings)
    # nested classes appear with '.' separators in source imports
    mc_flat = set(mc_classes)
    for c in mc_classes:
        mc_flat.add(c)

    known_renames = json.load(open(args.rename))["classes"]

    missing = Counter()
    where = defaultdict(set)
    for root, _dirs, files in os.walk(args.tree):
        for name in files:
            if not name.endswith(".java"):
                continue
            path = os.path.join(root, name)
            text = open(path, encoding="utf-8", errors="replace").read()
            for fq in IMPORT_RE.findall(text):
                if fq.startswith(("java.", "javax.", "kotlin.")):
                    continue
                if fq in mc_flat:
                    continue
                if _is_project_class(fq):
                    continue
                if not _looks_like_mc(fq):
                    continue
                missing[fq] += 1
                where[fq].add(path)

    rows = []
    for fq, count in missing.most_common():
        suggestion = known_renames.get(fq, "")
        rows.append((count, fq, suggestion, sorted(where[fq])[:3]))

    print("%-5s %-62s %s" % ("uses", "missing import", "suggested (1.21.11)"))
    for count, fq, suggestion, files in rows:
        print("%-5d %-62s %s" % (count, fq, suggestion or "?"))
        for f in files:
            print("        %s" % f)
    print("\n%d distinct missing imports" % len(rows))

    if args.json_out:
        json.dump([{"uses": c, "import": f, "suggested": s, "files": sorted(where[f])}
                   for c, f, s, _ in rows], open(args.json_out, "w"), indent=1)


def _is_project_class(fq):
    return fq.startswith(("qouteall.", "com.nort8985.", "dev.nort8985."))


def _looks_like_mc(fq):
    return fq.startswith(("net.minecraft.", "com.mojang.", "net.fabricmc.", "me.shedaniel.",
                          "com.terraformersmc.", "org.jetbrains.", "com.seibel.",
                          "net.caffeinemc.", "net.irisshaders."))


if __name__ == "__main__":
    main()
