"""Connection lifetime and retry checks for the Python download."""
import json
from unittest import TestCase
from unittest.mock import patch

import pullprice
from test_history import batch
from test_quotes import Response, payload


def history(*ids):
    return Response(json.loads(json.dumps(batch(*ids), default=float)))


class ConnectionReuse(TestCase):
    @patch("pullprice.HTTPSConnection")
    def test_one_connection_per_history_operation(self, make):
        account = dict(plan=dict(historyDays=30, historyBatchSize=2), usage=dict(remaining=2))
        conn = make.return_value
        for key in ("one", "two"):
            conn.getresponse.side_effect = [Response(account), history(1, 2), history(3)]
            result = pullprice.get_history([1, 2, 3], key=key, days=90)
            self.assertTrue(all(r["windowLimited"] and r["days"] == 30 for r in result))
        self.assertEqual(make.call_count, 2)
        self.assertEqual(conn.close.call_count, 2)
        self.assertEqual([c.kwargs["headers"]["Authorization"] for c in conn.request.call_args_list],
                         ["Bearer one"] * 3 + ["Bearer two"] * 3)

    @patch("pullprice.HTTPSConnection")
    def test_quotes_close_on_later_failure(self, make):
        conn = make.return_value
        conn.getresponse.side_effect = [Response(payload(range(1, 101))), Response(status=403)]
        with self.assertRaisesRegex(pullprice.PullPriceError, "HTTP 403"):
            pullprice.get_quotes(range(1, 102), key="test")
        make.assert_called_once()
        conn.close.assert_called_once()
        self.assertEqual(conn.request.call_count, 2)

    @patch("pullprice.time.sleep")
    @patch("pullprice.HTTPSConnection")
    def test_close_unread_response_before_retry(self, make, sleep):
        conn = make.return_value
        conn.getresponse.side_effect = [Response(status=503), Response(payload(range(1, 101))),
                                        Response(payload([101]))]
        rows = pullprice.get_quotes(range(1, 102), key="test")
        self.assertEqual(len(rows), 101)
        make.assert_called_once()
        sleep.assert_called_once()
        self.assertEqual([c[0] for c in conn.method_calls],
                         ["request", "getresponse", "close", "request", "getresponse",
                          "request", "getresponse", "close"])

    @patch("pullprice.HTTPSConnection")
    def test_budget_failure_closes_before_first_history_read(self, make):
        conn = make.return_value
        conn.getresponse.return_value = Response(dict(plan=dict(historyDays=30, historyBatchSize=2),
                                                     usage=dict(remaining=1)))
        with self.assertRaisesRegex(pullprice.PullPriceError, "Insufficient"):
            pullprice.get_history([1, 2, 3], key="test")
        conn.request.assert_called_once()
        conn.close.assert_called_once()
