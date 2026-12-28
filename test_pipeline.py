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
