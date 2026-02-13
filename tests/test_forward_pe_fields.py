"""
Test various forward P/E and estimate-based fields
"""

import blpapi

TEST_TICKER = "MSFT US Equity"

# More comprehensive list of potential forward P/E fields
FORWARD_PE_FIELDS = [
    # P/E variations
    "PE_RATIO",
    "BEST_PE_RATIO",
    "PX_TO_TANG_BV_PER_SH",

    # Forward-looking fields
    "FWDPEERROR",
    "BEST_EPS_NTM",
    "BEST_EPS_12M_NTM",
    "EQY_EST_CONSENSUS",

    # Analyst estimates that we can use to calculate forward P/E
    "BEST_EPS_NTM",  # Next 12 months EPS estimate
    "BEST_EPS_GAAP_NTM",
    "EQY_DILUTEDNOTADJSH",
    "BEST_ANALYSTS",

    # Bloomberg proprietary forward estimates
    "BDVD_PR_EX_DT_NEXT",
    "EBIT",

    # Try specific forward periods
    "BEST_EPS",
    "BEST_EPS_1YR_FWD",
    "BEST_EPS_2YR_FWD",
]

def test_fields():
    """Test which fields are available"""
    print("Testing Forward P/E Related Fields")
    print("="*60)

    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        print("Failed to start session")
        return

    if not session.openService("//blp/refdata"):
        print("Failed to open service")
        session.stop()
        return

    refDataService = session.getService("//blp/refdata")
    request = refDataService.createRequest("ReferenceDataRequest")
    request.append("securities", TEST_TICKER)

    for field in FORWARD_PE_FIELDS:
        request.append("fields", field)

    # Also request current price to calculate P/E from EPS estimates
    request.append("fields", "PX_LAST")

    session.sendRequest(request)

    results = {}
    price = None

    try:
        while True:
            event = session.nextEvent(500)
            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                for msg in event:
                    securityDataArray = msg.getElement("securityData")
                    securityData = securityDataArray.getValueAsElement(0)

                    if securityData.hasElement("fieldData"):
                        fieldData = securityData.getElement("fieldData")

                        # Get price first
                        if fieldData.hasElement("PX_LAST"):
                            try:
                                price = fieldData.getElementAsFloat("PX_LAST")
                                print(f"\nCurrent Price: ${price:.2f}\n")
                            except:
                                pass

                        # Test all fields
                        for field in FORWARD_PE_FIELDS:
                            if fieldData.hasElement(field):
                                try:
                                    value = fieldData.getElementAsFloat(field)
                                    results[field] = value

                                    # If it's an EPS field and we have price, calculate P/E
                                    if "EPS" in field and price and value > 0:
                                        forward_pe = price / value
                                        print(f"OK {field}: {value:.2f} (Implied Forward P/E: {forward_pe:.2f})")
                                    else:
                                        print(f"OK {field}: {value}")
                                except Exception as e:
                                    print(f"-- {field}: exists but error - {e}")
                            # Don't print "not found" to reduce clutter

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

    print(f"\n{'='*60}")
    print("Summary of Available Fields:")
    print(f"{'='*60}")
    for field, value in results.items():
        print(f"{field}: {value}")

    return results

if __name__ == "__main__":
    test_fields()
