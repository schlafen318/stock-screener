"""
Test if BEST_EPS and TRAIL_12M_EPS work with HistoricalDataRequest
"""
import blpapi
from datetime import datetime, timedelta

TEST_TICKERS = ["SPX Index", "MXWD Index"]

def test_historical_eps():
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
    request = refDataService.createRequest("HistoricalDataRequest")

    for ticker in TEST_TICKERS:
        request.append("securities", ticker)

    request.append("fields", "BEST_EPS")
    request.append("fields", "TRAIL_12M_EPS")

    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)  # Last 1 year

    request.set("startDate", start_date.strftime("%Y%m%d"))
    request.set("endDate", end_date.strftime("%Y%m%d"))
    request.set("periodicitySelection", "MONTHLY")

    # Add override for forward estimates
    overrides = request.getElement("overrides")
    override1 = overrides.appendElement()
    override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
    override1.setElement("value", "BF")

    session.sendRequest(request)

    results = {}

    try:
        while True:
            event = session.nextEvent(500)

            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                for msg in event:
                    securityData = msg.getElement("securityData")
                    security = securityData.getElementAsString("security")

                    print(f"\n{'='*80}")
                    print(f"Security: {security}")
                    print('='*80)

                    if securityData.hasElement("fieldExceptions"):
                        fieldExceptions = securityData.getElement("fieldExceptions")
                        print(f"\nField Exceptions ({fieldExceptions.numValues()}):")
                        for j in range(fieldExceptions.numValues()):
                            fieldException = fieldExceptions.getValueAsElement(j)
                            field_id = fieldException.getElementAsString("fieldId")
                            error_info = fieldException.getElement("errorInfo")
                            error_message = error_info.getElementAsString("message")
                            print(f"  {field_id}: {error_message}")

                    if securityData.hasElement("fieldData"):
                        fieldDataArray = securityData.getElement("fieldData")
                        num_points = fieldDataArray.numValues()
                        print(f"\nTotal data points: {num_points}")

                        best_eps_count = 0
                        trail_eps_count = 0

                        for j in range(fieldDataArray.numValues()):
                            fieldData = fieldDataArray.getValueAsElement(j)
                            date = fieldData.getElementAsDatetime("date")

                            best_eps = None
                            trail_eps = None

                            if fieldData.hasElement("BEST_EPS"):
                                try:
                                    best_eps = fieldData.getElementAsFloat("BEST_EPS")
                                    best_eps_count += 1
                                except:
                                    pass

                            if fieldData.hasElement("TRAIL_12M_EPS"):
                                try:
                                    trail_eps = fieldData.getElementAsFloat("TRAIL_12M_EPS")
                                    trail_eps_count += 1
                                except:
                                    pass

                            # Print first 3 and last 3 data points
                            if j < 3 or j >= num_points - 3:
                                print(f"  {date.strftime('%Y-%m-%d')}: BEST_EPS={best_eps}, TRAIL_12M_EPS={trail_eps}")

                        print(f"\nSummary:")
                        print(f"  BEST_EPS points: {best_eps_count}/{num_points}")
                        print(f"  TRAIL_12M_EPS points: {trail_eps_count}/{num_points}")

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

if __name__ == "__main__":
    test_historical_eps()
