"""
Bloomberg Forward P/E Data Downloader for Software/SaaS Companies
Downloads monthly forward P/E data going back as far as possible
"""

import blpapi
import pandas as pd
from datetime import datetime, timedelta
import sys

# Major Software/SaaS companies
TICKERS = [
    "MSFT US Equity",    # Microsoft
    "CRM US Equity",     # Salesforce
    "NOW US Equity",     # ServiceNow
    "ADBE US Equity",    # Adobe
    "ORCL US Equity",    # Oracle
    "SAP GY Equity",     # SAP
    "INTU US Equity",    # Intuit
    "WDAY US Equity",    # Workday
    "SHOP US Equity",    # Shopify
    "SNOW US Equity",    # Snowflake
    "ZM US Equity",      # Zoom
    "DDOG US Equity",    # Datadog
    "NET US Equity",     # Cloudflare
    "TEAM US Equity",    # Atlassian
    "ZS US Equity",      # Zscaler
    "OKTA US Equity",    # Okta
    "MDB US Equity",     # MongoDB
    "CRWD US Equity",    # CrowdStrike
    "PANW US Equity",    # Palo Alto Networks
    "VEEV US Equity",    # Veeva
]

# Bloomberg field for forward P/E
# BEST_PE_RATIO is Bloomberg's consensus P/E estimate (forward-looking)
FIELD = "BEST_PE_RATIO"

# Date range - going back as far as possible
# Bloomberg typically has fundamental data going back 20+ years
END_DATE = datetime.now()
START_DATE = datetime(1990, 1, 1)  # Start from 1990

def download_bloomberg_data():
    """Download historical forward P/E data from Bloomberg"""

    print("Connecting to Bloomberg...")

    # Start Bloomberg session
    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        print("Failed to start Bloomberg session.")
        return None

    if not session.openService("//blp/refdata"):
        print("Failed to open //blp/refdata service")
        session.stop()
        return None

    print("Connected successfully!")

    # Get service
    refDataService = session.getService("//blp/refdata")
    request = refDataService.createRequest("HistoricalDataRequest")

    # Add securities
    for ticker in TICKERS:
        request.append("securities", ticker)

    # Add field
    request.append("fields", FIELD)

    # Set date range and frequency
    request.set("startDate", START_DATE.strftime("%Y%m%d"))
    request.set("endDate", END_DATE.strftime("%Y%m%d"))
    request.set("periodicitySelection", "MONTHLY")

    print(f"\nDownloading {FIELD} data for {len(TICKERS)} companies...")
    print(f"Date range: {START_DATE.strftime('%Y-%m-%d')} to {END_DATE.strftime('%Y-%m-%d')}")
    print(f"Frequency: Monthly\n")

    # Send request
    session.sendRequest(request)

    # Collect data
    all_data = []

    try:
        while True:
            event = session.nextEvent(500)

            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                for msg in event:
                    securityData = msg.getElement("securityData")
                    ticker = securityData.getElementAsString("security")

                    print(f"Processing {ticker}...")

                    if securityData.hasElement("fieldData"):
                        fieldDataArray = securityData.getElement("fieldData")
                        num_points = fieldDataArray.numValues()
                        print(f"  Found {num_points} data points")

                        data_count = 0
                        for j in range(num_points):
                            fieldData = fieldDataArray.getValueAsElement(j)
                            date = fieldData.getElementAsDatetime("date")

                            # Debug: show first data point structure
                            if j == 0:
                                print(f"  First date: {date}")
                                print(f"  Available fields: {[fieldData.getElement(i).name() for i in range(fieldData.numElements())]}")

                            # Get forward P/E value if available
                            if fieldData.hasElement(FIELD):
                                try:
                                    value = fieldData.getElementAsFloat(FIELD)
                                    if value is not None and value > 0:  # Filter out invalid values
                                        all_data.append({
                                            'Ticker': ticker,
                                            'Date': date,
                                            'Forward_PE': value
                                        })
                                        data_count += 1
                                except:
                                    pass  # Skip if value cannot be retrieved

                        print(f"  Collected {data_count} valid data points")

                    # Check for errors
                    if securityData.hasElement("securityError"):
                        error = securityData.getElement("securityError")
                        print(f"  ERROR: {error}")

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

    return all_data

def save_to_csv(data):
    """Convert data to DataFrame and save to CSV"""

    if not data:
        print("\nNo data retrieved!")
        return

    # Create DataFrame
    df = pd.DataFrame(data)

    # Convert date to proper format
    df['Date'] = pd.to_datetime(df['Date'])

    # Sort by ticker and date
    df = df.sort_values(['Ticker', 'Date'])

    # Pivot to wide format (one column per ticker)
    df_pivot = df.pivot(index='Date', columns='Ticker', values='Forward_PE')

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"software_saas_forward_pe_{timestamp}.csv"

    # Save to CSV
    df_pivot.to_csv(filename)

    print(f"\n{'='*60}")
    print(f"Data successfully downloaded and saved!")
    print(f"{'='*60}")
    print(f"Filename: {filename}")
    print(f"Total records: {len(df):,}")
    print(f"Companies: {df['Ticker'].nunique()}")
    print(f"Date range: {df['Date'].min().strftime('%Y-%m-%d')} to {df['Date'].max().strftime('%Y-%m-%d')}")
    print(f"\nData preview:")
    print(df.head(10).to_string())
    print(f"\nSummary statistics:")
    print(df_pivot.describe())

    return filename

if __name__ == "__main__":
    print("="*60)
    print("Bloomberg Forward P/E Data Downloader")
    print("Software/SaaS Companies - Monthly Data")
    print("="*60)

    # Download data
    data = download_bloomberg_data()

    if data:
        # Save to CSV
        save_to_csv(data)
    else:
        print("Failed to download data. Please ensure:")
        print("1. Bloomberg Terminal is running")
        print("2. You are logged in to Bloomberg")
        print("3. Your Bloomberg license includes API access")
        sys.exit(1)
