"""Rebuilds README.md, data/fees.csv and the daily data/history.csv from the free CryptoMarkets table. Standard library only: python3 update.py"""
import csv
import io
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SITE = "https://cryptomarkets.cc"
SOURCE = f"{SITE}/exchanges/networks.csv"
REPO = "https://github.com/cryptomarkets-cc/crypto-withdrawal-fees"
UA = f"crypto-withdrawal-fees/1.0 (+{REPO})"
HERE = Path(__file__).resolve().parent
NAMES = {"kucoin": "KuCoin", "gate": "Gate", "bitget": "Bitget", "whitebit": "WhiteBIT", "bithumb": "Bithumb", "bitvavo": "Bitvavo", "bitstamp": "Bitstamp", "bitfinex": "Bitfinex", "xt": "XT.COM"}


def fetch() -> list:
    with urllib.request.urlopen(urllib.request.Request(SOURCE, headers={"User-Agent": UA}), timeout=60) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode("utf-8-sig"))))


def shown(r: dict) -> str:
    """What one cell says: the fee, "closed", or "open" where the exchange does not publish the fee."""
    if r["withdrawals"] != "open":
        return "closed"
    return "open" if r["fee_in_coin"] == "" else f"from {r['fee_in_coin']}" if r["fee_kind"].startswith("grows") else r["fee_in_coin"]


def lowest(rows: list) -> dict | None:
    """The cheapest open network of a coin."""
    paid = [r for r in rows if r["withdrawals"] == "open" and r["fee_in_coin"] != ""]
    return min(paid, key=lambda r: float(r["fee_in_coin"]), default=None)


def table(rows: list) -> list:
    """Networks down, exchanges across; the lowest fee of a network in bold."""
    ids = [x for x in NAMES if any(r["exchange"] == x for r in rows)]
    out = [f"| Network | {' | '.join(NAMES[x] for x in ids)} |", f"|---|{'---|' * len(ids)}"]
    for net in dict.fromkeys(r["network"] for r in rows):
        on = {r["exchange"]: r for r in rows if r["network"] == net}
        fees = [float(r["fee_in_coin"]) for r in on.values() if r["withdrawals"] == "open" and r["fee_in_coin"] != ""]
        cells = []
        for x in ids:
            r = on.get(x)
            text = shown(r) if r else ""
            cells.append(f"**{text}**" if r and len(fees) > 1 and r["withdrawals"] == "open" and r["fee_in_coin"] != "" and float(r["fee_in_coin"]) == min(fees) else text)
        out.append(f"| {net} | {' | '.join(cells)} |")
    return out


def readme(rows: list) -> str:
    at = max(r["read_at"] for r in rows)
    when = datetime.fromisoformat(at.replace("Z", "+00:00")).strftime("%B %-d, %Y, %H:%M UTC")
    coins = list(dict.fromkeys(r["coin"] for r in rows))
    of = {c: [r for r in rows if r["coin"] == c] for c in coins}
    usdt, low = of.get("USDT", []), lowest(of.get("USDT", []))
    tron = lowest([r for r in usdt if r["network"].startswith("TRC20")])
    shut = [f"{r['coin']} over {r['network']} on {NAMES.get(r['exchange'], r['exchange'])}" for r in rows if r["withdrawals"] != "open"]
    lead = f"As of {when}: "
    if low and tron:
        lead += f"a USDT withdrawal costs least over {low['network']} on {NAMES[low['exchange']]} ({low['fee_in_coin']} USDT); over TRC20 (TRON) the lowest fee is {tron['fee_in_coin']} USDT on {NAMES[tron['exchange']]}. "
    lead += f"Closed for withdrawal right now: {'; '.join(shut[:8])}{f' and {len(shut) - 8} more' if len(shut) > 8 else ''}." if shut else "Every network below is open for withdrawal."
    out = ["# Crypto withdrawal fees by network and exchange", "", lead, "",
           f"What it costs to withdraw {', '.join(coins)} over each network on KuCoin, Bitget, WhiteBIT, XT.COM and Bitvavo, and where that network is open or closed on these and on Gate, Bithumb, Bitstamp and Bitfinex, which publish the state but not the fee by network. From the exchanges' own public data, read every 15 minutes on the live pages, here four times a day.", "",
           f"Live, in nine languages: [USDT]({SITE}/exchanges/networks/usdt)" + "".join(f" · [{c}]({SITE}/exchanges/networks/{c.lower()})" for c in coins if c != "USDT"), ""]
    for c in coins:
        out += [f"## {c} withdrawal fee, in {c}", "", *table(of[c]), ""]
    out += ["\"from\": the fee grows with the amount. \"open\": the network is open, the exchange does not publish the fee. An empty cell: the exchange does not have this network. Bold: the lowest fee of the network.", "",
            "## Before you withdraw", "", "- The receiving side has to support the same network. Coins sent over another one can be lost.", "- An exchange can change the fee on any day: look at the amount it shows before you confirm.",
            f"- A coin that is not here, or a withdrawal that fails? [Coins with closed withdrawals, by exchange]({SITE}/notices/wallets/now), and a [free message when one opens again]({SITE}/alerts/withdrawals).", "",
            "## Files", "", f"- [`data/fees.csv`](data/fees.csv): the tables above, one line a coin, network and exchange; the live file is [{SOURCE.replace('https://', '')}]({SOURCE})", "- [`data/history.csv`](data/history.csv): one reading a day, so that a change of a fee can be seen", "",
            "## More open data", "", "- [crypto-withdrawals-suspended](https://github.com/cryptomarkets-cc/crypto-withdrawals-suspended): which coins have deposits or withdrawals closed right now",
            "- [kucoin-mexc-transfer-rules](https://github.com/cryptomarkets-cc/kucoin-mexc-transfer-rules): which exchanges accept transfers from KuCoin and MEXC", "- [crypto-new-listings](https://github.com/cryptomarkets-cc/crypto-new-listings) and [crypto-delistings](https://github.com/cryptomarkets-cc/crypto-delistings)", "",
            f"Data: [CryptoMarkets]({SITE}). Free to use with this link beside it.", ""]
    return "\n".join(out)


def history(rows: list, path: Path) -> None:
    """One reading a day is kept: the first of the day."""
    day = max(r["read_at"] for r in rows)[:10]
    old = path.read_text(encoding="utf-8").splitlines() if path.exists() else ["date,coin,network,exchange,withdrawals,fee_in_coin"]
    if any(x.startswith(day) for x in old):
        return
    path.write_text("\n".join(old + [f"{day},{r['coin']},{r['network']},{r['exchange']},{r['withdrawals']},{r['fee_in_coin']}" for r in rows]) + "\n", encoding="utf-8")


def main() -> int:
    rows = fetch()
    if len(rows) < 60 or len({r["exchange"] for r in rows}) < 5:
        print(f"only {len(rows)} rows: nothing written")
        return 0
    (HERE / "data").mkdir(exist_ok=True)
    with (HERE / "data" / "fees.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    history(rows, HERE / "data" / "history.csv")
    (HERE / "README.md").write_text(readme(rows), encoding="utf-8")
    print(f"{len(rows)} rows, {len({r['coin'] for r in rows})} coins")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
