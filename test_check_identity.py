import json
import unittest
from check_identity import SAMPLE, FIELDS, index, review


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(SAMPLE.read_text(encoding="utf-8"))
        self.items = index(self.rows)

    def test_order_and_null_quote(self):
        self.assertEqual(len(self.items), 47)
        self.assertEqual(review(self.rows, [dict(r, price=None) for r in reversed(self.rows)]), {})

    def test_every_field_is_required(self):
        for field in FIELDS:
            r = self.items[642450]
            self.assertEqual(review([r], [dict(r, **{field: None})]), {642450: [field]})

    def test_collisions(self):
        for left, right in [(582350, 582767), (502726, 502728), (642450, 636355), (11954, 91248)]:
            r, other = self.items[left], self.items[right]
            self.assertTrue(review([r], [dict(other, tcgplayerProductId=left)]))

    def test_reject_unrequested_or_duplicate(self):
        with self.assertRaises(ValueError):
            review(self.rows, self.rows + self.rows)
        with self.assertRaises(ValueError):
            review(self.rows[:1], self.rows)
        self.assertEqual(review([self.items[11954]], []), {11954: ["missing"]})
