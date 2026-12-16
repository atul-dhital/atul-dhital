import unittest
from xml.etree import ElementTree
from update_metrics import summarize, render_svg


class MetricsTests(unittest.TestCase):
    def test_public_only_and_profile_exclusion(self):
        data = [
            {"name": "one", "visibility": "public", "language": "C#"},
            {"name": "two", "visibility": "public", "language": "Python", "fork": True},
            {"name": "private", "visibility": "private", "language": "Secret"},
            {"name": "atul-dhital", "visibility": "public", "language": "Python"},
            {"name": "other", "visibility": "public", "owner": {"login": "other"}},
        ]
        self.assertEqual(summarize(data), {
            "total": 2, "originals": 1, "forks": 1, "languages": [("C#", 1)]
        })

    def test_language_grouping(self):
        data = [{"name": str(i), "visibility": "public", "language": s}
                for i, s in enumerate(["A", "B", "C", "D", "E", "F", "G"])]
        out = summarize(data)
        self.assertEqual(out["languages"][-1], ("Other", 2))
        self.assertEqual(sum(n for _, n in out["languages"]), out["originals"])

    def test_svg_is_valid_xml_and_escaped(self):
        svg = render_svg({"total": 1, "originals": 1, "forks": 0,
                          "languages": [("A&B <C>", 1)]}, "2026-12-16")
        ElementTree.fromstring(svg)
        self.assertIn("A&amp;B &lt;C&gt;", svg)

    def test_empty(self):
        svg = render_svg(summarize([]), "2026-12-16")
        ElementTree.fromstring(svg)
        self.assertIn("No original public repositories yet.", svg)


if __name__ == "__main__":
    unittest.main()
