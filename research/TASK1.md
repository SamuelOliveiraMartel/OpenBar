# Research Task 1: preregistration

Recorded before examining any historical performance. This is research, not a trading recommendation.

## Hypothesis and decision

For SPY daily adjusted candles, a close above the previous session's close predicts a positive next-session open-to-close return. The fixed strategy buys at that next open and exits at its close, only after a strictly higher close. Equal or lower closes mean cash. No other signals, stops, parameter searches, or trades are allowed. A result is exploratory and cannot establish causation or future profitability.

Compare compounded strategy return with buy-and-hold from the first session's open to the last session's close, using the same adjusted price basis and costs. Evidence for the hypothesis requires a positive net strategy return and net return above the benchmark in the untouched 2023–2024 test period at the base cost. A failure of either condition is evidence against; a small sample or missing data means insufficient evidence. At least 100 signals in the test period are required. Report both directions of evidence, the signal count, total sessions, benchmark, maximum daily-close drawdown (including starting capital), and sensitivity to costs. This is a descriptive criterion, not a significance test.

## Data and timing

Use independently verified, appropriately licensed, daily SPY regular-session OHLC data for every exchange session from 2019-12-30 through 2024-12-31, with consistent split- and distribution-adjusted OHLC on the same basis. The 2019 sessions provide prior closes for the first evaluation session. Validate instrument, source, redistribution/use rights, adjustment conventions, calendar, absence of missing sessions, and final candle status independently; retain a provenance record outside the repository. Exclude incomplete candles and do not infer missing prices or volumes. Volume is not used. A separately verified complete session calendar is required. Reject an incomplete or invalid row in the required interval rather than skipping it or bridging a gap. The evaluator cannot verify a provider's claims or license; a human must do so before running it. Yahoo TQGD and the existing snapshot tools do not meet these requirements.

The signal uses only the two completed closes immediately before a session. Execution at that session's open and close is a frictional model, not a claim that those prices are obtainable. Fractional full-capital exposure is assumed, with cash earning zero, no taxes, spreads beyond the modeled cost, financing, liquidity limits, or intraday drawdown. At entry and exit deduct 10 basis points of traded value per side, multiplicatively. Run the identical calculation at 0 and 25 basis points per side for sensitivity. Benchmark pays entry and exit costs once per period. Mark open positions at each close; the resulting drawdown is daily-close based and can understate intraday losses.

## Chronology and analysis

Report 2020-01-02 through 2022-12-30 as development context and 2023-01-03 through 2024-12-31 as the untouched test. Start each period independently in cash with equity 1; use only earlier closes for its first signal. Do not tune the rule on either period. Pre-register changes as a new task. If either endpoint, a required session, finality, provenance, adjustment, or licensing cannot be verified, do not claim a historical outcome. Do not substitute a convenient dataset after inspecting its results.

## Result

Insufficient data. No suitably licensed and independently verified historical series and exchange calendar were supplied. No historical performance was inspected or calculated. Evidence for and against, benchmark return, sample size, drawdown and cost sensitivity are unknown. Synthetic tests demonstrate mechanics only and are not evidence of an edge.

## Verification gate

Before evaluation, a human must attest in the input that the dataset, license, adjustments, candle finality, and complete exchange-session calendar have each been independently verified. Every item must be the JSON boolean `true`; missing, false, or unrecognized values return `insufficient data` without performance results. This is an assertion by the person preparing the input, not verification by the evaluator. A supplied calendar and its candles can both omit a session without the program detecting it. The human must check completeness against an authoritative exchange calendar and verify the other claims independently. Even an attested input is rejected if a candle is missing from the supplied calendar or otherwise invalid.
