"""
Test Bloomberg connection and available forward P/E fields
"""

import blpapi
from datetime import datetime

# Test with a single ticker
TEST_TICKER = "MSFT US Equity"

# Try various forward P/E field names
FIELDS_TO_TEST = [
    "BEST_FWD_PE_RATIO",
    "FWD_PE_RATIO",
    "PE_RATIO",
    "BEST_PE_RATIO",
    "FORWARD_PE_RATIO",
    "EQY_WEIGHTED_AVG_PX_TGT_FWD_P_E",
]

def test_reference_data():
    """Test reference data request (current values)"""
    print("="*60)
    print("Testing Reference Data Request (Current Values)")
    print("="*60)

    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        print("Failed to start session - Is Bloomberg Terminal running?")
        return False

    if not session.openService("//blp/refdata"):
        print("Failed to open service")
        session.stop()
        return False

    print(f"\nConnected! Testing fields for {TEST_TICKER}\n")

    refDataService = session.getService("//blp/refdata")
    request = refDataService.createRequest("ReferenceDataRequest")
    request.append("securities", TEST_TICKER)

    for field in FIELDS_TO_TEST:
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
                    securityData = securityDataArray.getValueAsElement(0)

                    if securityData.hasElement("fieldData"):
                        fieldData = securityData.getElement("fieldData")

                        for field in FIELDS_TO_TEST:
                            if fieldData.hasElement(field):
                                try:
                                    value = fieldData.getElementAsFloat(field)
                                    results[field] = value
                                    print(f"OK {field}: {value}")
                                except:
                                    print(f"-- {field}: exists but error reading value")
                            else:
                                print(f"-- {field}: field not found")

                    if securityData.hasElement("securityError"):
                        error = securityData.getElement("securityError")
                        print(f"Security Error: {error}")

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

    return results

def test_historical_data(field):
    """Test historical data request"""
    print(f"\n{'='*60}")
    print(f"Testing Historical Data for field: {field}")
    print(f"{'='*60}")

    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        print("Failed to start session")
        return False

    if not session.openService("//blp/refdata"):
        print("Failed to open service")
        session.stop()
        return False

    refDataService = session.getService("//blp/refdata")
    request = refDataService.createRequest("HistoricalDataRequest")
    request.append("securities", TEST_TICKER)
    request.append("fields", field)

    # Last 6 months of data, monthly
    end_date = datetime.now()
    start_date = datetime(2023, 1, 1)

    request.set("startDate", start_date.strftime("%Y%m%d"))
    request.set("endDate", end_date.strftime("%Y%m%d"))
    request.set("periodicitySelection", "MONTHLY")

    print(f"Requesting data from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")

    session.sendRequest(request)

    data_count = 0
    try:
        while True:
            event = session.nextEvent(500)
            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                for msg in event:
                    securityData = msg.getElement("securityData")

                    if securityData.hasElement("fieldData"):
                        fieldDataArray = securityData.getElement("fieldData")
                        num_points = fieldDataArray.numValues()
                        print(f"Found {num_points} data points")

                        # Show first few points
                        for i in range(min(5, num_points)):
                            fieldData = fieldDataArray.getValueAsElement(i)
                            date = fieldData.getElementAsDatetime("date")

                            if fieldData.hasElement(field):
                                try:
                                    value = fieldData.getElementAsFloat(field)
                                    print(f"  {date}: {value}")
                                    data_count += 1
                                except:
                                    print(f"  {date}: error reading value")

                        if num_points > 5:
                            print(f"  ... and {num_points - 5} more points")
                            data_count += num_points - 5

                    if securityData.hasElement("securityError"):
                        error = securityData.getElement("securityError")
                        print(f"Error: {error}")

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

    print(f"Total data points: {data_count}")
    return data_count > 0

if __name__ == "__main__":
    print("\nBloomberg Field Tester")
    print("Testing connection and field availability\n")

    # Test 1: Reference data (current values)
    ref_results = test_reference_data()

    if not ref_results:
        print("\n" + "="*60)
        print("No fields returned any data!")
        print("Please make sure:")
        print("1. Bloomberg Terminal is running")
        print("2. You are logged in")
        print("3. Your license includes API access")
        print("="*60)
    else:
        print(f"\n{'='*60}")
        print("Working fields found! Testing historical data...")
        print(f"{'='*60}")

        # Test 2: Try historical data with the first working field
        working_field = list(ref_results.keys())[0]
        test_historical_data(working_field)

        print(f"\n{'='*60}")
        print("Summary:")
        print(f"{'='*60}")
        print(f"Working fields for current data: {list(ref_results.keys())}")
        print("\nUse one of these fields in the main download script.")
