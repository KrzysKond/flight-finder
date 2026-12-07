import json
import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent / "skills" / "flight-finder"
SKILL_MD = SKILL_DIR / "SKILL.md"


class TestSkillCompliance(unittest.TestCase):
    def test_skill_md_exists_and_under_500_lines(self):
        self.assertTrue(SKILL_MD.is_file(), "SKILL.md must exist")
        lines = SKILL_MD.read_text(encoding="utf-8").splitlines()
        self.assertLess(len(lines), 500, f"SKILL.md has {len(lines)} lines; must stay under 500 lines.")

    def test_frontmatter_meets_agentskills_spec(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(m, "SKILL.md must begin with YAML frontmatter")
        fm = m.group(1)
        name_m = re.search(r"^name:\s*([a-z0-9-]+)\s*$", fm, re.M)
        self.assertIsNotNone(name_m, "Frontmatter must include lowercase hyphenated name")
        self.assertEqual(name_m.group(1), SKILL_DIR.name, "Skill name must match parent directory name")
        self.assertLessEqual(len(name_m.group(1)), 64)

        desc_m = re.search(r"^description:\s*(.+?)(?=\n[a-z-]+:|\Z)", fm, re.M | re.S)
        self.assertIsNotNone(desc_m, "Frontmatter must include description")
        desc_clean = re.sub(r"\s+", " ", desc_m.group(1).lstrip(">-")).strip()
        self.assertGreater(len(desc_clean), 40)
        self.assertLessEqual(len(desc_clean), 1024)
        self.assertFalse(desc_clean.lower().startswith("i "))
        self.assertFalse(desc_clean.lower().startswith("you "))

    def test_no_bare_relative_script_invocations_or_tmp_files_in_skill_md(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"python3\s+scripts/", text),
            "SKILL.md must resolve scripts via <SKILL_DIR>/scripts/, never bare `python3 scripts/`.",
        )
        self.assertNotIn("/tmp/", text, "SKILL.md must not instruct writing temp files to /tmp/.")

    def test_all_markdown_links_exist_and_one_level_deep(self):
        text = SKILL_MD.read_text(encoding="utf-8")
        for _label, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text):
            if target.startswith(("http://", "https://", "#")):
                continue
            self.assertNotIn("\\", target, f"Windows backslash found in link: {target}")
            resolved = SKILL_DIR / target
            self.assertTrue(resolved.exists(), f"Broken relative link in SKILL.md: {target}")
            parts = Path(target).parts
            self.assertLessEqual(len(parts), 2, f"Reference link must be at most 1 directory deep: {target}")

    def test_airports_dataset_full_referential_and_bounds_integrity(self):
        data = json.loads((SKILL_DIR / "assets" / "airports_hubs.json").read_text(encoding="utf-8"))
        airports = data["airports"]
        for iata, meta in airports.items():
            self.assertEqual(len(iata), 3)
            self.assertTrue(iata.isalpha() and iata.isupper())
            for req in ("name", "city", "country", "region", "lat", "lon", "tier", "transfer_eur", "transfer_min"):
                self.assertIn(req, meta, f"Missing {req} in airport {iata}")
            self.assertTrue(-90.0 <= meta["lat"] <= 90.0, f"Invalid lat for {iata}")
            self.assertTrue(-180.0 <= meta["lon"] <= 180.0, f"Invalid lon for {iata}")
            self.assertGreaterEqual(meta["transfer_eur"], 0.0)
            self.assertGreaterEqual(meta["transfer_min"], 0)

        for curr, rate in data["metadata"]["approx_fx_to_eur"].items():
            self.assertEqual(len(curr), 3)
            self.assertGreater(rate, 0.0)

        for section in ("city_code_aliases", "metro_clusters", "regional_aliases", "positioning_hubs_by_destination_region"):
            for group_name, members in data[section].items():
                self.assertTrue(len(members) >= 1, f"{section}.{group_name} is empty")
                for code in members:
                    self.assertIn(code, airports, f"{section}.{group_name} references unknown airport '{code}'")

        for code in data["business_positioning_hubs"]:
            self.assertIn(code, airports, f"business_positioning_hubs references unknown airport '{code}'")

        for code in data["charter_destinations"]:
            self.assertIn(code, airports, f"charter_destinations references unknown airport '{code}'")


if __name__ == "__main__":
    unittest.main()
