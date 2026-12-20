"""Приёмочные испытания по документу docs/requirements.md."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from service import Queue, SERVICES


class Tests(unittest.TestCase):
    def setUp(self):
        self.q = Queue(":memory:")
        self.addCleanup(self.q.close)

    def test_1_number(self):
        self.assertEqual([self.q.issue(s) for s in SERVICES], [1, 2, 3])

    def test_2_order(self):
        for s in reversed(SERVICES):
            self.q.issue(s)
        self.assertEqual(self.q.call(2), 1)
        self.assertEqual(self.q.call(1), 2)
        self.assertEqual([t['id'] for t in self.q.waiting()], [3])

    def test_3_busy(self):
        self.q.issue(SERVICES[0])
        self.q.issue(SERVICES[1])
        self.q.call(1)
        with self.assertRaises(ValueError):
            self.q.call(1)
        self.assertEqual(self.q.active(1)['id'], 1)
        self.assertEqual(self.q.waiting()[0]['id'], 2)

    def test_4_empty(self):
        with self.assertRaises(ValueError):
            self.q.call(2)
        with self.assertRaises(ValueError):
            self.q.finish(2)
        self.assertFalse(self.q.counts())

    def test_5_result(self):
        for absent in (True, False):
            self.q.issue(SERVICES[1])
            self.q.call(1)
            self.q.finish(1, absent)
            self.assertIsNone(self.q.active(1))
        self.assertEqual(self.q.counts(), {'done': 1, 'absent': 1})

    def test_6_reopen(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "base.sqlite"
            one = Queue(path)
            one.issue(SERVICES[1])
            one.issue(SERVICES[2])
            one.call(2)
            one.close()
            two = Queue(path)
            try:
                self.assertEqual(two.active(2)['id'], 1)
                self.assertEqual(two.waiting()[0]['id'], 2)
                self.assertEqual(two.issue(SERVICES[0]), 3)
            finally:
                two.close()

    def test_7_invalid(self):
        with self.assertRaises(ValueError):
            self.q.issue('Прочее')
        with self.assertRaises(ValueError):
            self.q.call(3)
        self.assertFalse(self.q.counts())


if __name__ == "__main__":
    unittest.main()
