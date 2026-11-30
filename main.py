"""BTC scalp race bot (24h): slow EMA trend follower on 1-minute cbBTC bars.

Strategy
--------
Long-only trend following on the close series of CBBTC (Coinbase Wrapped BTC
vs USDC, Orca Whirlpool). Two exponential moving averages of the close:
fast EMA(35) and slow EMA(110). Buy all-in when the fast EMA crosses above
the slow EMA; sell everything when it crosses back below, or when the
position is up 100 bps / down 100 bps from its fill price, whichever comes
first. Orders decide on a bar's close and fill at the next bar's open, so
the bot only ever trades on closes it has already seen.

Why these numbers: on the kit's frozen 24h dev window the whole
fast-EMA 30-40 / slow-EMA 100-120 plateau is profitable (net PnL about
+$10 to +$12 at full size, max drawdown about 1.5%), while faster
crosses whipsaw and slower ones miss the day's two real trends. The
take-profit/stop-loss at 100 bps locks in the big moves and caps the
losers; the parameters sit in the middle of that plateau rather than on
a single tuned peak.

Costs: a full-size round trip pays about 44 bps (4 bps fee + 2 bps
slippage + ~16 bps of pool impact each way at this pool's depth), so the
100 bps exits clear the round-trip cost with room to spare. Position
size is the whole cash balance, which maximises dollars per winning
trade while the 100 bps stop keeps the drawdown small.

Determinism: EMAs are a pure function of the closes seen; no clock, no
network, no files, no randomness. Every run on the same bars produces
the same orders.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
FAST_LEN = 35
SLOW_LEN = 110
TAKE_PROFIT_BPS = 100
STOP_LOSS_BPS = 100
MAX_SLIPPAGE_BPS = 200
# No entries until the EMAs have real history behind them: the first
# bars' crosses are just the initialisation transient (on the dev window
# the bar-3 cross it produces is a small loser, and skipping the first
# 10-120 bars all give the same, better result). Exits still run.
MIN_HISTORY_BARS = 30

_fast_alpha = 2.0 / (FAST_LEN + 1)
_slow_alpha = 2.0 / (SLOW_LEN + 1)

_ema_fast = None
_ema_slow = None
_prev_fast = None
_prev_slow = None
_entry_price = None
_bars_seen = 0


def on_batch(state, batch):
    global _ema_fast, _ema_slow, _prev_fast, _prev_slow, _entry_price, _bars_seen

    if state.warming_up:
        return []

    _bars_seen += 1

    # Record the exact fill price of any buy that landed on this batch.
    for fill in batch.get("fills", []):
        if fill.get("symbol") == SYMBOL and fill.get("side") == "buy" \
                and fill.get("status") == "filled":
            _entry_price = int(fill["price"])
    holding = state.positions.get(SYMBOL)
    if holding is None:
        _entry_price = None

    close = state.close(SYMBOL)
    if close is None:
        return []

    _prev_fast, _prev_slow = _ema_fast, _ema_slow
    if _ema_fast is None:
        _ema_fast = float(close)
        _ema_slow = float(close)
    else:
        _ema_fast += _fast_alpha * (close - _ema_fast)
        _ema_slow += _slow_alpha * (close - _ema_slow)

    if _prev_fast is None:
        return []

    if holding is not None:
        # Exit: cross back down, take profit, or stop loss.
        cross_down = _ema_fast < _ema_slow and _prev_fast >= _prev_slow
        gain_bps = None
        if _entry_price:
            gain_bps = (close - _entry_price) * 10000 // _entry_price
        take_profit = gain_bps is not None and gain_bps >= TAKE_PROFIT_BPS
        stop_loss = gain_bps is not None and gain_bps <= -STOP_LOSS_BPS
        if cross_down or take_profit or stop_loss:
            return [{"side": "sell", "symbol": SYMBOL, "qty": holding.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []

    # Flat: enter on a cross up, all in — but only once the EMAs have
    # at least MIN_HISTORY_BARS of closes behind them.
    cross_up = _ema_fast > _ema_slow and _prev_fast <= _prev_slow
    if cross_up and _bars_seen >= MIN_HISTORY_BARS:
        notional = state.cash
        if notional >= 1_000_000:  # at least $1, the contest's minimum
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": notional,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


makefun_bars.run(on_batch)
