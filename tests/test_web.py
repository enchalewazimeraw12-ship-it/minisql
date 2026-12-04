import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from minisql.compiler import load_catalog
from web import render_results


class TestBrowserResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = load_catalog(str(ROOT / "data" / "sample_db.json"))

    def test_query_results_render_as_html(self):
        result = render_results(
            "SELECT name, salary FROM employees WHERE id >= 9 ORDER BY id;",
            self.catalog,
        )
        self.assertIn("<td>Enchalew</td>", result)
        self.assertIn("<td>5000</td>", result)
        self.assertIn("<td>Helen</td>", result)

    def test_result_values_are_html_escaped(self):
        result = render_results("SELECT '<script>' FROM departments;", self.catalog)
        self.assertIn("&lt;script&gt;", result)
        self.assertNotIn("<script>", result)

    def test_query_errors_are_displayed(self):
        result = render_results("SELECT * FROM missing_table;", self.catalog)
        self.assertIn("Query errors", result)
        self.assertIn("missing_table", result)


if __name__ == "__main__":
    unittest.main()
