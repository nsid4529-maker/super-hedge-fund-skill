# Sources and locations (betting pod)

## Where things live
- Code: `betting-exchanges/paperbet/`; tests `betting-exchanges/tests/`; research `betting-exchanges/RESEARCH.md`; results `betting-exchanges/results/`.
- Live paper agent state: `betting-exchanges/agent_state/` (currently written on branch `claude/project-thread-4v1jtq`, see open-loops.md).
- Strategy graph: `betting-exchanges/graph/agent_graph.html` (built by `tools/agent_graph.py`).
- Project shared files: betting/Matched betting strategy comparison.md, quant-principles/edge-search/.

## Data sources
- football-data.co.uk: free historical and upcoming odds (fixtures.csv published ~Tue/Fri), no key. Hosts www. and apex allowlisted.
- The Odds API (api.the-odds-api.com): no longer used (scanner deleted 21 Dec 2026); key is a network secret injected by the proxy, never stored in files.
- tennis-data.co.uk: blocks cloud, site terms forbid bot downloads; Siddarth downloaded ATP files to ~/Downloads by hand.
- Betfair BSP files (promo.betfair.com): refused from the cloud.
