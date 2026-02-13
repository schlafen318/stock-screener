"""
Test 2-year historical BEST_EPS for RTY Index - matching stock_analysis.py logic
"""
import blpapi
from datetime import datetime, timedelta

ticker = "RTY Index"

print("=" * 60)
print(f"Testing 2-year BEST_EPS history for {ticker}")
print("=" * 60)

# Connect to Bloomberg
sessionOptions = blpapi.SessionOptions()
sessionOptions.setServerHost("localhost")
sessionOptions.setServerPort(8194)
session = blpapi.Session(sessionOptions)

if not session.start():
    print("ERROR: Failed to start Bloomberg session")
    exit(1)

if not session.openService("//blp/refdata"):
    session.stop()
    print("ERROR: Failed to open Bloomberg service")
    exit(1)

refDataService = session.getService("//blp/refdata")

# Test exactly as stock_analysis.py does
request = refDataService.createRequest("HistoricalDataRequest")
request.append("securities", ticker)
request.append("fields", "BEST_EPS")

eps_end_date = datetime.now()
eps_start_date = eps_end_date - timedelta(days=365*2)

print(f"\nDate range: {eps_start_date.strftime('%Y-%m-%d')} to {eps_end_date.strftime('%Y-%m-%d')}")

request.set("startDate", eps_start_date.strftime("%Y%m%d"))
request.set("endDate", eps_end_date.strftime("%Y%m%d"))
request.set("periodicitySelection", "MONTHLY")

# Add override for Best Fit forward period
overrides = request.getElement("overrides")
override1 = overrides.appendElement()
override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
override1.setElement("value", "BF")

session.sendRequest(request)

print("\nHistorical BEST_EPS data:")
print("-" * 50)

forward_eps_history = []
try:
    while True:
        event = session.nextEvent(500)
        if event.eventType() == blpapi.Event.RESPONSE or \
           event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

            for msg in event:
                securityData = msg.getElement("securityData")
                
                # Check for security errors
                if securityData.hasElement("securityError"):
                    error = securityData.getElement("securityError")
                    print(f"Security Error: {error}")
                
                # Check for field exceptions
                if securityData.hasElement("fieldExceptions"):
                    fieldExceptions = securityData.getElement("fieldExceptions")
                    for i in range(fieldExceptions.numValues()):
                        fe = fieldExceptions.getValueAsElement(i)
                        print(f"Field Exception: {fe}")

                if securityData.hasElement("fieldData"):
                    fieldDataArray = securityData.getElement("fieldData")
                    print(f"Number of data points: {fieldDataArray.numValues()}")

                    for j in range(fieldDataArray.numValues()):
                        fieldData = fieldDataArray.getValueAsElement(j)
                        date = fieldData.getElementAsDatetime("date")

                        if fieldData.hasElement("BEST_EPS"):
                            try:
                                value = fieldData.getElementAsFloat("BEST_EPS")
                                print(f"  {date}: {value}")
                                if value > 0:
                                    forward_eps_history.append({
                                        'date': date,
                                        'eps': value
                                    })
                            except Exception as e:
                                print(f"  {date}: Error - {e}")
                        else:
                            print(f"  {date}: BEST_EPS not present")

        if event.eventType() == blpapi.Event.RESPONSE:
            break

except Exception as e:
    print(f"Exception: {e}")

session.stop()

print(f"\nTotal positive EPS entries: {len(forward_eps_history)}")

if forward_eps_history:
    print(f"Last entry (forward_eps): {forward_eps_history[-1]}")
else:
    print("WARNING: forward_eps_history is EMPTY - this causes the error!")

print("\n" + "=" * 60)

