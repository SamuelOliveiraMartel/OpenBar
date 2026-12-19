package market

import (
	"bytes"
	"encoding/json"
	"fmt"
	"math"
	"time"
)

// YahooVolumeSnapshot records raw provider rows, separately from chart bars.
type YahooVolumeSnapshot struct {
	Kind       string           `json:"kind"`
	Ticker     string           `json:"yahoo_ticker"`
	Interval   string           `json:"requested_interval"`
	CapturedAt time.Time        `json:"captured_at"`
	Rows       []YahooVolumeRow `json:"rows"`
}
type YahooVolumeRow struct {
	OpenTime      int64    `json:"open_time_ms"`
	Volume        *float64 `json:"volume"`
	VolumeStatus  string   `json:"volume_status"`
	SessionFilter string   `json:"session_filter"`
}

// DecodeYahooVolumeSnapshot consumes a captured response; it performs no requests.
func DecodeYahooVolumeSnapshot(body []byte, ticker, interval string, captured time.Time) (YahooVolumeSnapshot, error) {
	if ticker == "" || captured.IsZero() {
		return YahooVolumeSnapshot{}, fmt.Errorf("ticker and capture time are required")
	}
	if granularity(interval) == 0 {
		return YahooVolumeSnapshot{}, fmt.Errorf("valid requested Yahoo interval is required")
	}
	var r struct {
		Chart struct {
			Result []struct {
				Meta struct {
					Sessions    json.RawMessage `json:"tradingPeriods"`
					Granularity string          `json:"dataGranularity"`
				} `json:"meta"`
				Timestamp  []int64 `json:"timestamp"`
				Indicators struct {
					Quote []struct {
						Open, High, Low, Close []*float64
						Volume                 json.RawMessage `json:"volume"`
					} `json:"quote"`
				} `json:"indicators"`
			} `json:"result"`
			Error json.RawMessage `json:"error"`
		} `json:"chart"`
	}
	if err := json.Unmarshal(body, &r); err != nil {
		return YahooVolumeSnapshot{}, err
	}
	if len(r.Chart.Error) > 0 && !bytes.Equal(r.Chart.Error, []byte("null")) {
		return YahooVolumeSnapshot{}, fmt.Errorf("Yahoo response reports an error")
	}
	if len(r.Chart.Result) != 1 || len(r.Chart.Result[0].Indicators.Quote) != 1 {
		return YahooVolumeSnapshot{}, fmt.Errorf("unexpected chart shape")
	}
	res := r.Chart.Result[0]
	if !sameSize(res.Meta.Granularity, interval) {
		return YahooVolumeSnapshot{}, fmt.Errorf("asked for %s bars, got %s", interval, res.Meta.Granularity)
	}
	q := res.Indicators.Quote[0]
	var values []json.RawMessage
	arrayStatus := ""
	if len(q.Volume) == 0 || bytes.Equal(q.Volume, []byte("null")) {
		arrayStatus = "absent_array"
	} else if json.Unmarshal(q.Volume, &values) != nil {
		arrayStatus = "invalid_array"
	}
	sessions := tradingPeriods(res.Meta.Sessions)
	j := 0
	out := YahooVolumeSnapshot{Kind: "yahoo_volume_research_snapshot", Ticker: ticker, Interval: interval, CapturedAt: captured.UTC(), Rows: make([]YahooVolumeRow, 0, len(res.Timestamp))}
	// Any invalid entry makes parseChart reject the entire response.
	invalid := arrayStatus == "invalid_array"
	for _, v := range values {
		if bytes.Equal(v, []byte("null")) {
			continue
		}
		var n float64
		if json.Unmarshal(v, &n) != nil || math.IsNaN(n) || math.IsInf(n, 0) {
			invalid = true
		}
	}
	for i, ts := range res.Timestamp {
		row := YahooVolumeRow{OpenTime: ts * 1000, SessionFilter: "unknown"}
		switch {
		case arrayStatus != "":
			row.VolumeStatus = arrayStatus
		case i >= len(values):
			row.VolumeStatus = "short_array"
		case bytes.Equal(values[i], []byte("null")):
			row.VolumeStatus = "null"
		default:
			var n float64
			if json.Unmarshal(values[i], &n) != nil || math.IsNaN(n) || math.IsInf(n, 0) {
				row.VolumeStatus = "invalid"
			} else {
				row.Volume = &n
				row.VolumeStatus = "known"
			}
		}
		if !invalid && at(q.Open, i) != nil && at(q.High, i) != nil && at(q.Low, i) != nil && at(q.Close, i) != nil {
			for j < len(sessions) && sessions[j].end <= ts {
				j++
			}
			row.SessionFilter = "retained"
			if len(sessions) > 0 && (j == len(sessions) || ts < sessions[j].start) && (row.Volume == nil || *row.Volume == 0) {
				row.SessionFilter = "discarded"
			}
		}
		out.Rows = append(out.Rows, row)
	}
	return out, nil
}
