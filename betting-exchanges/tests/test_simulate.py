from paperbet.simulate import SimConfig, format_report, run_once, summarise


def _small_cfg(**kw):
    cfg = SimConfig(days=7, **kw)
    cfg.market.events_per_day = 40
    return cfg


def test_deterministic_for_seed():
    a = run_once(_small_cfg(), seed=3)
    b = run_once(_small_cfg(), seed=3)
    assert a.end == b.end and a.pnl_by_strategy == b.pnl_by_strategy


def test_bankroll_never_negative_and_books_balance():
    r = run_once(_small_cfg(), seed=5, keep_ledger=True)
    assert all(eq >= 0 for _, eq in r.equity_curve)
    assert r.ledger.cash >= 0
    total = sum(r.pnl_by_strategy.values())
    assert r.end - r.start == total or abs(r.end - r.start - total) < 0.05


def test_single_strategy_and_report():
    cfg = _small_cfg(strategies=("cross_exchange_arb",))
    results = [run_once(cfg, seed=s) for s in range(3)]
    s = summarise(results, cfg)
    assert list(s["by_strategy"]) == ["cross_exchange_arb"]
    assert "cross_exchange_arb" in format_report(s)
