"""Structural lint for the Kanso skill (development and CI only, never installed).

This checks shape and consistency. It is not a security scanner: it cannot
tell whether instructions are safe, and keyword matches are only a lint.

Usage: python3 check_skill.py SKILL_DIR [EXTRA_MARKDOWN_FILE ...]
Extra files get Markdown-link checks only.
"""
import re
import sys
from pathlib import Path

import yaml

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
ALLOWED_KEYS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
WELL_KNOWN = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "README.md", "CONTRIBUTING.md", "SECURITY.md"}
MAX_SKILL_LINES = 250
FENCE_RE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.S | re.M)
MD_LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
TICK_RE = re.compile(r"`([^`\n]+)`")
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
    text = strip_fences(md.read_text(encoding="utf-8"))
    for target in MD_LINK_RE.findall(text):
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


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    skill_dir = Path(argv[0])
    errors = check_skill(skill_dir)
    for extra in argv[1:]:
        extra = Path(extra)
        root = find_repo_root(extra)
        files = sorted(extra.rglob("*.md")) if extra.is_dir() else [extra]
        for md in files:
            errors += check_markdown_links(md, root)
    for err in errors:
        print("FAIL", err)
    print("%d problem(s)" % len(errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
