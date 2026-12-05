"""Tests for the structural lint, using throwaway skills built in temp dirs."""
import builtins
import contextlib
import io
import os
import signal
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_skill  # noqa: E402

GOOD = """---
name: demo
description: A demo skill.
metadata:
  version: "1"
---
# Demo
See `references/a.md` and [a](references/a.md).
"""


def make(tmp, skill=GOOD, refs=None):
    root = Path(tmp) / "demo"
    (root / "references").mkdir(parents=True)
    (root / "SKILL.md").write_text(skill, encoding="utf-8")
    for name, body in (refs if refs is not None else {"a.md": "# A\n"}).items():
        (root / "references" / name).write_text(body, encoding="utf-8")
    return root


class LintTests(unittest.TestCase):
    def run_check(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            return check_skill.check_skill(make(tmp, **kw))

    def assert_fails(self, needle, **kw):
        errors = self.run_check(**kw)
        self.assertTrue(any(needle in e for e in errors), errors)

    def test_valid_skill_passes(self):
        self.assertEqual(self.run_check(), [])

    def test_bad_name(self):
        self.assert_fails("invalid name", skill=GOOD.replace("name: demo", "name: Demo--x"))

    def test_name_directory_mismatch(self):
        self.assert_fails("!= directory", skill=GOOD.replace("name: demo", "name: other"))

    def test_unknown_key(self):
        self.assert_fails("unexpected key", skill=GOOD.replace("metadata:", "extra: 1\nmetadata:"))

    def test_metadata_must_be_strings(self):
        self.assert_fails("metadata", skill=GOOD.replace('version: "1"', "version: 1"))

    def test_description_too_long(self):
        self.assert_fails("description", skill=GOOD.replace("A demo skill.", "x" * 1025))

    def test_malformed_yaml(self):
        self.assert_fails("frontmatter", skill="---\nname: [unclosed\n---\n")

    def test_too_many_lines(self):
        self.assert_fails("exceeds", skill=GOOD + "\n" * 260)

    def test_broken_markdown_link(self):
        self.assert_fails("broken link", skill=GOOD + "[x](references/missing.md)\n")

    def test_broken_plain_path(self):
        self.assert_fails("does not resolve", skill=GOOD + "Also `references/missing.md`.\n")

    def test_plain_path_in_code_fence_is_ignored(self):
        body = GOOD + "```\n`references/missing.md`\n```\n"
        self.assertEqual(self.run_check(skill=body), [])

    def test_link_escaping_skill_dir(self):
        self.assert_fails("escapes", skill=GOOD + "[x](../../etc/passwd)\n")

    def test_unlisted_reference(self):
        self.assert_fails("not listed", refs={"a.md": "#\n", "b.md": "#\n"})

    def test_non_markdown_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make(tmp)
            (root / "run.sh").write_text("echo hi\n")
            errors = check_skill.check_skill(root)
        self.assertTrue(any("non-markdown" in e for e in errors), errors)

    def test_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make(tmp)
            os.symlink("/etc/hostname", str(root / "references" / "link.md"))
            errors = check_skill.check_skill(root)
        self.assertTrue(any("symlink" in e for e in errors), errors)

    def test_lint_keyword_flagged(self):
        self.assert_fails("lint keyword", skill=GOOD + "run curl now\n")

    def test_extra_markdown_in_skill_root_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make(tmp)
            (root / "extra.md").write_text("# Extra\nrun curl now\n")
            errors = check_skill.check_skill(root)
        self.assertTrue(any("unexpected file" in e for e in errors), errors)
        # Fail closed: the rejected file's contents are not read, so no keyword finding.
        self.assertFalse(any("lint keyword" in e for e in errors), errors)

    def test_unexpected_subdir_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make(tmp)
            (root / "sub").mkdir()
            (root / "sub" / "x.md").write_text("# X\n")
            errors = check_skill.check_skill(root)
        self.assertTrue(any("unexpected directory" in e for e in errors), errors)

    def test_unlisted_reference_substring_not_matched(self):
        body = GOOD.replace("a.md", "extra.md")
        self.assert_fails("not listed", skill=body, refs={"extra.md": "#\n", "a.md": "#\n"})

    def test_reference_too_many_lines(self):
        self.assert_fails("reference exceeds", refs={"a.md": "# A\n" + "\n" * 260})

    def test_markdown_link_in_inline_code_ignored(self):
        body = GOOD + "Literal example: `[x](references/missing.md)`.\n"
        self.assertEqual(self.run_check(skill=body), [])

    def test_broken_html_img_src_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            md = root / "README.md"
            md.write_text('<img src="assets/missing.svg" alt="">\n', encoding="utf-8")
            errors = check_skill.check_markdown_links(md, root)
        self.assertTrue(any("broken link" in e for e in errors), errors)

    def test_changelog_version_match_and_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make(tmp, skill=GOOD.replace('version: "1"', 'version: "0.2.0"'))
            cl = Path(tmp) / "CHANGELOG.md"
            cl.write_text("# Changelog\n\n## 0.2.0 (unreleased)\n", encoding="utf-8")
            self.assertEqual(check_skill.check_changelog_version(root, cl), [])
            cl.write_text("# Changelog\n\n## 0.1.0\n", encoding="utf-8")
            errors = check_skill.check_changelog_version(root, cl)
            self.assertTrue(any("version mismatch" in e for e in errors), errors)

    def test_skill_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make(tmp)
            rows, tlines, tbytes, ttok = check_skill.skill_stats(root)
        self.assertEqual([r[0] for r in rows], ["SKILL.md", "references/a.md"])
        self.assertEqual(tbytes, sum(r[2] for r in rows))
        self.assertGreater(tlines, 0)
        self.assertEqual(ttok, round(tbytes / 4))


@contextlib.contextmanager
def spy_opens():
    """Record every path opened through the usual file-opening entry points."""
    opened = []
    real_open, real_os_open = builtins.open, os.open

    def wrap(real):
        def inner(path, *args, **kwargs):
            if isinstance(path, (str, bytes, os.PathLike)):
                opened.append(os.fsdecode(path))
            return real(path, *args, **kwargs)
        return inner

    with mock.patch.object(builtins, "open", wrap(real_open)), \
            mock.patch.object(io, "open", wrap(real_open)), \
            mock.patch.object(os, "open", wrap(real_os_open)):
        yield opened


class FailClosedTests(unittest.TestCase):
    CANARY = "EXTERNAL-CANARY curl"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = make(self.tmp.name)
        self.ext = Path(self.tmp.name) / "ext"
        self.ext.mkdir()
        (self.ext / "t.md").write_text(self.CANARY, encoding="utf-8")

    def check(self, fn=None):
        """Run a check and return (result, opened paths). Fails fast instead of hanging on a FIFO."""
        signal.signal(signal.SIGALRM, lambda *_: self.fail("validator blocked (opened a FIFO?)"))
        signal.alarm(10)
        try:
            with spy_opens() as opened:
                result = (fn or check_skill.check_skill)(self.root)
        finally:
            signal.alarm(0)
        return result, opened

    def assert_not_opened(self, opened, *needles):
        for path in opened:
            for needle in needles:
                self.assertNotIn(needle, path)

    def test_external_file_symlink_in_references_not_opened(self):
        os.symlink(str(self.ext / "t.md"), str(self.root / "references" / "leak.md"))
        errors, opened = self.check()
        self.assertTrue(any("symlink" in e for e in errors), errors)
        self.assert_not_opened(opened, "leak.md", "ext")
        self.assertFalse(any(self.CANARY in e for e in errors))

    def test_symlinked_skill_md_not_opened(self):
        (self.root / "SKILL.md").unlink()
        os.symlink(str(self.ext / "t.md"), str(self.root / "SKILL.md"))
        errors, opened = self.check()
        self.assertTrue(any("symlink" in e for e in errors), errors)
        self.assert_not_opened(opened, "ext")

    def test_symlinked_directory_not_followed(self):
        os.symlink(str(self.ext), str(self.root / "references" / "sub"))
        errors, opened = self.check()
        self.assertTrue(any("symlink" in e for e in errors), errors)
        self.assert_not_opened(opened, "ext", "t.md")

    def test_symlinked_skill_dir_rejected(self):
        link = Path(self.tmp.name) / "linked-demo"
        os.symlink(str(self.root), str(link))
        self.root = link
        errors, opened = self.check()
        self.assertTrue(any("not a directory" in e for e in errors), errors)
        self.assertEqual([p for p in opened if "SKILL.md" in p], [])

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs mkfifo")
    def test_fifo_rejected_without_opening(self):
        os.mkfifo(str(self.root / "references" / "pipe.md"))
        errors, opened = self.check()
        self.assertTrue(any("special file" in e for e in errors), errors)
        self.assert_not_opened(opened, "pipe.md")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs mkfifo")
    def test_symlink_to_fifo_not_opened(self):
        os.mkfifo(str(self.ext / "pipe"))
        os.symlink(str(self.ext / "pipe"), str(self.root / "references" / "p.md"))
        errors, opened = self.check()
        self.assertTrue(any("symlink" in e for e in errors), errors)
        self.assert_not_opened(opened, "p.md", "pipe")

    def test_invalid_structure_means_no_content_is_read(self):
        (self.root / "references" / "a.md").write_text("# A\nrun curl now\n", encoding="utf-8")
        (self.root / "run.sh").write_text("echo hi\n")
        errors, opened = self.check()
        self.assertTrue(any("non-markdown" in e for e in errors), errors)
        self.assertFalse(any("lint keyword" in e for e in errors), errors)
        self.assertEqual([p for p in opened if p.endswith(".md")], [])

    def test_non_utf8_reported_not_raised(self):
        (self.root / "references" / "a.md").write_bytes(b"\xff\xfe bad")
        errors, _ = self.check()
        self.assertTrue(any("unreadable" in e for e in errors), errors)

    def test_extra_markdown_symlink_not_opened(self):
        docs = Path(self.tmp.name) / "docs"
        docs.mkdir()
        os.symlink(str(self.ext / "t.md"), str(docs / "leak.md"))
        (docs / "ok.md").write_text("# ok\n", encoding="utf-8")
        with spy_opens() as opened:
            problems = [p for _, p in check_skill.markdown_files(docs) if p]
        self.assertTrue(any("symlink" in p for p in problems), problems)
        self.assert_not_opened(opened, "leak.md", "ext")

    def test_extra_directory_symlink_not_descended(self):
        docs = Path(self.tmp.name) / "docs"
        docs.mkdir()
        os.symlink(str(self.ext), str(docs / "linked"))
        with spy_opens() as opened:
            found = list(check_skill.markdown_files(docs))
        self.assertTrue(any(p and "symlink" in p for _, p in found), found)
        self.assertFalse(any(path.name == "t.md" for path, _ in found))
        self.assert_not_opened(opened, "t.md")

    def test_changelog_symlink_not_opened(self):
        link = Path(self.tmp.name) / "CHANGELOG.md"
        os.symlink(str(self.ext / "t.md"), str(link))
        with spy_opens() as opened:
            errors = check_skill.check_changelog_version(self.root, link)
        self.assertTrue(errors, errors)
        self.assert_not_opened(opened, "CHANGELOG.md", "ext")

    def test_main_changelog_skipped_on_invalid_structure(self):
        os.symlink(str(self.ext / "t.md"), str(self.root / "references" / "leak.md"))
        cl = Path(self.tmp.name) / "CHANGELOG.md"
        cl.write_text("# Changelog\n\n## 0.1.0 - 2026-01-01\n", encoding="utf-8")
        with spy_opens() as opened, contextlib.redirect_stdout(io.StringIO()):
            rc = check_skill.main(["--changelog", str(cl), str(self.root)])
        self.assertEqual(rc, 1)
        self.assert_not_opened(opened, "SKILL.md", "CHANGELOG.md", "leak.md", "ext")


if __name__ == "__main__":
    unittest.main()
