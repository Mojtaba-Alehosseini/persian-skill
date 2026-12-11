"""Release helper (standard library only).

    python tools/release.py check [--tag vX.Y.Z]   versions agree; SKILL.md frontmatter fits claude.ai
    python tools/release.py build                  dist/persian.zip and dist/persian.skill
    python tools/release.py notes X.Y.Z            the CHANGELOG section for that version

The zip holds one folder, persian/, with the skill. Entries are sorted and dated 1980-01-01 so the
same tree always gives the same bytes.
"""
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "persian")
DIST = os.path.join(ROOT, "dist")
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def frontmatter():
    text = read("skills", "persian", "SKILL.md")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit("SKILL.md: no frontmatter")
    fm, key = {}, None
    for line in m.group(1).splitlines():
        if re.match(r"^\S[^:]*:", line):
            key, _, val = line.partition(":")
            key = key.strip()
            fm[key] = val.strip().strip('"')
        elif key and line.startswith(" "):
            k2, _, v2 = line.strip().partition(":")
            fm[key + "." + k2.strip()] = v2.strip().strip('"')
    return fm


def versions():
    fm = frontmatter()
    plugin = json.loads(read(".claude-plugin", "plugin.json"))
    m = re.search(r"^## \[?(\d+\.\d+\.\d+)\]?", read("CHANGELOG.md"), re.M)
    return {"SKILL.md metadata.version": fm.get("metadata.version"),
            ".claude-plugin/plugin.json": plugin.get("version"),
            "CHANGELOG.md (top entry)": m.group(1) if m else None}


def check(tag=None):
    errors = []
    fm = frontmatter()
    extra = {k for k in fm if "." not in k} - ALLOWED_KEYS
    if extra:
        errors.append(f"SKILL.md: keys claude.ai will refuse: {sorted(extra)}")
    if fm.get("name") != "persian":
        errors.append("SKILL.md: name must be 'persian'")
    if len(fm.get("description", "")) > 200:
        errors.append(f"SKILL.md: description is {len(fm['description'])} characters (max 200)")
    vs = versions()
    if len(set(vs.values())) != 1 or None in vs.values():
        errors.append("versions differ: " + ", ".join(f"{k}={v}" for k, v in vs.items()))
    if tag and tag.lstrip("v") != vs[".claude-plugin/plugin.json"]:
        errors.append(f"tag {tag} does not match version {vs['.claude-plugin/plugin.json']}")
    market = json.loads(read(".claude-plugin", "marketplace.json"))
    if [p.get("name") for p in market.get("plugins", [])] != ["persian"]:
        errors.append("marketplace.json: expected one plugin named 'persian'")
    for e in errors:
        print("ERROR:", e)
    print("ok: version", vs[".claude-plugin/plugin.json"]) if not errors else None
    return 1 if errors else 0


def files():
    for d, dirs, names in os.walk(SKILL):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__" and not x.startswith("."))
        for n in sorted(names):
            if not n.endswith((".pyc", ".pyo")) and not n.startswith("."):
                yield os.path.join(d, n)


def build():
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "persian.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in files():
            arc = "persian/" + os.path.relpath(path, SKILL).replace(os.sep, "/")
            info = zipfile.ZipInfo(arc, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if path.endswith(".py") else 0o644) << 16
            with open(path, "rb") as f:
                z.writestr(info, f.read())
    with open(out, "rb") as a, open(os.path.join(DIST, "persian.skill"), "wb") as b:
        b.write(a.read())
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
    print(f"dist/persian.zip and dist/persian.skill: {len(names)} files, {os.path.getsize(out) // 1024} KB")
    return 0


def notes(version):
    text = read("CHANGELOG.md")
    m = re.search(r"^## \[?" + re.escape(version) + r"\]?.*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if not m:
        print(f"no CHANGELOG entry for {version}", file=sys.stderr)
        return 1
    sys.stdout.write(m.group(1).strip() + "\n")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args or args[0] not in ("check", "build", "notes"):
        raise SystemExit(__doc__)
    if args[0] == "check":
        sys.exit(check(args[2] if len(args) > 2 and args[1] == "--tag" else None))
    if args[0] == "build":
        sys.exit(build())
    sys.exit(notes(args[1] if len(args) > 1 else ""))
