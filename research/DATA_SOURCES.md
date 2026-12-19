# Task 1 data-source investigation

This is a source investigation, not approval of a dataset. No price history was downloaded or inspected. The result remains insufficient data until the requirements in [TASK1.md](TASK1.md) are independently verified and a human attests to them.

## Candidate price sources

| Source | Published description | Outstanding checks |
|---|---|---|
| [Tiingo end-of-day](https://www.tiingo.com/documentation/end-of-day) | Documents adjusted open, high, low and close, using a methodology incorporating splits and dividends. Access requires a token. | Confirm SPY coverage, regular-session definition, finality, consistent adjustment basis, account entitlements, and rights for the intended research and any resulting publication. The [pricing page](https://www.tiingo.com/about/pricing) describes internal-use limits; its [terms](https://www.tiingo.com/tos/) impose restrictions on redistribution. Do not assume publication is allowed. |
| [Barchart SPY historical download](https://www.barchart.com/stocks/quotes/SPY/historical-download) | Describes daily historical data, split adjustments and an optional dividend adjustment. | Confirm full date coverage, that all OHLC fields use a consistent basis, session definition, finality, access and rights. |
| [Alpha Vantage daily adjusted](https://www.alphavantage.co/documentation/) | Documents raw OHLC alongside adjusted close and corporate actions. | The listed response is not a ready-made consistently adjusted OHLC series. Confirm whether an eligible series can be obtained or derived under the preregistration, and verify its methodology, premium access and rights. |

Provider documentation does not independently prove that a particular downloaded series is correct or licensed for this project. Do not select a source by inspecting Task 1 performance. Keep raw data, account credentials and private verification records outside the repository.

## Calendar evidence

The NYSE Group published holiday schedules covering [2019–2021](https://ir.theice.com/press/news-details/2018/NYSE-Group-Announces-2019-2020-and-2021-Holiday-and-Early-Closings-Calendar/default.aspx), [2020–2022](https://ir.theice.com/press/news-details/2019/NYSE-Group-Announces-2020-2021-and-2022-Holiday-and-Early-Closings-Calendar/default.aspx), and an updated [2022–2024 schedule](https://ir.theice.com/press/news-details/2021/NYSE-Group-Announces-2022-2023-and-2024-Holiday-and-Early-Closings-Calendar/default.aspx). The updated schedule includes the June 20, 2022 Juneteenth closure, which an earlier published schedule could not include. Early-close days are sessions, not full-day holidays.

These schedules are starting evidence, not a complete, independently verified session list. Establish SPY's relevant exchange calendar, check later changes and exceptional closures, and independently verify every required session from 2019-12-30 through 2024-12-31. Record the source versions, retrieval dates, construction method and evidence outside the repository. Only then compare the independently constructed calendar with the price data using `research/check_calendar.py`. Matching lists do not establish independence or completeness.

`python research/provisional_calendar.py` prints a provisional JSON session array built from weekdays and the published full-day holidays above, including the updated 2022 Juneteenth schedule. It retains scheduled early-close days. This is an aid to review, not a verified exchange calendar: unscheduled closures, transcription errors, and other changes have not been independently ruled out. Do not use it as the verified reference or attest to completeness without independent checks. Redirect it to a file outside the repository if needed.

On 2026-12-19 the provisional dates were compared with the XNYS calendar from the separately maintained `exchange_calendars` Python package version 4.5.6 for the entire required interval. The sets matched. This is a useful cross-check, not authoritative proof: the two sources may share assumptions or miss the same exception. The package was installed outside the repository solely for this check and is not a project dependency.

## Verification record

Before any evaluation, retain a record with the provider and instrument identity; source and account terms applicable to this exact use; retrieval time and file checksum; date coverage and session definition; adjustment methodology and checks against independent corporate-action evidence; candle finality and correction policy; independently sourced calendar and exception checks; and the results of structural and calendar comparisons. Identify the human reviewer and date for every attestation. Record unresolved items as unverified, and stop rather than filling them in by assumption. Verify whether derived metrics or other output may be shared before publishing them.

The calendar comparison reports hashes of both exact input files. Rerun it after any input edit, including human attestation, and retain its output with the evaluator revision and command. A matching hash links a check to a file; it does not verify its accuracy or usage rights.
