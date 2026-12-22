"""Hourly Solana momentum rotation bot (paper trading, deterministic).

Strategy: start equal-weight across the universe, then every 12 hourly
bars rotate into the strongest 4 assets by trailing 12-hour momentum,
holding only assets whose momentum is positive. Gross exposure scales
with market breadth (share of assets with positive momentum), so the
bot de-risks into cash in broad downtrends and stays invested in
broad uptrends. Long only, at most 25% per asset, no leverage.
"""
import json
import sys

LOOKBACK = 12
TOP_K = 4
REBALANCE_EVERY = 12
MIN_MOMENTUM = 0.0
MAX_WEIGHT = 0.25
GROSS_CAP = 0.97
BAND = 0.008
SLIPPAGE_BPS = 300


class Bot:
    def __init__(self):
        self.symbols = []
        self.price_scale = {}
        self.qty_scale = {}
        self.closes = {}
        self.bar_index = -1
        self.targets = {}
        self.min_notional = 1000000
        self.quote_scale = 6

    def on_hello(self, msg):
        for entry in msg.get("symbols", []):
            sym = entry["symbol"]
            self.symbols.append(sym)
            self.price_scale[sym] = int(entry["price_scale"])
            self.qty_scale[sym] = int(entry["qty_scale"])
            self.closes[sym] = []
        capital = msg.get("capital", {})
        self.quote_scale = int(capital.get("quote_scale", 6))
        fees = msg.get("fees", {})
        self.min_notional = int(fees.get("min_notional_quote_units", 1000000))

    def momentum(self, sym):
        hist = self.closes[sym]
        look = min(LOOKBACK, len(hist) - 1)
        if look < 2 or hist[-1 - look] <= 0:
            return 0.0
        return hist[-1] / hist[-1 - look] - 1.0

    def compute_targets(self):
        if self.bar_index == 0 or not self.symbols:
            weight = GROSS_CAP / max(1, len(self.symbols))
            return {sym: weight for sym in self.symbols}
        scores = {sym: self.momentum(sym) for sym in self.symbols}
        ranked = sorted(self.symbols, key=lambda s: (-scores[s], s))
        picks = [s for s in ranked[:TOP_K] if scores[s] > MIN_MOMENTUM]
        if not picks:
            return {}
        breadth = sum(1 for s in self.symbols if scores[s] > 0)
        breadth_share = breadth / len(self.symbols)
        gross = GROSS_CAP * (0.4 + 0.6 * breadth_share)
        weight = min(MAX_WEIGHT, gross / len(picks))
        return {sym: weight for sym in picks}

    def on_batch(self, msg):
        self.bar_index += 1
        latest = {}
        for bar in msg.get("bars", []):
            sym = bar["symbol"]
            if sym not in self.closes:
                continue
            price = int(bar["c"]) / (10 ** self.price_scale[sym])
            self.closes[sym].append(price)
            latest[sym] = price
        if self.bar_index % REBALANCE_EVERY == 0:
            self.targets = self.compute_targets()
        account = msg.get("account", {})
        equity = int(account.get("equity_quote_units", 0))
        cash = int(account.get("cash_quote_units", 0))
        positions = {}
        for pos in account.get("positions", []):
            positions[pos["symbol"]] = int(pos["qty"])
        orders = []
        if equity <= 0:
            return orders
        sells = []
        buys = []
        for sym in self.symbols:
            price = latest.get(sym)
            if not price or price <= 0:
                continue
            qty_units = positions.get(sym, 0)
            qty = qty_units / (10 ** self.qty_scale[sym])
            current_value = qty * price * (10 ** self.quote_scale)
            target_value = self.targets.get(sym, 0.0) * equity
            delta = target_value - current_value
            if abs(delta) < BAND * equity:
                continue
            if delta < 0 and qty_units > 0:
                sell_value = min(current_value, -delta)
                sell_qty = int(sell_value / (10 ** self.quote_scale)
                               / price * (10 ** self.qty_scale[sym]))
                sell_qty = min(sell_qty, qty_units)
                if sell_qty > 0 and sell_value >= self.min_notional:
                    sells.append((sym, sell_qty))
            elif delta > 0:
                notional = int(min(delta, MAX_WEIGHT * equity))
                if notional >= max(self.min_notional, 2 * self.min_notional):
                    buys.append((sym, notional))
        counter = 0
        for sym, sell_qty in sells:
            counter += 1
            orders.append({
                "side": "sell",
                "client_id": "o%d-%d" % (msg.get("seq", 0), counter),
                "symbol": sym,
                "qty": str(sell_qty),
                "max_slippage_bps": SLIPPAGE_BPS,
            })
        for sym, notional in buys:
            counter += 1
            orders.append({
                "side": "buy",
                "client_id": "o%d-%d" % (msg.get("seq", 0), counter),
                "symbol": sym,
                "notional_quote_units": str(notional),
                "max_slippage_bps": SLIPPAGE_BPS,
            })
        return orders


def main():
    bot = Bot()
    out = sys.stdout
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            bot.on_hello(msg)
        elif kind == "batch":
            orders = bot.on_batch(msg)
            reply = {"type": "reply", "seq": msg.get("seq", 0),
                     "orders": orders}
            out.write(json.dumps(reply, separators=(",", ":")) + "\n")
            out.flush()
        elif kind == "done":
            break


if __name__ == "__main__":
    main()
