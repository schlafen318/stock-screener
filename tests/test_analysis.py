"""
Quick test script to verify stock_analysis module works
"""
from stock_analysis import analyze_stock
import json

# Test with a simple ticker
ticker = "MSFT US Equity"
print(f"Testing analysis for {ticker}...")
print("=" * 60)

try:
    results, error = analyze_stock(ticker)

    if error:
        print(f"ERROR: {error}")
    else:
        print(f"SUCCESS! Analysis completed.")
        print(f"\nCurrent Price: ${results['current']['price']}")
        print(f"Forward EPS: ${results['forward_eps']}")
        print(f"EPS Growth Rate: {results['eps_projections']['growth_rate_6m']}%")

        # Check if visualization data is present
        if 'eps_history' in results:
            print(f"\nEPS History data points: {len(results['eps_history'])}")
        else:
            print("\nWARNING: eps_history not in results")

        if 'growth_calculation' in results:
            print(f"Growth calculation data points: {len(results['growth_calculation'])}")
        else:
            print("\nWARNING: growth_calculation not in results")

        # Print sample of the data
        if 'eps_history' in results and results['eps_history']:
            print(f"\nFirst EPS history entry: {results['eps_history'][0]}")
            print(f"Last EPS history entry: {results['eps_history'][-1]}")

        if 'growth_calculation' in results and results['growth_calculation']:
            print(f"\nFirst growth calc entry: {results['growth_calculation'][0]}")
            print(f"Last growth calc entry: {results['growth_calculation'][-1]}")

        print("\n" + "=" * 60)
        print("Full results structure:")
        print(json.dumps(results, indent=2, default=str))

except Exception as e:
    print(f"EXCEPTION: {e}")
    import traceback
    traceback.print_exc()
