#!/usr/bin/env python3
"""Apply a whitelist of MC simple-name renames across the ported tree.

Only classes whose rename is confirmed by the 1.21.11 API are listed here; names that
merely collide across packages (java.util.Random, ShaderInstance, ...) are deliberately
excluded because a textual rename would silently change behaviour.
"""
import pathlib
import re
import sys

WHITELIST = {
    "ResourceLocation": "Identifier",
    "DimensionTransition": "TeleportTransition",
    "BakedModel": "BlockStateModel",
    "WeightedRandomList": "WeightedList",
    "RelativeMovement": "Relative",
}


def main():
    tree = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "src/ported/java")
    changed = 0
    total = 0
    for p in tree.rglob("*.java"):
        text = p.read_text(encoding="utf-8", errors="replace")
        new = text
        for old, repl in WHITELIST.items():
            new, n = re.subn(r"\b%s\b" % old, repl, new)
            total += n
        if new != text:
            p.write_text(new, encoding="utf-8")
            changed += 1
    print("files changed: %d, occurrences replaced: %d" % (changed, total))


if __name__ == "__main__":
    main()
