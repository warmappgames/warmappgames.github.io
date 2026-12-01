import subprocess
import tempfile
import unittest
from pathlib import Path


VALIDATOR = Path(__file__).with_name("validate-app-ads.rb")


class AppAdsDomainTest(unittest.TestCase):
    def validate(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "app-ads.txt"
            path.write_text(content, encoding="utf-8")
            return subprocess.run(
                ["ruby", VALIDATOR, path], capture_output=True, text=True,
            )

    def test_numeric_top_level_domains_fail(self):
        for domain in ("abc.123", "abc.123.", "123.456", "192.168.1.1"):
            with self.subTest(domain=domain):
                result = self.validate(f"{domain}, seller, DIRECT\n")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("advertising system must be a DNS domain name", result.stdout)

    def test_supported_domain_forms_pass(self):
        for domain in (
            "example.com", "EXAMPLE.COM", "xn--bcher-kva.de",
            "example.xn--p1ai", "123.example.com", "123.com", "example.com.",
        ):
            with self.subTest(domain=domain):
                result = self.validate(f"{domain}, seller, DIRECT\n")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_seller_id_case_variants_remain_review_warnings(self):
        result = self.validate(
            "example.com, Seller, DIRECT\nexample.com, seller, DIRECT\n"
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("::warning", result.stdout)
        self.assertIn("0 duplicate groups", result.stdout)


if __name__ == "__main__":
    unittest.main()
