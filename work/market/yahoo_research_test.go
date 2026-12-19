package market

import (
	"bytes"
	"encoding/json"
	"fmt"
	"reflect"
	"testing"
	"time"
)

func TestYahooVolumeResearch(t *testing.T) {
	for _, tc := range []struct {
		name, vol, status, filter string
		known                     bool
	}{
		{"absent", "", "absent_array", "discarded", false},
		{"short", `,"volume":[]`, "short_array", "discarded", false},
		{"null", `,"volume":[null]`, "null", "discarded", false},
		{"zero", `,"volume":[0]`, "known", "discarded", true},
		{"positive", `,"volume":[9]`, "known", "retained", true},
		{"invalid", `,"volume":["bad"]`, "invalid", "unknown", false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			body := fmt.Sprintf(`{"chart":{"result":[{"meta":{"dataGranularity":"1h","tradingPeriods":[[{"start":7200,"end":10800}]]},"timestamp":[3600],"indicators":{"quote":[{"open":[1],"high":[1],"low":[1],"close":[1]%s}]}}]}}`, tc.vol)
			s, e := DecodeYahooVolumeSnapshot([]byte(body), "TQGD.TO", "1h", time.Unix(100, 0))
			if e != nil {
				t.Fatal(e)
			}
			if len(s.Rows) != 1 {
				t.Fatal(s)
			}
			r := s.Rows[0]
			if r.VolumeStatus != tc.status || r.SessionFilter != tc.filter || (r.Volume != nil) != tc.known || r.OpenTime != 3600000 {
				t.Fatalf("%+v", r)
			}
		})
	}
}

func TestYahooResearchFilterAndChartIndependence(t *testing.T) {
	body := []byte(`{"chart":{"result":[{"meta":{"dataGranularity":"1h","tradingPeriods":[[{"start":7200,"end":14400}]]},"timestamp":[3600,7200,10800,14400,18000],"indicators":{"quote":[{"open":[1,1,1,1,null],"high":[1,1,1,1,1],"low":[1,1,1,1,1],"close":[1,1,1,1,1],"volume":[0,null,0,9,1]}]}}]}}`)
	before, err := parseChart(body, "1h")
	if err != nil {
		t.Fatal(err)
	}
	capture := time.Date(2026, 12, 18, 12, 0, 0, 0, time.UTC)
	s, err := DecodeYahooVolumeSnapshot(body, "TQGD.TO", "1h", capture)
	if err != nil {
		t.Fatal(err)
	}
	if s.Ticker != "TQGD.TO" || !s.CapturedAt.Equal(capture) {
		t.Fatalf("metadata: %+v", s)
	}
	expected := []string{"discarded", "retained", "retained", "retained", "unknown"}
	for i, want := range expected {
		if s.Rows[i].SessionFilter != want {
			t.Errorf("row %d: %+v", i, s.Rows[i])
		}
	}
	if *s.Rows[0].Volume != 0 || s.Rows[1].Volume != nil || *s.Rows[3].Volume != 9 {
		t.Fatalf("volumes: %+v", s.Rows)
	}
	data, err := json.Marshal(s)
	if err != nil {
		t.Fatal(err)
	}
	if !bytes.Contains(data, []byte(`"volume":null`)) {
		t.Fatalf("missing null: %s", data)
	}
	after, err := parseChart(body, "1h")
	if err != nil || !reflect.DeepEqual(before, after) {
		t.Fatalf("chart changed: %+v %+v %v", before, after, err)
	}
	for _, r := range s.Rows[:4] {
		found := false
		for _, b := range before.Bars {
			if b.T == r.OpenTime {
				found = true
			}
		}
		if found != (r.SessionFilter == "retained") {
			t.Errorf("filter differs from chart: %+v", r)
		}
	}
	bad := bytes.Replace(body, []byte(`"volume":[0,null,0,9,1]`), []byte(`"volume":[0,null,0,9,"bad"]`), 1)
	s, err = DecodeYahooVolumeSnapshot(bad, "TQGD.TO", "1h", capture)
	if err != nil {
		t.Fatal(err)
	}
	for _, r := range s.Rows {
		if r.SessionFilter != "unknown" {
			t.Errorf("malformed response: %+v", r)
		}
	}
	if _, err = parseChart(bad, "1h"); err == nil {
		t.Fatal("chart accepted malformed volume")
	}
}

func TestYahooResearchIntervalValidation(t *testing.T) {
	for _, tc := range []struct {
		name, requested, response string
		wantErr                   bool
	}{
		{"matching", "1h", "1h", false},
		{"hour alias response", "1h", "60m", false},
		{"hour alias request", "60m", "1h", false},
		{"mismatch", "1h", "1d", true},
		{"empty response", "1h", "", true},
		{"missing response", "1h", "<missing>", true},
		{"missing request", "", "1h", true},
		{"invalid request", "bogus", "bogus", true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			meta := fmt.Sprintf(`"dataGranularity":%q`, tc.response)
			if tc.response == "<missing>" {
				meta = ""
			}
			body := fmt.Sprintf(`{"chart":{"result":[{"meta":{%s},"timestamp":[3600],"indicators":{"quote":[{"open":[1],"high":[1],"low":[1],"close":[1],"volume":[0]}]}}]}}`, meta)
			snapshot, err := DecodeYahooVolumeSnapshot([]byte(body), "TEST", tc.requested, time.Unix(100, 0))
			if (err != nil) != tc.wantErr {
				t.Fatalf("error = %v, want error %v", err, tc.wantErr)
			}
			if !tc.wantErr && (snapshot.Interval != tc.requested || len(snapshot.Rows) != 1 || snapshot.Rows[0].SessionFilter != "retained") {
				t.Fatalf("snapshot: %+v", snapshot)
			}
		})
	}
}
