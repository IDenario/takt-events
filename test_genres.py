import unittest
from genres import genre, category


class GenreTests(unittest.TestCase):
    def test_family(self):
        for style in [
            "House",
            "Deep House",
            "Techno",
            "Electronic",
            "Elektronik",
            "Schranz",
            "Tekk",
            "Hardtekk",
            "Hardtechno",
            "Deeptechno",
            "Drum & Bass",
            "DnB",
            "Psytrance",
            "Hardstyle",
            "Tech-House",
        ]:
            with self.subTest(style=style):
                self.assertEqual(genre(style), "Electronic")
                self.assertEqual(
                    category(dict(genre="Club", ai=dict(genre=style))), "Electronic"
                )

    def test_edm(self):
        self.assertEqual(category(dict(title="House", genre="EDM")), "EDM")
        for style in ["EDM", "Electronic Dance Music", "EDM / House"]:
            self.assertEqual(
                category(dict(title=style, genre="Club", ai=dict(genre="Techno"))),
                "EDM",
            )

    def test_boundaries(self):
        for title in [
            "Musik für Kontrabass",
            "House of the Dragon",
        ]:
            self.assertEqual(genre(title), "Weitere")
            self.assertEqual(
                category(dict(title=title, genre="Elektronik", tags="konzert")),
                "Konzert",
            )
        self.assertEqual(genre("Blackhouse Blues Band"), "Blues")
        self.assertEqual(genre("Dancehall"), "Reggae")
        self.assertEqual(genre("Metalcore"), "Metal")
