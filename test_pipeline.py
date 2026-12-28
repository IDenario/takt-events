import json, unittest
from unittest.mock import patch
import pipeline as p


class FeedTests(unittest.TestCase):
    def test_feed(self):
        feed = json.loads(p.file.read_text())
        self.assertEqual(
            set(p.sources),
            {"Eventbrite", "Xceed", "Songkick", "WasGehtApp", "Frankfurt-Tipp"},
        )
        rows = feed["events"]
        self.assertTrue(rows)
        self.assertEqual(len(rows), len({e["id"] for e in rows}))
        for e in rows:
            self.assertTrue(p.valid(e))
            self.assertIn(e["source"], [*p.sources, "Spielstätten"])
            self.assertTrue(set(e.get("listen", {})) <= set(e.get("artists", [])))
            self.assertTrue(e["category"])

    def test_artist(self):
        src = dict(
            url="https://xceed.me/de/berlin/events",
            city="Berlin",
            center=[52, 13],
            fallback="Club",
        )
        x = dict(
            name="Night",
            url="/de/berlin/event/example",
            startDate="2027-01-03",
            mainAct=dict(
                name="A",
                genre=["Schranz"],
                sameAs=["https://soundcloud.com/act", "https://bad.example/x"],
            ),
        )
        e = p.event(x, src, {})
        self.assertEqual(e["genre"], "Electronic")
        self.assertTrue(e["dateOnly"])
        self.assertEqual(e["listen"], {"A": "https://soundcloud.com/act"})
        x["performer"] = [dict(name="B")]
        self.assertEqual(p.event(x, src, {})["artists"], ["B"])
        x["url"] = "https://example.com/x"
        self.assertIsNone(p.event(x, src, {}))

    def test_no_title_lookup(self):
        with patch("pipeline.track") as lookup:
            p.listening([dict(title="Party")], [])
            lookup.assert_not_called()

    def test_time(self):
        html = """"results":[{"id":"123","start_time":"21:00","start_date":"2027-02-01"}]
  <script type="application/ld+json">{"itemListElement":[{"item":{"name":"Test","startDate":"2027-02-01","url":"/e/name-123"}}]}</script>"""
        e = next(p.parse("Eventbrite", p.sources["Eventbrite"][0], html))
        self.assertIn("T21:00", e["start"])
