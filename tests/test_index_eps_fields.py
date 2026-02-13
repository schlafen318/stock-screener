"""
Test script to check which EPS fields are available for indices
"""
import blpapi
from datetime import datetime, timedelta

# Test with a few indices
TEST_TICKERS = [
    "SPX Index",      # S&P 500
    "MXWD Index",     # MSCI World
    "NKY Index",      # Nikkei
]

# Potential EPS fields to test
EPS_FIELDS_TO_TEST = [
    "BEST_EPS",           # Best forward EPS estimate
    "TRAIL_12M_EPS",      # Trailing 12M EPS
    "EST_EPS",            # Estimated EPS
    "EARN_YLD",           # Earnings Yield (E/P ratio)
    "EARN_YLD_HIST",      # Historical Earnings Yield
    "TOT_EARN_YLD",       # Total Earnings Yield
    "INDEX_MEMBERS_EPS",  # Index members EPS
    "EQY_WEIGHTED_AVG_EPS", # Equity weighted average EPS
]

def test_eps_fields():
    print("Connecting to Bloomberg...")

    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        print("Failed to start Bloomberg session")
        return

    if not session.openService("//blp/refdata"):
        session.stop()
        print("Failed to open Bloomberg service")
        return

    refDataService = session.getService("//blp/refdata")

    # Test Reference Data Request (current values)
    print("\n" + "="*80)
    print("Testing Reference Data Request (Current Values)")
    print("="*80)

    request = refDataService.createRequest("ReferenceDataRequest")

    for ticker in TEST_TICKERS:
        request.append("securities", ticker)

    for field in EPS_FIELDS_TO_TEST:
        request.append("fields", field)

    session.sendRequest(request)

    results = {}

    try:
        while True:
            event = session.nextEvent(500)

            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                for msg in event:
                    securityDataArray = msg.getElement("securityData")

                    for i in range(securityDataArray.numValues()):
                        securityData = securityDataArray.getValueAsElement(i)
                        ticker = securityData.getElementAsString("security")

                        if ticker not in results:
                            results[ticker] = {}

                        if securityData.hasElement("fieldData"):
                            fieldData = securityData.getElement("fieldData")

                            for field in EPS_FIELDS_TO_TEST:
                                if fieldData.hasElement(field):
                                    try:
                                        value = fieldData.getElementAsFloat(field)
                                        results[ticker][field] = value
                                    except:
                                        try:
                                            value = fieldData.getElement(field)
                                            results[ticker][field] = str(value)
                                        except:
                                            results[ticker][field] = "ERROR"
                                else:
                                    results[ticker][field] = "N/A"

                        # Check for field exceptions
                        if securityData.hasElement("fieldExceptions"):
                            fieldExceptions = securityData.getElement("fieldExceptions")
                            for j in range(fieldExceptions.numValues()):
                                fieldException = fieldExceptions.getValueAsElement(j)
                                field_id = fieldException.getElementAsString("fieldId")
                                error_info = fieldException.getElement("errorInfo")
                                error_message = error_info.getElementAsString("message")
                                if field_id in EPS_FIELDS_TO_TEST:
                                    results[ticker][field_id] = f"ERROR: {error_message}"

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

    # Print results
    for ticker in TEST_TICKERS:
        print(f"\n{ticker}:")
        print("-" * 80)
        if ticker in results:
            for field in EPS_FIELDS_TO_TEST:
                value = results[ticker].get(field, "NOT FOUND")
                status = "AVAILABLE" if isinstance(value, (int, float)) else "NOT AVAILABLE"
                print(f"  {field:25s} = {str(value):>15s}  [{status}]")
        else:
            print("  No data returned")

if __name__ == "__main__":
    test_eps_fields()
