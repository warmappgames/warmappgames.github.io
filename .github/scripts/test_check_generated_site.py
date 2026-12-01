import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CHECKER = Path(__file__).with_name("check-generated-site.py")


class GeneratedSiteTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.site = Path(directory.name)
        for name in (
            "content/pages/privacy-policy/index.html",
            "content/pages/terms-of-use/index.html",
            "assets/css/studio.css",
            "assets/new screenshot.webp",
        ):
            path = self.site / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("content")
        (self.site / "index.html").write_text(
            '<img src="/games/assets/new%20screenshot.webp?v=2">'
            '<img src="https://external.example/remote.webp">'
        )

    def check(self):
        return subprocess.run(
            [sys.executable, CHECKER, self.site, "https://studio.example/games/"],
            capture_output=True, text=True,
        )

    def test_intact_site_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_screenshot_fails_with_its_path(self):
        (self.site / "assets/new screenshot.webp").unlink()
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("new screenshot.webp", result.stderr)

    def test_empty_legal_page_or_stylesheet_fails(self):
        for name in (
            "content/pages/privacy-policy/index.html",
            "content/pages/terms-of-use/index.html",
            "assets/css/studio.css",
        ):
            with self.subTest(name=name):
                path = self.site / name
                path.write_bytes(b"")
                result = self.check()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(name, result.stderr)
                path.write_text("content")


if __name__ == "__main__":
    unittest.main()
