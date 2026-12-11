#!/usr/bin/env python3
"""Query the dumped 1.21.11 official mappings.

Examples:
  python3 tools/api.py classes WorldRenderer
  python3 tools/api.py members net.minecraft.server.level.ServerPlayer | grep -i ticket
  python3 tools/api.py method TicketType
  python3 tools/api.py class-info net.minecraft.world.level.Level
"""
import argparse
import gzip
import re
import sys

DEFAULT = ".ci/mappings/mojmap-1.21.11.txt.gz"


def load(path):
    classes = {}  # official fqcn -> list of member lines
    cur = None
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            if line.startswith("    "):
                if cur is not None:
                    classes[cur].append(line.strip())
                continue
            m = re.match(r"^(\S+) -> (\S+):$", line)
            if m:
                cur = m.group(1)
                classes[cur] = []
    return classes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["classes", "members", "class-info", "method"])
    ap.add_argument("needle")
    ap.add_argument("--mappings", default=DEFAULT)
    ap.add_argument("--limit", type=int, default=200)
    args = ap.parse_args()

    classes = load(args.mappings)
    if args.cmd == "classes":
        rx = re.compile(args.needle, re.I)
        hits = [c for c in classes if rx.search(c)]
        for c in sorted(hits)[: args.limit]:
            print(c)
        print("-- %d matches" % len(hits), file=sys.stderr)
    elif args.cmd == "method":
        rx = re.compile(args.needle, re.I)
        for cls, members in classes.items():
            for m in members:
                if "(" in m and rx.search(m.split("(")[0].split()[-1]):
                    print("%s :: %s" % (cls, m))
    elif args.cmd == "members":
        members = classes.get(args.needle)
        if members is None:
            print("class not found: %s" % args.needle, file=sys.stderr)
            sys.exit(1)
        for m in members[: args.limit]:
            print(m)
    else:
        members = classes.get(args.needle)
        print(args.needle, "->", "FOUND" if members is not None else "MISSING")
        if members is not None:
            fields = [m for m in members if "(" not in m]
            methods = [m for m in members if "(" in m]
            print("fields: %d methods: %d" % (len(fields), len(methods)))
            print("interfaces/superclass are not part of the dump")


if __name__ == "__main__":
    main()
