from pipeline import *
import unittest


class Tests(unittest.TestCase):
    def test_data(self):
        events = json.loads(file.read_text())["events"]
        self.assertTrue(events and all(map(valid, events)))
        self.assertEqual(len(events), len({x["id"] for x in events}))
        self.assertFalse(valid(dict(events[0], ticket="javascript:alert(1)")))

    def test_merge(self):
        e = dict(title="Live!", start="2027", venue="Gretchen")
        self.assertEqual(len(merge([e, dict(e, title="live", cancelled=True)])), 1)
        self.assertTrue(e["cancelled"])

    def test_cancel(self):
        r = httpx.Response(
            200,
            text='<a href="#e"><h2>Abgesagt!</h2></a><div id="e" data-event-date="2027-01-01"><div class="event-facts"><p>Doors 19h / Show 20h</p></div></div>',
        )
        e = next(parse(dict(kind="schoko", url="https://example.com/"), r))
        self.assertTrue(e["cancelled"] and "20:00" in e["start"])

    def test_doors_not_date(self):
        r = httpx.Response(
            200,
            text='<div class="gig"><div class="date">Sa. 02.01.2027 Doors: 23.00</div><div class="title"><h2><a href="/abc">Live</a></h2></div></div>',
        )
        event = next(parse(dict(kind="gretchen", url="https://example.com/"), r))
        self.assertTrue(event["doors"])
        self.assertEqual(event["start"], "2027-01-02T23:00:00+01:00")

    def test_outage_retains_data(self):
        from unittest.mock import patch

        before = file.read_bytes()
        with patch("pipeline.fetch", side_effect=ValueError("simulated outage")):
            with self.assertRaises(RuntimeError):
                run()
        self.assertEqual(before, file.read_bytes())

    def test_archive_and_update(self):
        import tempfile, contextlib
        from unittest.mock import patch

        row = json.loads(file.read_text())["events"][0]
        old = dict(row, id="expired", start="2020-01-01T22:00:00+01:00")
        with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
            file.parent.mkdir()
            file.write_text(json.dumps(dict(events=[row, old])))
            Path("sources.json").write_text('[{"name":"test","kind":"schoko"}]')
            new = dict(row, title="New title", start="2099-01-01T22:00:00+01:00")
            with patch("pipeline.fetch", return_value=[new]):
                run()
            self.assertIn("expired", json.loads(Path("archive.json").read_text()))
            self.assertIn("changed", json.loads(file.read_text())["events"][0])

    def test_audio_metadata(self):
        from scout import audio_links

        html = BeautifulSoup(
            '<a href="https://soundcloud.com/example/sample"></a><iframe src="https://www.youtube.com/embed/abcdefghijk"></iframe><a href="https://open.spotify.com.fake/artist/123"></a>',
            "html.parser",
        )
        self.assertEqual(set(audio_links(html)), {"YouTube", "SoundCloud"})

    def test_discovered_source(self):
        from unittest.mock import patch
        from scout import schema_events

        doc = BeautifulSoup(
            '<script type="application/ld+json">{"@type":"MusicEvent","name":"Live","startDate":"2027-01-03T22:00:00","performer":{"name":"Sample DJ"}}</script>',
            "html.parser",
        )
        with patch("scout.external", return_value=doc):
            row = next(
                schema_events(
                    dict(homepage="https://example.org/", center=[50, 8], channel="1"),
                    TZ,
                    genre,
                )
            )
            self.assertEqual(row["artists"], ["Sample DJ"])

    def test_eventbrite_index(self):
        from websearch import parse_hit

        city = dict(name="Frankfurt am Main", center=[50.1167, 8.68333])
        hits = json.loads(Path("search_seed.json").read_text())
        rows = [parse_hit(h, city, TZ, genre) for h in hits]
        self.assertTrue(all(valid(e) for e in rows))
        self.assertEqual(rows[1]["start"], "2027-01-09T22:00:00+01:00")
        self.assertIsNone(
            parse_hit(dict(hits[0], title="Party ohne Datum"), city, TZ, genre)
        )
        self.assertIsNone(
            parse_hit(dict(hits[0], url="https://example.com/"), city, TZ, genre)
        )
        self.assertIsNone(parse_hit(hits[0], dict(city, name="Hamburg"), TZ, genre))

    def test_independent_directory(self):
        from unittest.mock import patch
        from openvenues import refresh

        directory = {}
        with patch("openvenues.osm", side_effect=TimeoutError()), patch(
            "openvenues.wiki",
            return_value=[("Testclub", "https://example.org/", "Club")],
        ):
            rows = list(refresh(directory, [], now))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Testclub")
        with patch("openvenues.osm", side_effect=TimeoutError()), patch(
            "openvenues.wiki", side_effect=TimeoutError()
        ):
            self.assertTrue(list(refresh(directory, [], now + timedelta(days=1))))
