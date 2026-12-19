# Research roadmap

## Purpose and guardrails

This backlog tracks a careful investigation into whether a fixed, reproducible market rule has evidence of a historical after-cost edge and merits further study. It cannot guarantee profit or establish what anyone should buy. Historical candlestick patterns are observations; they become testable claims only when the rule, data, timing, costs, and evaluation period are specified in advance.

Research tools remain offline and read-only unless a task explicitly documents otherwise. Do not connect a brokerage account, submit orders, or treat a research result as a trade instruction. Keep licensed market data and captured snapshots outside version control. Never weaken a data-quality gate to obtain a performance result. Stop with **insufficient data** when a requirement cannot be verified.

## Current status

| Stage | Status | Exit condition |
|---|---|---|
| Research foundations and data-quality checks | In place | Offline quality report, memo, and Yahoo raw-volume research decoder document their limits. |
| Task 1 preregistration and evaluator | In place; result is **insufficient data** | Fixed SPY daily hypothesis, cost model, chronology, benchmark, and human-verification gate are documented in [TASK1.md](TASK1.md). No suitable verified input/calendar has been supplied. |
| 1. Obtain eligible historical input | **Blocked** | Suitable SPY daily OHLC and a separately verified complete session calendar, with acceptable use rights and full provenance. |
| 2. Verify data and calendar | Tooling in progress; verification blocked on R1 | Independent checks pass and are recorded; invalid, missing, incomplete, or ambiguous data fail closed. |
| 3. Run the preregistered test | Not started | Task 1 runs unchanged on verified input; publish all required metrics and limitations, or retain insufficient-data status. |
| 4. Quantify uncertainty and robustness | Not started | Predeclared statistical and sensitivity analyses distinguish repeatable evidence from sampling noise without tuning the holdout. |
| 5. Check generalization | Not started | A predeclared broader instrument set and protocol are evaluated with comparable quality and cost rules. |
| 6. Prospective shadow observation | Not started | Only after prior gates: time-stamped hypothetical signals and outcomes are tracked without orders and compared against predeclared benchmarks. |

## Backlog

### R1 — Obtain eligible SPY history and calendar

**Priority:** P0 — prerequisite  
**Status:** Blocked on a suitable dataset and calendar.

Find a daily SPY regular-session OHLC source covering 2019-12-30 through 2024-12-31, with consistent split- and distribution-adjusted prices. Independently establish the provider, instrument identity, data-use and redistribution rights, adjustment convention, candle finality, and complete session calendar. The calendar must come from an authoritative source independent of the price rows. Record source URLs, retrieval time, version or checksum, license terms, and verification evidence outside the repository. Do not put licensed rows or credentials in Git. If lawful use or completeness cannot be established, stop and report insufficient data.

