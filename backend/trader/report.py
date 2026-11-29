"""Markdown research report."""
from pathlib import Path

import pandas as pd

HEADERS = {"instrument": "Asset", "strategy": "Strategy", "style": "Style", "tf": "TF",
           "data": "Data", "start": "OOS from", "return_pct": "Return %", "cagr_pct": "CAGR %",
           "max_dd_pct": "Max DD %", "sharpe": "Sharpe", "trades": "Trades",
           "trades_per_month": "Trades/mo", "win_rate_pct": "Win %", "profit_factor": "PF",
           "avg_r": "Avg R", "after_tax_net_pct": "After tax: net %",
           "after_india_tax_pct": "After tax: VDA worst %"}


def _table(df: pd.DataFrame) -> str:
    df = df[list(HEADERS)].rename(columns=HEADERS)
    lines = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    for _, r in df.iterrows():
        cells = [f"{v:.2f}" if isinstance(v, float) else str(v) for v in r]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def write_report(table: pd.DataFrame, chosen: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok = table[(table.profit_factor > 1.1) & (table.sharpe > 0.8) & (table.trades >= 20)]
    parts = [
        f"# Walk-forward research report ({pd.Timestamp.now():%Y-%m-%d})",
        "",
        "All figures are **out-of-sample**: parameters were tuned on a training window and then "
        "traded on the following unseen window, repeatedly. Starting equity 10,000 USDT, 1% risk "
        "per trade, max 3x leverage, Binance taker fee 0.05% per side, slippage 1-4 bps, funding "
        "0.01%/8h charged on every open position. Tax columns bracket the Indian treatment: "
        "'net' = 30% of the total net profit (best case, losses offset gains); 'VDA worst' = 30% of "
        "every winning trade with no loss set-off. Confirm the applicable treatment with a CA.",
        "",
        "Data: `binance` = Binance USD-M perpetuals; `yahoo` = underlying futures (GC=F, SI=F, CL=F) "
        "used as a longer-history proxy for gold, silver and oil.",
        "",
        _table(table),
        "",
        "## Candidates for paper trading",
        "",
        "Rule: profit factor > 1.1, Sharpe > 0.8 and at least 20 out-of-sample trades.",
        "",
        _table(ok) if len(ok) else "_None passed. Do not trade any of these with real money._",
        "",
        "## Parameters to use going forward (tuned on the most recent window)",
        "",
    ]
    for k, v in chosen.items():
        parts.append(f"- `{k}`: `{v['params']}`")
    path.write_text("\n".join(parts) + "\n")
    return path
