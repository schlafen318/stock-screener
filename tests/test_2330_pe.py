"""
Test script to debug 2330.TT P/E calculation
"""
from stock_analysis import analyze_stock
import json

ticker = "2330 TT Equity"

print(f"Analyzing {ticker}...")
print("="*80)

results, error = analyze_stock(ticker)

if error:
    print(f"Error: {error}")
else:
    print("\n=== P/E Statistics ===")
    print(f"Mean:   {results['pe_stats']['mean']}")
    print(f"Median: {results['pe_stats']['median']}")
    print(f"Std:    {results['pe_stats']['std']}")
    print(f"Min:    {results['pe_stats']['min']}")
    print(f"Max:    {results['pe_stats']['max']}")
    print(f"Count:  {results['pe_stats']['count']}")

    print("\n=== Price Target P/E Multiples ===")
    print(f"Bear P/E:  {results['price_targets']['bear']['pe']}")
    print(f"Base P/E:  {results['price_targets']['base']['pe']}")
    print(f"Bull P/E:  {results['price_targets']['bull']['pe']}")

    print("\n=== Verification ===")
    mean = results['pe_stats']['mean']
    std = results['pe_stats']['std']

    print(f"Mean (raw):               {mean}")
    print(f"Mean (rounded to 2):      {round(mean, 2)}")
    print(f"Base P/E (from results):  {results['price_targets']['base']['pe']}")
    print(f"Match: {round(mean, 2) == results['price_targets']['base']['pe']}")

    print("\n=== Calculation Check ===")
    calculated_bear = round(mean - std, 2)
    calculated_base = round(mean, 2)
    calculated_bull = round(mean + std, 2)

    print(f"Calculated Bear: {calculated_bear}  vs  Actual: {results['price_targets']['bear']['pe']}")
    print(f"Calculated Base: {calculated_base}  vs  Actual: {results['price_targets']['base']['pe']}")
    print(f"Calculated Bull: {calculated_bull}  vs  Actual: {results['price_targets']['bull']['pe']}")
