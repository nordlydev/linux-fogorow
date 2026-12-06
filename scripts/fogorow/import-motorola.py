#!/usr/bin/env python3
"""Copy Motorola fogorow (P325A / MT6768) components into this Linux 5.15 tree.

usage: import-motorola.py <motorola-tree> <5.15-tree> <report-file>

Rules:
  * A file that already exists in 5.15 is never overwritten, so upstream code
    stays 5.15. Files that differ are listed in the report as port work.
  * New directories are copied whole and hooked into their parent
    Makefile/Kconfig with Motorola's own lines.
  * New files in existing directories are copied, with their Makefile lines
    and Kconfig entries.
Fixes for 5.15 live in patches/ and are applied after this script.
"""
import os
import re
import shutil
import sys
from pathlib import Path

ROOTS = ["drivers", "sound", "include", "arch/arm64/boot/dts/mediatek",
         "arch/arm64/configs"]
BUILD_FILES = {"Makefile", "Kconfig", "Kbuild"}
TAG = "fogorow: imported from Motorola UTA34.82-97"
KTOP = re.compile(r"^(config|menuconfig|menu|endmenu|if|endif|source|rsource|"
                  r"osource|choice|endchoice|comment|mainmenu)\b")


def read(p):
    return p.read_text(errors="replace")


def logical_lines(text):
    out, buf = [], ""
    for line in text.splitlines():
        s = line.rstrip()
        if s.endswith("\\"):
            buf += s[:-1] + " "
            continue
        out.append((buf + s).rstrip())
        buf = ""
    if buf:
        out.append(buf.rstrip())
    return out


def append_unique(path, lines):
    if not lines or not path.exists():
        return []
    cur = read(path)
    have = {l.strip() for l in logical_lines(cur)}
    new = []
    for l in lines:
        if l.strip() and l.strip() not in have and l not in new:
            new.append(l)
    if new:
        with path.open("a") as f:
            if cur and not cur.endswith("\n"):
                f.write("\n")
            f.write("\n# " + TAG + "\n" + "\n".join(new) + "\n")
    return new


def kconfig_blocks(text):
    blocks, cur, sym = {}, [], None
    for line in text.splitlines():
        if KTOP.match(line):
            if sym:
                blocks[sym] = "\n".join(cur).rstrip()
            sym, cur = None, []
            m = re.match(r"^(?:menuconfig|config)\s+(\w+)", line)
            if m:
                sym, cur = m.group(1), [line]
        elif sym is not None:
            cur.append(line)
    if sym:
        blocks[sym] = "\n".join(cur).rstrip()
    return blocks


def token_re(tok):
    return re.compile(r"(?:^|[\s=])" + re.escape(tok) + r"(?=\s|$)")


def main():
    moto, dst = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    rep = Path(sys.argv[3])
    new_dirs, new_files, differ = [], [], []

    for root in ROOTS:
        base = moto / root
        if not base.is_dir():
            continue
        for cur, dirs, files in os.walk(base):
            rel = Path(cur).relative_to(moto)
            keep = []
            for d in sorted(x for x in dirs if x != ".git"):
                if (dst / rel / d).exists():
                    keep.append(d)
                else:
                    shutil.copytree(Path(cur) / d, dst / rel / d, symlinks=True)
                    new_dirs.append(rel / d)
            dirs[:] = keep
            for f in sorted(files):
                s, t = Path(cur) / f, dst / rel / f
                if t.exists() or t.is_symlink():
                    if (f not in BUILD_FILES and s.is_file() and t.is_file()
                            and s.read_bytes() != t.read_bytes()):
                        differ.append(rel / f)
                else:
                    t.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(s, t, follow_symlinks=False)
                    new_files.append(rel / f)

    mk_added, src_added, k_added = [], [], []
    wanted = {}
    for item in new_dirs + new_files:
        parent, name, is_dir = item.parent, item.name, item in new_dirs
        if is_dir:
            toks = [name + "/"]
        elif name.endswith((".c", ".S")):
            toks = [Path(name).stem + ".o"]
        else:
            toks = []
        for mk in ("Makefile", "Kbuild"):
            src = moto / parent / mk
            if toks and src.exists():
                regs = [token_re(t) for t in toks]
                lines = [l for l in logical_lines(read(src))
                         if not l.lstrip().startswith("#")
                         and any(r.search(l) for r in regs)]
                target = dst / parent / mk
                if not target.exists():
                    target = dst / parent / "Makefile"
                added = append_unique(target, lines)
                mk_added += [f"{parent}/{target.name}: {l}" for l in added]
                for l in added:
                    wanted.setdefault(parent, set()).update(
                        re.findall(r"CONFIG_(\w+)", l))
                break
        ksrc = moto / parent / "Kconfig"
        ktok = f"{name}/Kconfig" if is_dir else (
            name if name.startswith("Kconfig") else None)
        if ktok and ksrc.exists():
            lines = [l for l in read(ksrc).splitlines()
                     if re.match(r"\s*(source|rsource|osource)\b", l)
                     and ktok in l]
            added = append_unique(dst / parent / "Kconfig", lines)
            src_added += [f"{parent}/Kconfig: {l.strip()}" for l in added]

    defined = set()
    for k in dst.rglob("Kconfig*"):
        if k.is_file() and ".git" not in k.parts:
            defined.update(re.findall(r"^\s*(?:menu)?config\s+(\w+)",
                                      read(k), re.M))
    for parent, syms in sorted(wanted.items()):
        ksrc, kdst = moto / parent / "Kconfig", dst / parent / "Kconfig"
        if not (ksrc.exists() and kdst.exists()):
            continue
        blocks = kconfig_blocks(read(ksrc))
        add = [s for s in sorted(syms) if s in blocks and s not in defined]
        if add:
            with kdst.open("a") as f:
                f.write("\n# " + TAG + "\n" +
                        "\n\n".join(blocks[s] for s in add) + "\n")
            defined.update(add)
            k_added += [f"{parent}/Kconfig: {s}" for s in add]

    summary = (f"new directories copied: {len(new_dirs)}\n"
               f"new files copied: {len(new_files)}\n"
               f"Makefile lines added: {len(mk_added)}\n"
               f"Kconfig source lines added: {len(src_added)}\n"
               f"Kconfig entries added: {len(k_added)}\n"
               f"files that differ (5.15 kept, port by patch): {len(differ)}\n")
    rep.parent.mkdir(parents=True, exist_ok=True)
    with rep.open("w") as f:
        f.write(summary)
        for title, items in (("NEW DIRECTORIES", new_dirs),
                             ("NEW FILES", new_files),
                             ("MAKEFILE LINES ADDED", mk_added),
                             ("KCONFIG SOURCE LINES ADDED", src_added),
                             ("KCONFIG ENTRIES ADDED", k_added),
                             ("DIFFERING FILES (NOT COPIED)", differ)):
            f.write(f"\n== {title}\n" + "\n".join(map(str, items)) + "\n")
    print(summary, end="")


if __name__ == "__main__":
    main()
