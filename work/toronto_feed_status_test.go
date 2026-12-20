package main

import (
	"testing"

	"candle/lang"
)

func TestTorontoFeedDelayUnknown(t *testing.T) {
	t.Cleanup(func() { lang.Set("") })
	for _, c := range []struct{ locale, badge, live, tip string }{
		{"", "延迟未知", "实时", "行情来自 Yahoo Finance，延迟未知"},
		{"en", "Delay unknown", "Live", "Data from Yahoo Finance, delay unknown"},
	} {
		lang.Set(c.locale)
		a := yahooApp("TSX:XEQT", "1h", 3_600_000)
		tt := newTester(a, true)
		if !tt.HasText(c.badge) || tt.HasText(c.live) {
			t.Errorf("locale %q: want badge %q and no %q badge", c.locale, c.badge, c.live)
		}
		if got := a.feedTip(a.symbol); got != c.tip {
			t.Errorf("locale %q: tooltip %q, want %q", c.locale, got, c.tip)
		}
	}
}
