// yahoo-research decodes an already captured response without network access.
package main

import (
	"candle/market"
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"time"
)

func main() {
	ticker := flag.String("ticker", "", "Yahoo ticker")
	interval := flag.String("interval", "", "requested Yahoo response interval")
	captured := flag.String("captured-at", "", "capture time in RFC3339 with timezone")
	flag.Parse()
	if flag.NArg() != 1 {
		fmt.Fprintln(os.Stderr, "usage: yahoo-research -ticker TICKER -interval INTERVAL -captured-at RFC3339 response.json")
		os.Exit(2)
	}
	t, err := time.Parse(time.RFC3339, *captured)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	body, err := os.ReadFile(flag.Arg(0))
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	snapshot, err := market.DecodeYahooVolumeSnapshot(body, *ticker, *interval, t)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err = enc.Encode(snapshot); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
