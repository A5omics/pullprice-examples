from datetime import datetime, timezone, timedelta
from decimal import Decimal
from unittest import TestCase
from unittest.mock import patch

from uuid_history import history, api

A, B, C = [f"00000000-0000-4000-8000-00000000000{x}" for x in "abc"]
TODAY = datetime.now(timezone.utc).date()
DAY = TODAY.isoformat()
OLD = (TODAY - timedelta(days=1)).isoformat()


def card(uid):
    return dict(id=uid, game="pokemon", printing="Normal", history=[
        dict(date=DAY, avg=Decimal("1.23"), min=1, observed=True),
        dict(date=OLD, avg=None, min=None, observed=False)])


def batch(*ids, missing=(), days=30):
    return dict(days=days, lane="raw", currency="USD", source="tcgcsv_tcgplayer",
                data=[card(uid) for uid in ids], missing=list(missing))


def plan(size=2, cap=30, left=2):
    return dict(plan=dict(historyBatchSize=size, historyDays=cap), usage=dict(remaining=left))


class TestUUIDHistory(TestCase):
    def test_order_dedupe_and_missing(self):
        with patch.object(api, "_request", return_value=batch(B, missing=[A])) as get:
            rows = history([A.upper(), B, A], days=90, key="test")
            get.assert_called_once_with(f"/v1/history?ids={A},{B}&days=90", "test")
        self.assertEqual([r["status"] for r in rows], ["missing", "ok"])
        self.assertEqual([p["date"] for p in rows[1]["points"]], [OLD, DAY])
        self.assertTrue(rows[0]["windowLimited"])
        self.assertIsNone(rows[1]["points"][0]["avg"])
        self.assertEqual(rows[1]["points"][1]["avg"], Decimal("1.23"))

    def test_limit_and_plan(self):
        with patch.object(api, "_request", side_effect=[plan(), batch(B,A), batch(C)]) as get:
            rows = history([A,B,C], days=90, key="test")
            self.assertEqual([r["cardId"] for r in rows], [A,B,C])
            self.assertTrue(all(r["days"] == 30 and r["windowLimited"] for r in rows))
            self.assertEqual([x.args[0] for x in get.call_args_list],
                             ["/v1/me", f"/v1/history?ids={A},{B}&days=30", f"/v1/history?ids={C}&days=30"])
        for bad in [None, {}, plan(left=1), plan(cap=False), plan(size=0), plan(size=51)]:
            with patch.object(api, "_request", return_value=bad) as get:
                with self.assertRaises(api.PullPriceError):
                    history([A,B,C], key="test")
                get.assert_called_once_with("/v1/me", "test")

    def test_no_partial_output_after_failed_or_inconsistent_batches(self):
        for result in [batch(B), batch(C, days=30), api.PullPriceError("failed")]:
            with patch.object(api, "_request", side_effect=[plan(cap=None), batch(A,B,days=90), result]):
                with self.assertRaises(api.PullPriceError):
                    history([A,B,C], days=90, key="test")

    def test_confirmation_and_empty(self):
        row = dict(cardId=A, game="pokemon", printing="Foil", quantity=42)
        for changes, status in [({}, "printing_mismatch"), (dict(game="magic"), "game_mismatch"),
                                (dict(printing="Foil", history=[]), "empty")]:
            data = batch(A)
            data["data"][0].update(changes)
            with patch.object(api, "_request", return_value=data) as get:
                result = history([row], key="test")[0]
                get.assert_called_once_with(f"/v1/history?ids={A}&days=30", "test")
            self.assertEqual(result["status"], status)
            self.assertEqual(result["points"], [])

    def test_bad_input_never_calls_server(self):
        with patch.object(api, "_request") as get:
            for items in [[1], [A+"&days=10"], [None], [dict(cardId=A)], A,
                          [A, dict(cardId=A, game="pokemon", printing="Normal")]]:
                with self.assertRaises(ValueError):
                    history(items, key="test")
            for options in [dict(days=True), dict(days=91), dict(observed_only=1), dict(since="2026-02-30")]:
                with self.assertRaises(ValueError):
                    history([A], key="test", **options)
            self.assertEqual(history([]), [])
            get.assert_not_called()

    def test_since_and_observation_filters(self):
        ok = batch(A)
        ok["data"][0]["history"].pop()
        with patch.object(api, "_request", return_value=ok) as get:
            history([A], since=DAY, observed_only=True, key="test")
            get.assert_called_once_with(f"/v1/history?ids={A}&days=30&since={DAY}&observed_only=true", "test")
        for options in [dict(since=DAY), dict(observed_only=True)]:
            with patch.object(api, "_request", return_value=batch(A)):
                with self.assertRaises(api.PullPriceError):
                    history([A], key="test", **options)

    def test_invalid_response_never_becomes_a_series(self):
        failures = [batch(A,A), batch(A,missing=[A]), batch(), batch(C), None,
                    dict(batch(A), currency="EUR"), dict(batch(A), days=90), dict(batch(A), lane="psa")]
        for change in [dict(avg=True), dict(min=-1), dict(avg=Decimal("NaN")), dict(date=OLD),
                       dict(date="1990-01-01"), dict(observed=1)]:
            data = batch(A)
            data["data"][0]["history"][0].update(change)
            failures.append(data)
        for data in failures:
            with patch.object(api, "_request", return_value=data):
                with self.assertRaises(api.PullPriceError):
                    history([A], key="test")
