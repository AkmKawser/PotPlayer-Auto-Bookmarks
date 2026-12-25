import pathlib
import sys
import tempfile
import unittest
import unittest.mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
import auto_bookmarks as ab  # noqa: E402


class Bookmarks(unittest.TestCase):
    def test_pbf_format(self):
        data = ab.pbf_bytes([(0, "Intro"), (89.2, "নেটওয়ার্ক")])
        self.assertEqual(data[:2], b"\xff\xfe")
        self.assertEqual(data[2:].decode("utf-16-le"), "[Bookmark]\r\n0=0*Intro*\r\n1=89200*নেটওয়ার্ক*\r\n2=\r\n")

    def test_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "a.pbf"
            p.write_bytes(b"mine")
            with self.assertRaises(ab.Problem):
                ab.write_pbf(p, [(0, "x")])
            self.assertEqual(p.read_bytes(), b"mine")

    def test_tidy_sorts_and_drops_close_repeated_and_empty(self):
        marks = [(100, "B"), (0, "A"), (200, "b"), (300, " * "), (400, "C*D\nE")]
        self.assertEqual(ab.tidy(marks, 25), [(0, "A"), (100, "B"), (400, "C D E")])

    def test_short_topic_gives_way_to_the_next_but_opening_stays(self):
        marks = [(0, "Intro"), (10, "early"), (980, "Bus"), (1100, "Bus problems"), (1113, "Mesh")]
        self.assertEqual(ab.tidy(marks, 25), [(0, "Intro"), (980, "Bus"), (1113, "Mesh")])

    def test_gap_grows_with_length(self):
        self.assertEqual([ab.min_gap(m * 60) for m in (22, 60, 360)], [25, 60, 120])


class Chapters(unittest.TestCase):
    def test_generic_names_are_ignored(self):
        self.assertEqual(ab.useful_chapters([(0, "Chapter 1"), (60, "Chapter 2"), (90, "")]), [])
        self.assertEqual(ab.useful_chapters([(0, "Whole video")]), [])
        real = [(0, "Intro"), (60, "স্টার টপোলজি"), (90, "Chapter 3")]
        self.assertEqual(ab.useful_chapters(real), real)

    def test_description(self):
        text = "Hello\n0:00 Intro\n(05:20) - Load balancer\n1:02:03 End\nCall 10:30 now"
        got = ab.description_chapters("Hello\n0:00 Intro\n(05:20) - Load balancer\n1:02:03 End", 4000)
        self.assertEqual(got, [(0, "Intro"), (320, "Load balancer"), (3723, "End")])
        self.assertEqual(ab.description_chapters("Live at 10:30\n9:00 x\n8:00 y", 4000), [])
        self.assertEqual(ab.description_chapters(text, 100), [])


class Windows(unittest.TestCase):
    def test_every_line_once_in_order(self):
        for count in (1, 40, 1000, 1010):
            parts = ab.windows([{"text": "x" * 94}] * count, limit=10000)
            self.assertEqual([i for a, b in parts for i in range(a, b)], list(range(count)))
        self.assertEqual(ab.windows([]), [])


class MadeUpLines(unittest.TestCase):
    def test_invalid_line_numbers_are_dropped(self):
        t = ab.Topics("m")
        t._call = lambda *a, **k: {"message": {"content": '{"topics":[{"line":0,"title":"A"},{"line":999,"title":"Z"}]}'}}
        self.assertEqual(t.find([{"start": 5.0, "text": "hi"}] * 10, 600, lambda f: None), [(5.0, "A")])


class Retry(unittest.TestCase):
    def ask(self, failures):
        t, calls = ab.Topics("m"), []

        def call(*a, **k):
            calls.append(1)
            if len(calls) <= failures:
                raise OSError("busy")
            return {"message": {"content": '{"topics": []}'}}
        t._call = call
        with unittest.mock.patch.object(ab.time, "sleep"):
            try:
                t._ask({})
                return len(calls), "ok"
            except ab.Problem:
                return len(calls), "problem"

    def test_waits_and_tries_again_then_gives_up(self):
        self.assertEqual([self.ask(n) for n in (0, 2, 3)], [(1, "ok"), (3, "ok"), (3, "problem")])


if __name__ == "__main__":
    unittest.main()
