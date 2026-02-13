"""
Test script to debug RTY Index field availability
"""
import blpapi
from datetime import datetime, timedelta

ticker = "RTY Index"

print("=" * 60)
print(f"Testing Bloomberg fields for {ticker}")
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

# Test current data fields
fields_to_test = [
    "PX_LAST",              # Last price
    "VOLATILITY_30D",       # 30-day volatility
    "BEST_PE_RATIO",        # Forward P/E
    "PE_RATIO",             # Trailing P/E
    "BEST_TARGET_PRICE",    # Consensus price target
    "TRAIL_12M_EPS",        # Trailing 12-month EPS
    "BEST_EPS",             # Forward EPS (12M)
    "INDEX_EST_EPS",        # Index estimated EPS
    "INDX_EST_EPS_FY1",     # Index estimated EPS FY1
    "INDX_EST_EPS_FY2",     # Index estimated EPS FY2
    "BEST_EPS_NXT_YR",      # Best EPS next year
    "EST_EPS_NXT_YR",       # Estimated EPS next year
]

print("\n1. Testing ReferenceDataRequest (current values):")
print("-" * 50)

request = refDataService.createRequest("ReferenceDataRequest")
request.append("securities", ticker)
for field in fields_to_test:
    request.append("fields", field)

session.sendRequest(request)

while True:
    event = session.nextEvent(500)
    if event.eventType() == blpapi.Event.RESPONSE or \
       event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

        for msg in event:
            securityDataArray = msg.getElement("securityData")
            securityData = securityDataArray.getValueAsElement(0)

            if securityData.hasElement("fieldData"):
                fieldData = securityData.getElement("fieldData")
                for field in fields_to_test:
                    if fieldData.hasElement(field):
                        try:
                            value = fieldData.getElementAsFloat(field)
                            print(f"  {field:25} = {value}")
                        except:
                            print(f"  {field:25} = (non-numeric)")
                    else:
                        print(f"  {field:25} = N/A")

    if event.eventType() == blpapi.Event.RESPONSE:
        break

# Test historical BEST_EPS with override
print("\n2. Testing Historical BEST_EPS with BF override:")
print("-" * 50)

request = refDataService.createRequest("HistoricalDataRequest")
request.append("securities", ticker)
request.append("fields", "BEST_EPS")

end_date = datetime.now()
start_date = end_date - timedelta(days=90)

request.set("startDate", start_date.strftime("%Y%m%d"))
request.set("endDate", end_date.strftime("%Y%m%d"))
request.set("periodicitySelection", "MONTHLY")

overrides = request.getElement("overrides")
override1 = overrides.appendElement()
override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
override1.setElement("value", "BF")

session.sendRequest(request)

eps_count = 0
while True:
    event = session.nextEvent(500)
    if event.eventType() == blpapi.Event.RESPONSE or \
       event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

        for msg in event:
            securityData = msg.getElement("securityData")
            
            if securityData.hasElement("fieldData"):
                fieldDataArray = securityData.getElement("fieldData")
                
                for j in range(fieldDataArray.numValues()):
                    fieldData = fieldDataArray.getValueAsElement(j)
                    date = fieldData.getElementAsDatetime("date")
                    
                    if fieldData.hasElement("BEST_EPS"):
                        try:
                            value = fieldData.getElementAsFloat("BEST_EPS")
                            print(f"  {date}: BEST_EPS = {value}")
                            eps_count += 1
                        except:
                            print(f"  {date}: BEST_EPS = (error)")

    if event.eventType() == blpapi.Event.RESPONSE:
        break

print(f"\n  Total EPS data points: {eps_count}")

session.stop()
print("\n" + "=" * 60)

