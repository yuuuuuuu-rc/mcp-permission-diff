from pathlib import Path
import json
import unittest

from mcp_permission_diff.allowlist import apply_allowlist, load_allowlist
from mcp_permission_diff.diff import changes_to_json, compare_paths
from mcp_permission_diff.extractor import extract_path


ROOT = Path(__file__).resolve().parents[1]


class PermissionDiffTests(unittest.TestCase):
    def test_extracts_capabilities(self) -> None:
        caps = extract_path(ROOT / "examples" / "after")
        self.assertIn("command_execution", caps.values)
        self.assertIn("secret_access", caps.values)
        self.assertIn("network_access", caps.values)

    def test_compare_reports_added_risks(self) -> None:
        changes = compare_paths(ROOT / "examples" / "before", ROOT / "examples" / "after")
        capabilities = {change.capability for change in changes}
        self.assertIn("command_execution", capabilities)
        self.assertIn("secret_access", capabilities)
        self.assertIn("network_access", capabilities)
        self.assertIn("filesystem_write", capabilities)

    def test_json_output_is_valid(self) -> None:
        changes = compare_paths(ROOT / "examples" / "before", ROOT / "examples" / "after")
        data = json.loads(changes_to_json(changes))
        self.assertTrue(data)
        self.assertTrue(all("capability" in item for item in data))

    def test_allowlist_filters_reviewed_change(self) -> None:
        changes = compare_paths(ROOT / "examples" / "before", ROOT / "examples" / "after")
        rules = load_allowlist(ROOT / "examples" / "allowlist.json")
        filtered = apply_allowlist(changes, rules)
        self.assertLess(len(filtered), len(changes))
        self.assertNotIn("network_access", {change.capability for change in filtered})


if __name__ == "__main__":
    unittest.main()
