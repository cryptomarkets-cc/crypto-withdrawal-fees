import tempfile
import unittest
from pathlib import Path

import update as u


def row(coin="USDT", net="TRC20 (TRON)", ex="kucoin", w="open", fee="1.99", kind="fixed"):
    return {"coin": coin, "network": net, "exchange": ex, "withdrawals": w, "deposits": "open", "fee_in_coin": fee, "fee_kind": kind, "read_at": "2026-12-27T09:40:00.000Z"}


class Tables(unittest.TestCase):
    ROWS = [row(), row(ex="bitget", fee="1.5"), row(ex="gate", fee="", kind=""), row(net="TON", ex="gate", w="closed", fee="", kind=""), row(net="ERC20 (Ethereum)", fee="5.5", kind="grows with the amount")]

    def test_a_cell_says_the_fee_open_or_closed(self):
        self.assertEqual([u.shown(r) for r in self.ROWS], ["1.99", "1.5", "open", "closed", "from 5.5"])

    def test_the_lowest_fee_is_bold_and_a_missing_network_empty(self):
        self.assertEqual(u.table(self.ROWS)[2:4], ["| TRC20 (TRON) | 1.99 | open | **1.5** |", "| TON |  | closed |  |"])

    def test_the_first_sentence(self):
        text = u.readme(self.ROWS)
        self.assertIn("As of December 27, 2026, 09:40 UTC: a USDT withdrawal costs least over TRC20 (TRON) on Bitget (1.5 USDT)", text)
        self.assertIn("Closed for withdrawal right now: USDT over TON on Gate.", text)

    def test_one_reading_a_day(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "h.csv"
            u.history(self.ROWS, p)
            u.history(self.ROWS, p)
            self.assertEqual(len(p.read_text().splitlines()), 6)


if __name__ == "__main__":
    unittest.main()
