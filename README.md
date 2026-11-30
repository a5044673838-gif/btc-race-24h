# btc-race-24h

[![make.fun](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/a5044673838-gif/btc-race-24h/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/a5044673838-gif/btc-race-24h/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200)

A slow EMA trend-following bot that trades Coinbase Wrapped BTC (cbBTC)
against USDC on 1-minute on-chain bars, built for make.fun's
"Race a BTC trading bot live for 24 hours" bounty.

## Strategy

Long-only. Two exponential moving averages of the close: fast EMA(35) and
slow EMA(110). Buy all-in when the fast EMA crosses above the slow EMA;
sell everything when it crosses back below, or when the position is up
100 bps / down 100 bps from its fill price, whichever comes first. No
entries until the EMAs have at least 30 bars of history, so the
initialisation transient never triggers a trade.

On the kit's frozen 24-hour dev window (1,440 bars) this scores a net
PnL of +$14.53 on the $1,000 start, with 8 trades and a 1.17% maximum
drawdown — comfortably through the dev gate (net PnL above $0) and the
guardrails (at least 1 trade, drawdown under 25%).

## Run it

The bot speaks `agent-fun/bars-replay/v1` (newline-delimited JSON on
stdin/stdout) and needs only the Python 3.13 standard library:

```sh
python3 -P -s main.py
```

Grade it locally on the dev window with the kit's command line:

```sh
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot . --driver docker
```
