# OpenBar chart-data quality research

This offline, research-only tool checks a snapshot of the active chart. It makes no network requests, does not certify data as usable, and makes no trading decisions. Python 3 is the only requirement.

## Capture and inspect

1. In a local Codex session with the `openbar` MCP server connected, ask Codex to call `chart_state` and `chart_bars` close together, without changing the chart. Choose a `chart_bars` limit appropriate for the research. The calls are separate, so a chart change between them can invalidate the snapshot.
2. Save the **structured result objects**, not the surrounding MCP response envelopes, as a UTF-8 JSON file outside the repository. Use this shape, substituting the complete objects returned by the tools:

   ```json
   {"state": {"symbol": "TSX:TQGD", "interval": "1h", "barCount": 1, "replayActive": false}, "bars": {"symbol": "TSX:TQGD", "interval": "1h", "count": 1, "bars": [{"t": 1700000000000, "o": 10, "h": 11, "l": 9, "c": 10, "v": 0}]}}
   ```

3. From the repository root run `python research/quality.py path/to/snapshot.json`. Alternatively pipe JSON to `python research/quality.py -`. The output is JSON. Each flag includes a meaning and, where applicable, the zero-based candle index. A malformed snapshot exits with status 2; findings themselves do not produce a nonzero exit status.
4. Run `python -m unittest discover -s research -p "test_*.py"` for deterministic offline tests.
5. Run `GOPROXY=off go test ./...` from `work/` for the offline Go suite. In PowerShell, use `$env:GOPROXY='off'; go test ./...`.

`snapshot_consistency` is `inconsistent` when valid identity or count values disagree, and `unverified` otherwise. A discrepancy does not establish its cause. Even matching values cannot prove that separate calls observed the same chart: the chart or its data may change between calls and return to the same identity. Missing or invalid identity or count values also leave consistency unverified unless another discrepancy is found. The returned subset can legitimately contain fewer bars than the state count; a returned count that disagrees with the array, or a state count below the array length, is flagged.

The report includes the symbol and interval only when both match across state and bars; otherwise both are null and an identity mismatch is flagged. Matching identities do not certify the data. Active Bar Replay is flagged as historical, and missing or non-boolean replay status is flagged as unknown. The report also checks counts, timestamps, ordering, duplicate candles, OHLC relationships and volume. `barCount` may exceed the returned count because the bars tool returns only the newest requested subset. The latest candle is excluded because completion is unknown; if ordering or timestamps are invalid, the latest cannot be identified and none is designated complete. Other flagged candles are not certified or filtered. A zero volume does not establish its cause.

The MCP responses do not establish upstream source, freshness, quote delay, adjustments or completion. A candle's open time is not a quote timestamp. Validate these independently with suitable source metadata, an exchange calendar and authoritative data before drawing conclusions. No comparison with an exchange is performed. Keep snapshots and reports containing private information outside version control and respect provider terms.

## Research memo

Run `python research/memo.py path/to/snapshot.json` (or pipe a snapshot to `python research/memo.py -`). The JSON memo includes the quality report, a fixed hypothesis that the most recent completed close exceeds the preceding completed close, observed close values, evidence for and against, invalidation, missing validation, and a cautious outcome. Empty evidence lists mean no evidence was observed in that direction, not that the opposite has been independently verified.

The newest candle is always excluded because completion is unknown. The comparison requires two earlier candles and does not certify that they are complete. Replay active or unknown, identity or count concerns, malformed candles, unreliable ordering, and future timestamps prevent the comparison. Source, freshness, delay, adjustments, completion, and consistency between calls remain unverified even when the observed comparison supports the hypothesis. `investigate further` and `wait` describe research follow-up, not trading advice. A verified close at or below the preceding verified close would invalidate the hypothesis for that snapshot. Two closes alone do not establish a persistent pattern. Keep snapshots and generated reports outside version control.

## Yahoo raw volume research snapshot

The offline command decodes an already captured Yahoo chart response without fetching data:

```sh
cd work
go run ./cmd/yahoo-research -ticker TQGD.TO -interval 1h -captured-at 2026-12-18T12:00:00Z /path/outside/repository/response.json
```

Use the actual response capture time, not the file-reading time. Keep response files outside the repository. The output is a separate Yahoo research snapshot, not the active chart or MCP bars. Matching tickers or times do not establish that it came from the same response as the chart. Each raw row has its open time in Unix milliseconds, nullable volume, availability reason, and the current session filter decision before aggregation or quote folding. Unknown means the filter decision cannot be determined from a response the chart would parse. Price-invalid rows have unknown filter decisions. Numeric zero means Yahoo supplied zero; it does not establish the reason, accuracy, or absence of trading. No volume totals are calculated. Source accuracy, delay, freshness, completion and independence are not verified.

The ticker, requested Yahoo response interval, and capture time are supplied by the user; the ticker and capture time are not verified against the response. Use the interval requested from Yahoo, which may differ from a grouped chart interval. The decoder requires a supported interval and rejects missing or mismatched response granularity, treating 60m and 1h as equivalent. Session decisions describe the current volume-based filter only, conditional on other chart-parser preconditions being satisfied. They do not guarantee a row appears in the final chart.

## Research Task 1

The fixed hypothesis, decision criterion, data requirements, costs, and chronological split were recorded in [TASK1.md](TASK1.md) before examining historical results. The present result is **insufficient data**: no verified, appropriately licensed historical input and session calendar were supplied. The synthetic tests do not validate a strategy.

`python research/task1.py path/to/verified-data.json` runs offline. Its input is an object with `provenance` (nonempty `instrument`, `source`, `license`, `adjustments`, `calendar`, `verification` strings; instrument must be `SPY`), `sessions` (ordered ISO date strings from 2019-12-30 through 2024-12-31), and `candles` (one object per session with matching `date`, numeric `open`, `high`, `low`, `close`, and `complete: true`). The session list must be independently checked against the exchange calendar, including holidays and missing sessions. The script checks rows against the supplied list but cannot establish that the list itself is complete or that provenance, license, finality or adjustments are true. Human verification of those requirements is mandatory before running a historical evaluation. Unverified chart snapshots and Yahoo TQGD data are not suitable input. Keep licensed data and private provenance outside the repository.

The evaluator rejects missing rows, invalid prices, missing completion, and disordered dates. It reports both periods, costs of 0, 10 and 25 basis points per side, sample size, benchmark, daily-close drawdowns, and a descriptive outcome. The evaluator is not an order system and no result is personalized advice.

The input also requires a `human_attestation` object. Only after personally verifying each item should the preparer supply:

```json
{
  "human_attestation": {
    "dataset": true,
    "license": true,
    "adjustments": true,
    "candle_finality": true,
    "complete_exchange_session_calendar": true
  }
}
```

These fields attest that the dataset and its rights, adjustment basis, completed candles, and complete exchange-session calendar have been independently verified. Each value must be the JSON boolean `true`. Missing, false, or unrecognized values produce `insufficient data` and no performance results. The evaluator cannot independently validate the attestation. In particular, a calendar and candle list that both omit a session may pass structural checks if a human incorrectly attests to calendar completeness. Synthetic fixtures exercise the gate and do not validate a strategy.
