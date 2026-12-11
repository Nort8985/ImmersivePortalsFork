#!/usr/bin/env python3
"""Import the upstream Immersive Portals tree and apply mechanical renames.

Usage:
  python3 tools/import_upstream.py --src <upstream-repo-root> --dest src/ported/java \
      --rename .ci/rename.json [--curated tools/curated_renames.json]

What it does:
  * copies src/main/java/qouteall/** verbatim (package layout is preserved)
  * renames MC classes whose official name changed between 1.21.1 and 1.21.11
    (imports, fully-qualified references, and simple names in files that import
    the class), leaving strings and comments untouched
  * applies a small, evidence-backed curated member rename list
"""
import argparse
import json
import os
import re
import shutil
import sys

TOKEN_RE = re.compile(r"""
    (?P<comment>//[^\n]*|/\*.*?\*/)
  | (?P<string>"(?:\\.|[^"\\])*")
  | (?P<char>'(?:\\.|[^'\\])*')
  | (?P<ident>[A-Za-z_$][A-Za-z0-9_$]*)
  | (?P<other>.)
""", re.X | re.S)


def split_code(text):
    """Yield (kind, text) segments; kind is one of code/comment/string/char."""
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            yield ("code", text[pos:m.start()])
        kind = m.lastgroup
        yield (kind, m.group())
        pos = m.end()
    if pos < len(text):
        yield ("code", text[pos:])


def load_renames(path):
    data = json.load(open(path))
    return data["classes"], data.get("members", {})


def load_curated(path):
    if not path or not os.path.exists(path):
        return {}
    return json.load(open(path))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--rename", required=True)
    ap.add_argument("--curated", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    class_renames, _unused = load_renames(args.rename)
    curated = load_curated(args.curated)  # {"net.minecraft.Foo": {"old": "new"}}

    src_java = os.path.join(args.src, "src/main/java/qouteall")
    if not os.path.isdir(src_java):
        sys.exit("upstream tree not found at %s" % src_java)

    copied = 0
    touched = 0
    if os.path.isdir(args.dest) and not args.dry_run:
        shutil.rmtree(args.dest)
    for root, _dirs, files in os.walk(src_java):
        rel = os.path.relpath(root, src_java)
        out_dir = os.path.join(args.dest, "qouteall", rel) if rel != "." else os.path.join(args.dest, "qouteall")
        for name in files:
            if not name.endswith(".java"):
                continue
            src_path = os.path.join(root, name)
            text = open(src_path, encoding="utf-8").read()
            new_text = transform(text, class_renames, curated)
            if new_text != text:
                touched += 1
            copied += 1
            if not args.dry_run:
                os.makedirs(out_dir, exist_ok=True)
                open(os.path.join(out_dir, name), "w", encoding="utf-8").write(new_text)
    print("java files: %d, rewritten: %d" % (copied, touched))


def transform(text, class_renames, curated):
    # 1. rename in import statements (fully qualified, may be inner classes)
    def fix_import(m):
        fq = m.group(2)
        return m.group(1) + rename_fq(fq, class_renames) + ";"

    text = re.sub(r"(?m)^(\s*import\s+(?:static\s+)?)([A-Za-z0-9_.$]+)\s*;", fix_import, text)

    # 2. figure out simple-name renames that are safe in this file
    simple_map = {}
    for old_fq, new_fq in class_renames.items():
        old_simple = old_fq.rsplit(".", 1)[-1]
        new_simple = new_fq.rsplit(".", 1)[-1]
        if old_simple == new_simple:
            continue
        if re.search(r"\b%s\b" % re.escape(old_fq.replace(".", r"\.")), text):
            simple_map[old_simple] = new_simple
        elif re.search(r"(?m)^\s*import\s+%s\s*;" % re.escape(old_fq), text):
            simple_map[old_simple] = new_simple

    # 3. rewrite code segments only
    out = []
    for kind, seg in split_code(text):
        if kind != "code":
            out.append(seg)
            continue
        for old_fq, new_fq in class_renames.items():
            if old_fq in seg:
                seg = seg.replace(old_fq, new_fq)
        for old_simple, new_simple in simple_map.items():
            seg = re.sub(r"\b%s\b" % re.escape(old_simple), new_simple, seg)
        out.append(seg)
    text = "".join(out)

    # 4. curated member renames (applied per class-agnostic token, evidence-based)
    for _cls, mapping in curated.items():
        for old, new in mapping.items():
            text = re.sub(r"\b%s\b" % re.escape(old), new, text)
    return text


def rename_fq(fq, class_renames):
    if fq in class_renames:
        return class_renames[fq]
    # nested classes: try the longest matching outer class
    parts = fq.split(".")
    for i in range(len(parts) - 1, 0, -1):
        outer = ".".join(parts[:i])
        if outer in class_renames:
            return class_renames[outer] + "." + ".".join(parts[i:])
    return fq


if __name__ == "__main__":
    main()
