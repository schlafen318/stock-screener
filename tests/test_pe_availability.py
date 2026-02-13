"""
Test script to check if forward P/E historical data is available for country/sector indices
"""
import blpapi
from datetime import datetime, timedelta

# List of indices to test
COUNTRY_INDICES = {
    'Developed Markets': [
        "SPX Index",
        "SXXP Index",
        "UKX Index",
        "NKY Index",
        "TPX Index",
        "SX5E Index",
        "DAX Index",
        "CAC Index",
        "IBEX Index",
        "FTSEMIB Index",
        "SMI Index",
        "AS51 Index",
        "SPTSX60 Index",
    ],
    'Emerging Markets': [
        "SHCOMP Index",
        "HSCEI Index",
        "KOSPI Index",
        "TWSE Index",
        "SENSEX Index",
        "IBOV Index",
        "MEXBOL Index",
    ],
    'US Sectors (S&P 500)': [
        "S5INFT Index",
        "S5HLTH Index",
        "S5FINL Index",
        "S5CONS Index",
        "S5COMS Index",
        "S5INDU Index",
        "S5MATR Index",
        "S5ENRS Index",
        "S5UTIL Index",
        "S5RLST Index",
        "S5STAPL Index",
    ]
}

def test_pe_data_availability():
    """Test if forward P/E data is available for each index"""

    print("=" * 80)
    print("Testing Forward P/E Data Availability")
    print("=" * 80)
    print()

    # Connect to Bloomberg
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

    # Test parameters
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365*5)  # Last 5 years

    results = {
        'available': [],
        'no_data': [],
        'errors': []
    }

    for category, tickers in COUNTRY_INDICES.items():
        print(f"\n{'='*80}")
        print(f"{category}")
        print(f"{'='*80}")

        for ticker in tickers:
            try:
                # Request historical forward P/E data
                request = refDataService.createRequest("HistoricalDataRequest")
                request.append("securities", ticker)
                request.append("fields", "BEST_PE_RATIO")
                request.set("startDate", start_date.strftime("%Y%m%d"))
                request.set("endDate", end_date.strftime("%Y%m%d"))
                request.set("periodicitySelection", "MONTHLY")

                # Add override for forward P/E
                overrides = request.getElement("overrides")
                override1 = overrides.appendElement()
                override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
                override1.setElement("value", "BF")

                session.sendRequest(request)

                # Collect data
                data_count = 0
                has_error = False
                error_msg = None

                while True:
                    event = session.nextEvent(500)

                    if event.eventType() == blpapi.Event.RESPONSE or \
                       event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                        for msg in event:
                            securityData = msg.getElement("securityData")

                            # Check for errors
                            if securityData.hasElement("securityError"):
                                has_error = True
                                error = securityData.getElement("securityError")
                                error_msg = str(error)

                            if securityData.hasElement("fieldData"):
                                fieldDataArray = securityData.getElement("fieldData")

                                for j in range(fieldDataArray.numValues()):
                                    fieldData = fieldDataArray.getValueAsElement(j)

                                    if fieldData.hasElement("BEST_PE_RATIO"):
                                        try:
                                            value = fieldData.getElementAsFloat("BEST_PE_RATIO")
                                            if value > 0:
                                                data_count += 1
                                        except:
                                            pass

                    if event.eventType() == blpapi.Event.RESPONSE:
                        break

                # Report results
                if has_error:
                    print(f"  ❌ {ticker:20s} - ERROR: {error_msg}")
                    results['errors'].append({'ticker': ticker, 'error': error_msg})
                elif data_count == 0:
                    print(f"  ⚠️  {ticker:20s} - NO DATA (0 points)")
                    results['no_data'].append(ticker)
                else:
                    print(f"  ✅ {ticker:20s} - {data_count} data points")
                    results['available'].append({'ticker': ticker, 'count': data_count})

            except Exception as e:
                print(f"  ❌ {ticker:20s} - EXCEPTION: {str(e)}")
                results['errors'].append({'ticker': ticker, 'error': str(e)})

    session.stop()

    # Summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    print(f"\n✅ Available ({len(results['available'])} indices):")
    for item in results['available']:
        print(f"   {item['ticker']:20s} - {item['count']} points")

    print(f"\n⚠️  No Data ({len(results['no_data'])} indices):")
    for ticker in results['no_data']:
        print(f"   {ticker}")

    print(f"\n❌ Errors ({len(results['errors'])} indices):")
    for item in results['errors']:
        print(f"   {item['ticker']:20s} - {item['error']}")

    print("\n" + "=" * 80)
    print(f"Total: {len(results['available']) + len(results['no_data']) + len(results['errors'])} indices tested")
    print(f"Success Rate: {len(results['available'])} / {len(results['available']) + len(results['no_data']) + len(results['errors'])} = {len(results['available']) / (len(results['available']) + len(results['no_data']) + len(results['errors'])) * 100:.1f}%")
    print("=" * 80)

if __name__ == "__main__":
    test_pe_data_availability()
