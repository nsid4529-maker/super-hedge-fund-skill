#!/bin/sh
# Usage: fetch_prices.sh DATA_DIR   Yahoo monthly prices plus last week's UK REIT prices.
set -e
mkdir -p "$1"; cd "$1"
B=https://query1.finance.yahoo.com/v8/finance/chart
for s in SPY EFA IEF VNQ IUKP.L ISF.L ^IRX ^TNX EQIX DLR RSVR WMG UMG.AS; do
  u=$(printf %s "$s" | sed 's/\^/%5E/')
  curl -sf -A "Mozilla/5.0 research" -o "$s.json" "$B/$u?period1=946684800&period2=1797897600&interval=1mo&events=div"
done
for s in SGRO BBOX LMP LAND BLND SHC DLN GPE WKP HLCL HMSO SUPR NRR PHP THRL UTG GRI SAFE BYG SREI CREI RGL AEWU VIP AIRE CLI PLD; do
  t=$s.L; [ $s = PLD ] && t=PLD
  curl -sf -A "Mozilla/5.0 research" -o "uk_$s.json" "$B/$t?range=5d&interval=1d"
done
curl -sf -A "Mozilla/5.0 research" -o uk_GBPUSD.json "$B/GBPUSD=X?range=5d&interval=1d"
