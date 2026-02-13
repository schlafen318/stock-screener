"""
Debug script to test stock analysis and inspect output
"""
import sys
import json
from stock_analysis import analyze_stock

# Test with MSFT
ticker = "MSFT US Equity"
print(f"Analyzing {ticker}...")
print("=" * 80)

try:
    results, error = analyze_stock(ticker)

    if error:
        print(f"ERROR: {error}")
        sys.exit(1)

    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETED SUCCESSFULLY")
    print("=" * 80)

    # Check visualization data
    print(f"\nVisualization Data Check:")
    print(f"  eps_history in results: {'eps_history' in results}")
    print(f"  growth_calculation in results: {'growth_calculation' in results}")

    if 'eps_history' in results:
        print(f"  eps_history length: {len(results['eps_history'])}")
        if results['eps_history']:
            print(f"  First eps_history entry: {results['eps_history'][0]}")
            print(f"  Last eps_history entry: {results['eps_history'][-1]}")

    if 'growth_calculation' in results:
        print(f"  growth_calculation length: {len(results['growth_calculation'])}")
        if results['growth_calculation']:
            print(f"  First growth_calculation entry: {results['growth_calculation'][0]}")
            print(f"  Last growth_calculation entry: {results['growth_calculation'][-1]}")

    # Save full output to file
    with open('debug_output.json', 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\nFull output saved to debug_output.json")

    print("\n" + "=" * 80)
    print("KEY RESULTS:")
    print("=" * 80)
    print(f"Current Price: ${results['current']['price']}")
    print(f"Forward EPS: ${results['forward_eps']}")
    print(f"EPS Growth Rate: {results['eps_projections']['growth_rate_6m']}%")
    print(f"Base Case 12M Target: ${results['price_targets']['base']['price_12m']}")

except Exception as e:
    print(f"\nEXCEPTION: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
