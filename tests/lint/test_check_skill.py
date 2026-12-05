"""Tests for the structural lint, using throwaway skills built in temp dirs."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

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
        self.assertTrue(any("lint keyword" in e for e in errors), errors)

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


if __name__ == "__main__":
    unittest.main()
