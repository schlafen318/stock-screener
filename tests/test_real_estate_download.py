"""
Test script to debug Real Estate sector P/E download issue
"""
import sys
sys.path.insert(0, '../src')

from app import convert_to_bloomberg_ticker, download_bloomberg_data
from datetime import datetime, timedelta

# Real Estate sector tickers as they come from sector_stocks.py
tickers = ['AMT US', 'PLD US', 'CCI US', 'EQIX US', 'PSA US', 'WELL US', 'SPG US', 'DLR US', 'O US', 'VICI US']

print("=" * 60)
print("Testing Real Estate Sector Ticker Conversion")
print("=" * 60)

# Test ticker conversion
print("\n1. Testing ticker conversion:")
for t in tickers:
    converted = convert_to_bloomberg_ticker(t)
    print(f"  {t:15} -> {converted}")

# Test downloading data
print("\n2. Testing Bloomberg data download:")
print("   Date range: Last 1 year, Monthly frequency")

end_date = datetime.now()
start_date = end_date - timedelta(days=365)

print(f"   Start: {start_date.strftime('%Y-%m-%d')}")
print(f"   End: {end_date.strftime('%Y-%m-%d')}")
print(f"   Tickers: {tickers}")

try:
    data, error = download_bloomberg_data(
        field_name='forward_pe',
        start_date=start_date,
        end_date=end_date,
        frequency='MONTHLY',
        custom_tickers=tickers
    )
    
    if error:
        print(f"\n   ERROR: {error}")
    elif data:
        print(f"\n   SUCCESS! Retrieved {len(data)} data points")
        # Show sample
        unique_tickers = set(d['Ticker'] for d in data)
        print(f"   Tickers with data: {unique_tickers}")
    else:
        print("\n   No data returned (empty result)")
        
except Exception as e:
    print(f"\n   EXCEPTION: {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()

