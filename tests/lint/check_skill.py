"""Structural lint for the Kanso skill (development and CI only, never installed).

This checks shape and consistency. It is not a security scanner: it cannot
tell whether instructions are safe, and keyword matches are only a lint.

Fail closed: the directory structure is checked with lstat before any file is
opened. Symlinks, FIFOs, sockets, devices and other special files are errors,
and no content is read while any structure error exists. Files are opened only
after an lstat confirms a regular file, with O_NOFOLLOW and O_NONBLOCK.

Usage: python3 check_skill.py [--stats] [--changelog PATH] SKILL_DIR [EXTRA_MARKDOWN_FILE ...]
Extra files get Markdown-link and local <img> checks only.
"""
import argparse
import os
import re
import stat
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


class UnsafeRead(Exception):
    pass


def read_text(path):
    """Read a regular, non-symlink UTF-8 file, or raise UnsafeRead."""
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            raise UnsafeRead("not a regular file: %s" % path)
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                raise UnsafeRead("not a regular file: %s" % path)
            return fh.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise UnsafeRead("unreadable: %s (%s)" % (path, exc.__class__.__name__))


def kind(path):
    mode = os.lstat(path).st_mode
    if stat.S_ISLNK(mode):
        return "symlink"
    if stat.S_ISDIR(mode):
        return "dir"
    if stat.S_ISREG(mode):
        return "file"
    return "special"


def scan_structure(skill_dir):
    """Validate the skill layout using lstat only. Returns (errors, markdown files)."""
    skill_dir = Path(skill_dir)
    errors, files = [], []
    try:
        top = kind(skill_dir)
    except OSError:
        return ["missing skill directory: %s" % skill_dir], files
    if top != "dir":
        return ["skill path is a %s, not a directory: %s" % (top, skill_dir)], files
    stack = [skill_dir]
    while stack:
        current = stack.pop()
        try:
            names = sorted(os.listdir(current))
        except OSError as exc:
            errors.append("unreadable directory: %s (%s)" % (current, exc.__class__.__name__))
            continue
        for name in names:
            path = current / name
            rel = path.relative_to(skill_dir)
            try:
                k = kind(path)
            except OSError:
                errors.append("unreadable entry: %s" % path)
                continue
            if k == "symlink":
                errors.append("symlink in skill: %s" % path)
            elif k == "special":
                errors.append("special file (FIFO, socket, or device) in skill: %s" % path)
            elif k == "dir":
                if rel == Path("references"):
                    stack.append(path)
                elif rel.parts[0] == "references":
                    errors.append("references/ must be one level deep: %s" % path)
                else:
                    errors.append("unexpected directory in skill: %s" % path)
            else:
                if path.suffix != ".md":
                    errors.append("non-markdown file in skill: %s" % path)
                elif rel != Path("SKILL.md") and not (len(rel.parts) == 2 and rel.parts[0] == "references"):
                    errors.append("unexpected file in skill: %s" % path)
                else:
                    files.append(path)
    if not (skill_dir / "SKILL.md") in files and not any("SKILL.md" in e for e in errors):
        errors.append("missing SKILL.md")
    return errors, files


def markdown_files(extra):
    """Yield (path, error) for Markdown files under an extra path without following links."""
    extra = Path(extra)
    try:
        k = kind(extra)
    except OSError:
        yield extra, "not found: %s" % extra
        return
    if k == "file":
        yield extra, None
        return
    if k != "dir":
        yield extra, "not a regular file or directory (%s): %s" % (k, extra)
        return
    for dirpath, dirnames, filenames in os.walk(extra, followlinks=False):
        for name in sorted(dirnames + filenames):
            path = Path(dirpath) / name
            k = kind(path)
            if k in ("symlink", "special"):
                yield path, "%s skipped, not opened: %s" % (k, path)
        dirnames[:] = sorted(d for d in dirnames if kind(Path(dirpath) / d) == "dir")
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.suffix == ".md" and kind(path) == "file":
                yield path, None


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
    try:
        text = TICK_RE.sub("", strip_fences(read_text(md)))
    except UnsafeRead as exc:
        return [str(exc)]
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
    text = strip_fences(read_text(md))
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
    errors, files = scan_structure(skill_dir)
    if errors:
        return errors  # fail closed: read nothing from an invalid structure
    try:
        return check_contents(skill_dir, files)
    except UnsafeRead as exc:
        return [str(exc)]


def check_contents(skill_dir, files):
    errors = []
    text = read_text(skill_dir / "SKILL.md")
    if len(text.splitlines()) > MAX_SKILL_LINES:
        errors.append("SKILL.md exceeds %d lines" % MAX_SKILL_LINES)
    errors += check_frontmatter(skill_dir, text)
    for ref in [f for f in files if f.parent.name == "references"]:
        if len(read_text(ref).splitlines()) > MAX_REF_LINES:
            errors.append("reference exceeds %d lines: %s" % (MAX_REF_LINES, ref.name))
        pat = r"(?<![A-Za-z0-9._-])%s(?![A-Za-z0-9._-])" % re.escape(ref.name)
        if not re.search(pat, text):
            errors.append("reference not listed in SKILL.md: %s" % ref.name)
    for md in files:
        errors += check_markdown_links(md, skill_dir)
        errors += check_plain_paths(md, skill_dir)
        if LINT_WORDS_RE.search(read_text(md)):
            errors.append("%s: lint keyword (curl/wget/sudo/pipe-to-shell); review by hand" % md)
    return errors


def check_changelog_version(skill_dir, changelog_path):
    skill_md = Path(skill_dir) / "SKILL.md"
    try:
        fm = parse_frontmatter(read_text(skill_md))
    except Exception:
        return []
    meta = fm.get("metadata")
    version = meta.get("version") if isinstance(meta, dict) else None
    if not isinstance(version, str):
        return []
    changelog = Path(changelog_path)
    try:
        changelog_text = read_text(changelog)
    except UnsafeRead:
        return ["changelog missing or not a regular file: %s" % changelog]
    m = CHANGELOG_VER_RE.search(changelog_text)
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
    errors, files = scan_structure(skill_dir)
    if errors:
        return [], 0, 0, 0
    files.sort(key=lambda p: (0 if p.name == "SKILL.md" else 1, str(p)))
    for path in files:
        text = read_text(path)
        nbytes = len(text.encode("utf-8"))
        nlines = len(text.splitlines())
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
    if args.changelog and not errors:
        errors += check_changelog_version(skill_dir, args.changelog)
    for extra in args.extra:
        root = find_repo_root(Path(extra))
        for md, problem in markdown_files(extra):
            if problem:
                errors.append(problem)
            else:
                errors += check_markdown_links(md, root)
    if args.stats and not errors:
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
