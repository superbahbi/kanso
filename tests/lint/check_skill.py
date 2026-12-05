"""Structural lint for the Kanso skill (development and CI only, never installed).

This checks shape and consistency. It is not a security scanner: it cannot
tell whether instructions are safe, and keyword matches are only a lint.

Usage: python3 check_skill.py [--stats] [--changelog PATH] SKILL_DIR [EXTRA_MARKDOWN_FILE ...]
Extra files get Markdown-link and local <img> checks only.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
WELL_KNOWN = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md", "CONTRIBUTING.md", "SECURITY.md"}
MAX_SKILL_LINES = 250
MAX_REF_LINES = 250
FENCE_RE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.S | re.M)
MD_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
IMG_SRC_RE = re.compile(r"<img\b[^>]*\bsrc=[\"']([^\"']+)[\"']", re.I)
TICK_RE = re.compile(r"`([^`\n]+)`")
CHANGELOG_VER_RE = re.compile(r"^##\s+([0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?)\b", re.M)
LINT_WORDS_RE = re.compile(r"(^|[^a-z])(curl|wget|sudo)([^a-z]|$)|\|\s*(ba)?sh\b", re.I | re.M)


def strip_fences(text):
    return FENCE_RE.sub("", text)


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        raise ValueError("SKILL.md must start with '---'")
    end = text.find("\n---\n", 3)
    if end == -1:
        raise ValueError("frontmatter is not closed")
    data = yaml.safe_load(text[4:end])
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data


def check_frontmatter(skill_dir, text):
    errors = []
    try:
        fm = parse_frontmatter(text)
    except Exception as exc:  # yaml errors vary by version
        return ["frontmatter: %s" % exc]
    for key in fm:
        if key not in ALLOWED_KEYS:
            errors.append("frontmatter: unexpected key %r" % key)
    name = fm.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
        errors.append("frontmatter: invalid name %r" % (name,))
    elif name != skill_dir.name:
        errors.append("frontmatter: name %r != directory %r" % (name, skill_dir.name))
    desc = fm.get("description")
    if not isinstance(desc, str) or not 1 <= len(desc) <= 1024:
        errors.append("frontmatter: description must be a string of 1-1024 characters")
    comp = fm.get("compatibility")
    if comp is not None and (not isinstance(comp, str) or not 1 <= len(comp) <= 500):
        errors.append("frontmatter: compatibility must be a string of 1-500 characters")
    meta = fm.get("metadata")
    if meta is not None and not (
        isinstance(meta, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in meta.items())
    ):
        errors.append("frontmatter: metadata must map strings to strings")
    return errors


def resolve_inside(base, target, root):
    path = (base / target).resolve()
    try:
        path.relative_to(root.resolve())
    except ValueError:
        return None
    return path


def check_markdown_links(md, root):
    errors = []
    text = TICK_RE.sub("", strip_fences(md.read_text(encoding="utf-8")))
    targets = MD_LINK_RE.findall(text) + IMG_SRC_RE.findall(text)
    for target in targets:
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
            continue
        rel = target.split("#", 1)[0]
        path = resolve_inside(md.parent, rel, root)
        if path is None:
            errors.append("%s: link escapes the repository: %s" % (md, target))
        elif not path.exists():
            errors.append("%s: broken link: %s" % (md, target))
    return errors


def check_plain_paths(md, skill_dir):
    """Inline-code paths ending in .md must resolve inside the skill."""
    errors = []
    text = strip_fences(md.read_text(encoding="utf-8"))
    for token in TICK_RE.findall(text):
        if not token.endswith(".md") or " " in token or token in WELL_KNOWN:
            continue
        candidates = [skill_dir / token, skill_dir / "references" / token, md.parent / token]
        found = False
        for cand in candidates:
            path = resolve_inside(Path("."), cand, skill_dir)
            if path is not None and path.is_file():
                found = True
                break
        if not found:
            errors.append("%s: path in code span does not resolve: %s" % (md, token))
    return errors


def find_repo_root(path):
    resolved = path.resolve()
    start = resolved if resolved.is_dir() else resolved.parent
    for parent in [start] + list(start.parents):
        if (parent / ".git").exists():
            return parent
    return Path.cwd().resolve()


def check_skill(skill_dir):
    skill_dir = Path(skill_dir)
    errors = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return ["missing SKILL.md"]
    refs_dir = skill_dir / "references"
    for path in sorted(skill_dir.rglob("*")):
        rel = path.relative_to(skill_dir)
        if path.is_symlink():
            errors.append("symlink in skill: %s" % path)
        elif path.is_dir():
            if rel != Path("references"):
                if rel.parts[0] == "references":
                    errors.append("references/ must be one level deep: %s" % path)
                else:
                    errors.append("unexpected directory in skill: %s" % path)
        elif path.is_file():
            if path.suffix != ".md":
                errors.append("non-markdown file in skill: %s" % path)
            elif rel != Path("SKILL.md") and not (len(rel.parts) == 2 and rel.parts[0] == "references"):
                errors.append("unexpected file in skill: %s" % path)
    text = skill_md.read_text(encoding="utf-8")
    if len(text.splitlines()) > MAX_SKILL_LINES:
        errors.append("SKILL.md exceeds %d lines" % MAX_SKILL_LINES)
    errors += check_frontmatter(skill_dir, text)
    refs = sorted(refs_dir.glob("*.md")) if refs_dir.is_dir() else []
    for ref in refs:
        if len(ref.read_text(encoding="utf-8").splitlines()) > MAX_REF_LINES:
            errors.append("reference exceeds %d lines: %s" % (MAX_REF_LINES, ref.name))
        pat = r"(?<![A-Za-z0-9._-])%s(?![A-Za-z0-9._-])" % re.escape(ref.name)
        if not re.search(pat, text):
            errors.append("reference not listed in SKILL.md: %s" % ref.name)
    all_mds = [p for p in sorted(skill_dir.rglob("*.md")) if not p.is_symlink() and p.is_file()]
    for md in all_mds:
        errors += check_markdown_links(md, skill_dir)
        errors += check_plain_paths(md, skill_dir)
        if LINT_WORDS_RE.search(md.read_text(encoding="utf-8")):
            errors.append("%s: lint keyword (curl/wget/sudo/pipe-to-shell); review by hand" % md)
    return errors


def check_changelog_version(skill_dir, changelog_path):
    skill_md = Path(skill_dir) / "SKILL.md"
    if not skill_md.is_file():
        return []
    try:
        fm = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    except Exception:
        return []
    meta = fm.get("metadata")
    version = meta.get("version") if isinstance(meta, dict) else None
    if not isinstance(version, str):
        return []
    changelog = Path(changelog_path)
    if not changelog.is_file():
        return ["changelog not found: %s" % changelog]
    m = CHANGELOG_VER_RE.search(changelog.read_text(encoding="utf-8"))
    if not m:
        return ["changelog has no version heading: %s" % changelog]
    if m.group(1) != version:
        return ["version mismatch: SKILL.md metadata.version %r != %s top heading %r" % (version, changelog, m.group(1))]
    return []


def skill_stats(skill_dir):
    skill_dir = Path(skill_dir)
    rows = []
    total_bytes = 0
    total_lines = 0
    files = sorted(
        [p for p in skill_dir.rglob("*.md") if not p.is_symlink() and p.is_file()],
        key=lambda p: (0 if p.name == "SKILL.md" else 1, str(p)),
    )
    for path in files:
        raw = path.read_bytes()
        nbytes = len(raw)
        nlines = len(raw.decode("utf-8").splitlines())
        total_bytes += nbytes
        total_lines += nlines
        rows.append((str(path.relative_to(skill_dir)), nlines, nbytes, round(nbytes / 4)))
    return rows, total_lines, total_bytes, round(total_bytes / 4)


def main(argv):
    parser = argparse.ArgumentParser(description="Structural lint for the Kanso skill.")
    parser.add_argument("--stats", action="store_true", help="Print file line/byte/estimated-token stats.")
    parser.add_argument("--changelog", help="Verify SKILL.md metadata.version matches the top heading in CHANGELOG.")
    parser.add_argument("skill_dir", help="Path to the skill directory.")
    parser.add_argument("extra", nargs="*", help="Extra Markdown files or directories to link-check.")
    args = parser.parse_args(argv)

    skill_dir = Path(args.skill_dir)
    errors = check_skill(skill_dir)
    if args.changelog:
        errors += check_changelog_version(skill_dir, args.changelog)
    for extra in args.extra:
        extra = Path(extra)
        root = find_repo_root(extra)
        files = sorted(extra.rglob("*.md")) if extra.is_dir() else [extra]
        for md in files:
            errors += check_markdown_links(md, root)
    if args.stats and skill_dir.is_dir():
        rows, tlines, tbytes, ttok = skill_stats(skill_dir)
        for rel, nlines, nbytes, ntok in rows:
            print("STATS %-32s %4d lines %6d bytes ~%4d tokens (est)" % (rel, nlines, nbytes, ntok))
        print("STATS %-32s %4d lines %6d bytes ~%4d tokens (est)" % ("TOTAL", tlines, tbytes, ttok))
    for err in errors:
        print("FAIL", err)
    print("%d problem(s)" % len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
