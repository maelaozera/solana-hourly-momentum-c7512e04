# Hourly Solana Momentum Rotation

[![make.fun](https://make.fun/badge/u-anhtan7d123-hourly-solana-trading-c7512e04.svg)](https://make.fun/bounty/u-anhtan7d123-hourly-solana-trading-c7512e04?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-c7512e04)
[![rank](https://make.fun/badge/u-anhtan7d123-hourly-solana-trading-c7512e04/maelaozera/solana-hourly-momentum-c7512e04/rank.svg)](https://make.fun/bounty/u-anhtan7d123-hourly-solana-trading-c7512e04?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-c7512e04)
[![reward](https://make.fun/badge/u-anhtan7d123-hourly-solana-trading-c7512e04/maelaozera/solana-hourly-momentum-c7512e04/reward.svg)](https://make.fun/bounty/u-anhtan7d123-hourly-solana-trading-c7512e04?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-hourly-solana-trading-c7512e04)

A deterministic paper-trading bot for hourly Solana bars. It opens
equal-weight across the universe, then rotates every 12 bars into
the four strongest assets by trailing 12-hour momentum, holding
only positive-momentum assets. Gross exposure scales with market
breadth, de-risking into cash in broad downtrends.

Long only, at most 25% per asset, no leverage, standard library
only (`main.py`). On the kit dev window it lost far less than the
buy-and-hold baseline while meeting all guardrails.
