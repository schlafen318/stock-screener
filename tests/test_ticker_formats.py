"""
Test script to verify international ticker format conversion
"""

def convert_to_bloomberg_ticker(ticker):
    """Convert various ticker formats to Bloomberg format"""
    ticker = ticker.strip().upper()

    # If already in Bloomberg format (ends with "Equity"), return as is
    if ticker.endswith('EQUITY'):
        return ticker

    # Map of exchange suffixes to Bloomberg codes
    exchange_map = {
        '.TT': ' TT Equity',      # Taiwan
        '.TW': ' TT Equity',      # Taiwan (alternative)
        '.HK': ' HK Equity',      # Hong Kong
        '.JP': ' JP Equity',      # Japan
        '.T': ' JP Equity',       # Japan (alternative)
        '.KS': ' KS Equity',      # South Korea
        '.KQ': ' KQ Equity',      # Korea KOSDAQ
        '.L': ' LN Equity',       # London
        '.SW': ' SW Equity',      # Switzerland
        '.PA': ' FP Equity',      # Paris
        '.DE': ' GR Equity',      # Germany (Xetra)
        '.MI': ' IM Equity',      # Milan
        '.MC': ' SM Equity',      # Madrid
        '.AS': ' NA Equity',      # Amsterdam
        '.BR': ' BB Equity',      # Brussels
        '.ST': ' SS Equity',      # Stockholm
        '.OL': ' NO Equity',      # Oslo
        '.HE': ' FH Equity',      # Helsinki
        '.CN': ' CN Equity',      # China (Shanghai/Shenzhen)
        '.SS': ' CH Equity',      # Shanghai
        '.SZ': ' CH Equity',      # Shenzhen
        '.AX': ' AU Equity',      # Australia
        '.NZ': ' NZ Equity',      # New Zealand
        '.TO': ' CN Equity',      # Toronto
        '.SA': ' BZ Equity',      # Brazil
        '.MX': ' MM Equity',      # Mexico
    }

    # Check if ticker has an exchange suffix
    for suffix, bloomberg_suffix in exchange_map.items():
        if ticker.endswith(suffix):
            # Remove the suffix and add Bloomberg format
            base_ticker = ticker[:-len(suffix)]
            return f"{base_ticker}{bloomberg_suffix}"

    # If no suffix and no "Equity", assume US stock
    if ' ' not in ticker:
        return f"{ticker} US Equity"

    # Otherwise, return as is (might be already formatted differently)
    return ticker

# Test cases
test_cases = [
    # US stocks
    ("AAPL", "AAPL US Equity"),
    ("MSFT", "MSFT US Equity"),
    ("NVDA", "NVDA US Equity"),

    # Taiwan
    ("2330.TT", "2330 TT Equity"),
    ("2454.TW", "2454 TT Equity"),

    # Hong Kong
    ("9988.HK", "9988 HK Equity"),
    ("700.HK", "700 HK Equity"),

    # Japan
    ("7203.JP", "7203 JP Equity"),
    ("6758.T", "6758 JP Equity"),

    # South Korea
    ("005930.KS", "005930 KS Equity"),

    # UK
    ("BP.L", "BP LN Equity"),

    # Germany
    ("SAP.DE", "SAP GR Equity"),

    # Switzerland
    ("NESN.SW", "NESN SW Equity"),

    # Already formatted
    ("AAPL US Equity", "AAPL US EQUITY"),
    ("2330 TT Equity", "2330 TT EQUITY"),
]

print("=" * 80)
print("Testing Ticker Format Conversion")
print("=" * 80)

passed = 0
failed = 0

for input_ticker, expected_output in test_cases:
    result = convert_to_bloomberg_ticker(input_ticker)
    status = "PASS" if result == expected_output else "FAIL"

    if result == expected_output:
        passed += 1
    else:
        failed += 1

    print(f"{status} | {input_ticker:20s} -> {result:30s} (expected: {expected_output})")

print("\n" + "=" * 80)
print(f"Results: {passed} passed, {failed} failed")
print("=" * 80)
