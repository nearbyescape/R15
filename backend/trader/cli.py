"""Command line: download data, backtest one strategy, or run the full walk-forward study."""
import argparse
from datetime import date

from trader import backtest as bt
from trader.config import INSTRUMENTS, REPORTS_DIR
from trader.data import download_all, load_timeframe
from trader.metrics import summarize
from trader.report import write_report
from trader.research import research_all, save_params
from trader.strategies import STRATEGIES


def _kv(items):
    out = {}
    for it in items or []:
        k, v = it.split("=")
        out[k] = float(v) if "." in v else int(v)
    return out


def main():
    ap = argparse.ArgumentParser(prog="trader")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download", help="download / update market data")
    d.add_argument("instruments", nargs="*", help=f"subset of {list(INSTRUMENTS)} (default: all)")
    b = sub.add_parser("backtest", help="backtest one strategy with fixed parameters")
    b.add_argument("instrument", choices=list(INSTRUMENTS))
    b.add_argument("strategy", choices=list(STRATEGIES))
    b.add_argument("--source", choices=["binance", "yahoo"], default="binance")
    b.add_argument("--param", "-p", action="append", help="override, e.g. -p n_entry=55")
    sub.add_parser("research", help="walk-forward study of every instrument x strategy")
    sub.add_parser("phase2", help="multi-asset trend portfolio study with holdout")
    sub.add_parser("search", help="strategy search with trial log and deflated Sharpe")
    sub.add_parser("sleeves", help="backtest the deep-research shortlist and combinations")
    sub.add_parser("meta", help="meta-labeling ML layer: walk-forward and reverse tests")
    sub.add_parser("refine", help="round-2 research refinements, pre-registered")
    sub.add_parser("recent", help="recent-regime study with locked holdout")
    sub.add_parser("moretrades", help="ideas that add trades without losing profit")
    sub.add_parser("expand", help="four pre-registered ideas for more trades / profit on the live system")
    sub.add_parser("frontier", help="profit vs risk at each base-risk level, with and without model sizing")
    sub.add_parser("diversify", help="strategies that earn when trend loses (lower drawdown, more trades)")
    sub.add_parser("mlmoves", help="ML model trained on triple-barrier profit moves")
    sub.add_parser("promise-build", help="measure the expected live ranges (writes trader/live/models/expected.json)")
    sub.add_parser("gold", help="gold only: trend vs Smart Money Concepts and session strategies")
    sub.add_parser("exits", help="higher win rate through exits (partial take-profit, breakeven stops)")
    sub.add_parser("sizing-train", help="train the live model-sizing model (writes trader/live/models/sizing.joblib)")
    a = ap.parse_args()

    if a.cmd == "download":
        bad = set(a.instruments) - set(INSTRUMENTS)
        if bad:
            ap.error(f"unknown instruments: {sorted(bad)}")
        download_all(a.instruments or None)
    elif a.cmd == "backtest":
        strat = STRATEGIES[a.strategy]
        params = {**strat.defaults, **_kv(a.param)}
        df = load_timeframe(a.instrument, a.source, strat.timeframe)
        costs = bt.Costs(slippage_bps=INSTRUMENTS[a.instrument].slippage_bps)
        res = bt.run(df, strat.signals(df, params), costs, max_bars=params.get("max_bars", 0))
        for k, v in summarize(res).items():
            print(f"{k:22s} {v:.2f}" if isinstance(v, float) else f"{k:22s} {v}")
    elif a.cmd == "research":
        table, chosen = research_all()
        stamp = date.today().isoformat()
        save_params(chosen, REPORTS_DIR / "params.json")
        path = write_report(table, chosen, REPORTS_DIR / f"research-{stamp}.md")
        print(f"\nReport: {path}")
    elif a.cmd == "phase2":
        from trader.portfolio import phase2_report
        print(f"Report: {phase2_report(REPORTS_DIR / f'phase2-{date.today().isoformat()}.md')}")
    elif a.cmd == "search":
        from trader.search import search_report
        print(f"Report: {search_report(REPORTS_DIR / f'search-{date.today().isoformat()}.md')}")
    elif a.cmd == "sleeves":
        from trader.sleeves import sleeves_report
        print(f"Report: {sleeves_report(REPORTS_DIR / f'sleeves-{date.today().isoformat()}.md')}")
    elif a.cmd == "meta":
        from trader.meta import meta_report
        print(f"Report: {meta_report(REPORTS_DIR / f'meta-{date.today().isoformat()}.md')}")
    elif a.cmd == "refine":
        from trader.refine import refine_report
        print(f"Report: {refine_report(REPORTS_DIR / f'refine-{date.today().isoformat()}.md')}")
    elif a.cmd == "recent":
        from trader.recent import recent_report
        print(f"Report: {recent_report(REPORTS_DIR / f'recent-{date.today().isoformat()}.md')}")
    elif a.cmd == "moretrades":
        from trader.moretrades import moretrades_report
        print(f"Report: {moretrades_report(REPORTS_DIR / f'moretrades-{date.today().isoformat()}.md')}")
    elif a.cmd == "expand":
        from trader.expand import expand_report
        print(f"Report: {expand_report(REPORTS_DIR / f'expand-{date.today().isoformat()}.md')}")
    elif a.cmd == "frontier":
        from trader.frontier import frontier_report
        print(f"Report: {frontier_report(REPORTS_DIR / f'frontier-{date.today().isoformat()}.md')}")
    elif a.cmd == "diversify":
        from trader.diversify import report as diversify_report
        print(f"Report: {diversify_report(REPORTS_DIR / f'diversify-{date.today().isoformat()}.md')}")
    elif a.cmd == "mlmoves":
        from trader.mlmoves import report as mlmoves_report
        print(f"Report: {mlmoves_report(REPORTS_DIR / f'mlmoves-{date.today().isoformat()}.md')}")
    elif a.cmd == "promise-build":
        from trader.live.promise import build
        build()
    elif a.cmd == "gold":
        from trader.gold import report as gold_report
        print(f"Report: {gold_report()}")
    elif a.cmd == "exits":
        from trader.exits import report as exits_report
        print(f"Report: {exits_report()}")
    elif a.cmd == "sizing-train":
        from trader.live.sizing import train
        train()
