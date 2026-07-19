import json
import re
import unittest
from pathlib import Path


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "template.schema.json"


class TemplateIdentitySchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        metadata = schema["properties"]["metadata"]["properties"]
        cls.id_pattern = re.compile(metadata["id"]["pattern"])
        cls.version_pattern = re.compile(metadata["version"]["pattern"])

    def test_template_ids_are_safe_slugs(self):
        self.assertIsNotNone(self.id_pattern.fullmatch("social-research"))
        self.assertIsNone(self.id_pattern.fullmatch("../social-research"))
        self.assertIsNone(self.id_pattern.fullmatch("Social Research"))

    def test_versions_follow_semver(self):
        self.assertIsNotNone(self.version_pattern.fullmatch("1.2.3"))
        self.assertIsNotNone(self.version_pattern.fullmatch("1.2.3-rc.1"))
        self.assertIsNotNone(self.version_pattern.fullmatch("1.2.3-alpha.0+build.7"))
        self.assertIsNone(self.version_pattern.fullmatch("latest"))
        self.assertIsNone(self.version_pattern.fullmatch("1.2"))
        self.assertIsNone(self.version_pattern.fullmatch("1.2.3-01"))
        self.assertIsNone(self.version_pattern.fullmatch("1.2.3-alpha.01"))


if __name__ == "__main__":
    unittest.main()