Source investigation (2026-12-19): NYSE published holiday schedules for [2020–2022](https://ir.theice.com/press/news-details/2019/NYSE-Group-Announces-2020-2021-and-2022-Holiday-and-Early-Closings-Calendar/default.aspx) and [2023–2024](https://ir.theice.com/press/news-details/2022/NYSE-Group-Announces-2023-2024-and-2025-Holiday-and-Early-Closings-Calendar/default.aspx). These are starting evidence, not a verified complete calendar; check changes and exceptional closures independently. [Alpha Vantage's daily adjusted endpoint](https://www.alphavantage.co/documentation/) documents raw OHLC and adjusted close, rather than an already consistently adjusted OHLC series, and requires premium access. Its suitability, permissions, and adjustment methodology for this task remain unverified. Do not treat the endpoint or a derived series as eligible without that verification.

See [DATA_SOURCES.md](DATA_SOURCES.md) for additional candidate sources, calendar updates, and the evidence needed before attestation. A provisional calendar agrees with a separate calendar package, but remains unverified for this task. Tiingo documents adjusted OHLC but requires account access, and its applicable use and publication rights still need verification.

**Done when:** A human can document each required verification in the Task 1 input; a reviewer can reproduce provenance checks without access to private credentials; no data license is violated.

### R2 — Independently validate sessions and data quality

**Priority:** P0 — required before evaluation  
**Status:** Offline calendar comparison available; independent data and calendar verification remain blocked on R1.

Compare the supplied date sequence with a separately sourced authoritative exchange calendar for the full preregistered interval. Check instrument, timezone/session definition, duplicate or missing dates, ordering, OHLC validity, adjusted-price consistency, and candle finality. Add or use offline validation that rejects omissions, extras, duplicates, and malformed rows. Do not treat a self-attested calendar and matching candles as independent proof of completeness.

Run `python research/check_calendar.py path/to/task1-input.json path/to/reference-calendar.json` from the repository root. The second file is a JSON array of ISO session dates spanning exactly 2019-12-30 through 2024-12-31, independently compiled and verified against authoritative exchange records. Both files stay outside the repository. The output records SHA-256 hashes of the exact input files so the comparison can be tied to a later evaluation. Exit status 0 means the date lists match and the Task 1 input passes its structural checks; 1 means sessions differ; 2 means input is invalid. The command neither establishes calendar completeness or independence nor verifies licensing, adjustments, source, or finality. A human must still verify and attest to all requirements before evaluation.

**Done when:** The calendar and series pass documented independent checks; a negative fixture that omits a real session fails; verification evidence is retained outside version control and the dataset license permits the intended analysis.

### R3 — Execute Task 1 without changing the preregistration

**Priority:** P0 — after R1 and R2  
**Status:** Not started; current result remains insufficient data.

Run `research/task1.py` only with input meeting every requirement in [TASK1.md](TASK1.md). Keep the hypothesis, costs, benchmark, chronology, and untouched test period fixed. Report the outcome, signals, sessions, strategy and benchmark returns, drawdowns, and 0/10/25 bps-per-side sensitivity. Preserve the exact input checksum, evaluator commit, command, and full output outside the repository. If the result is invalid, changes materially with costs, or fails the preregistered criterion, report that plainly; do not tune and rerun the same holdout.

**Done when:** Results are reproducible from the documented input and exact code revision, with no unreported exclusions or post-hoc rule changes. A positive historical result is only preliminary evidence, not a profit guarantee or recommendation.

### R4 — Measure uncertainty and sensitivity

**Priority:** P1 — only after a valid R3 result  
**Status:** Not started.

Before looking at additional results, specify suitable uncertainty estimates for serially dependent financial returns, minimum sample expectations, and sensitivity analyses. Include plausible cost, execution, and market-regime assumptions. Report how many hypotheses or variants were tried; preserve negative and null results. Do not select parameters based on the untouched test period. If inference is too weak, label it inconclusive.

**Done when:** The protocol and decision thresholds are preregistered, independent of the R3 holdout; uncertainty and multiple-testing risks are reported alongside point estimates.

### R5 — Test generalization on a preregistered universe

**Priority:** P1 — after R4 is defined  
**Status:** Not started.

Define the instrument universe, inclusion dates, survivorship treatment, data requirements, benchmark, and costs before evaluating it. Use a fixed rule without per-instrument tuning. Validate each instrument’s source, license, calendar, adjustments, finality, and missing data independently. Report every instrument, including failures and negative outcomes.

**Done when:** Results cover the complete preregistered universe with comparable data-quality gates and no omitted failures. Generalization still does not show that future returns will be profitable.

### R6 — Prospective shadow tracking, with no orders

**Priority:** P2 — only if prior evidence justifies it  
**Status:** Not started.

If the preceding stages provide robust, repeatable evidence, preregister a forward observation period and timestamp hypothetical signals before outcomes are known. Define availability, decision timing, benchmark, realistic execution costs, missing-data handling, and stop criteria. Record delayed or corrected observations and avoid changing the rule mid-period. This remains paper research: no brokerage credentials, order routing, or real trades.

**Done when:** The full observation period is reported with every signal, missed/invalid observation, benchmark, costs, and limitations. A favorable shadow result is not proof of future profit and does not authorize real trading.

## Review rule

A stage cannot be marked complete solely because code or synthetic tests pass. Tests show that the implementation follows its specified mechanics; they do not validate provider data, licensing, market assumptions, or profitability. Update status only with evidence linked to the exact dataset and code revision. Record failed checks and decisions to stop.
