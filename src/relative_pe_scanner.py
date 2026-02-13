"""
Relative P/E Scanner - Scan for countries/sectors with low relative P/E vs MSCI World
"""
import blpapi
import numpy as np
import json
import os
from datetime import datetime, timedelta

def convert_to_bloomberg_ticker(ticker):
    """Convert various ticker formats to Bloomberg format"""
    ticker = ticker.strip()

    # If it's an index (ends with "Index"), preserve the case and return as-is
    if ticker.upper().endswith('INDEX'):
        base = ticker[:-5].strip().upper()
        return f"{base} Index"

    ticker = ticker.upper()

    # If already in Bloomberg format (ends with "Equity"), return as is
    if ticker.endswith('EQUITY'):
        return ticker

    # Map of exchange suffixes to Bloomberg codes
    exchange_map = {
        '.US': ' US Equity',      # US (explicit)
        '.TT': ' TT Equity',      # Taiwan
        '.TW': ' TT Equity',      # Taiwan (alternative)
        '.HK': ' HK Equity',      # Hong Kong
        '.JP': ' JP Equity',      # Japan
        '.T': ' JP Equity',       # Japan (alternative)
        '.KS': ' KS Equity',      # South Korea
        '.KQ': ' KQ Equity',      # Korea KOSDAQ
        '.L': ' LN Equity',       # London
        '.LN': ' LN Equity',      # London (alternative)
        '.SW': ' SW Equity',      # Switzerland
        '.PA': ' FP Equity',      # Paris
        '.FP': ' FP Equity',      # Paris (alternative)
        '.DE': ' GR Equity',      # Germany (Xetra)
        '.GR': ' GR Equity',      # Germany (alternative)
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
            base_ticker = ticker[:-len(suffix)]
            # Remove leading zeros for HK stocks (e.g., 0700 -> 700)
            if suffix == '.HK':
                base_ticker = base_ticker.lstrip('0') or '0'  # Keep at least one '0' if all zeros
            return f"{base_ticker}{bloomberg_suffix}"

    # If no suffix and no "Equity", assume US stock
    if ' ' not in ticker:
        return f"{ticker} US Equity"

    # If ticker has a space but doesn't end with "Equity", add it
    if not ticker.endswith('EQUITY'):
        return f"{ticker} Equity"

    return ticker

# Config file paths
CONFIG_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'scanner_config.json')
PORTFOLIOS_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'portfolios.json')

# Default indices (used if config file doesn't exist)
DEFAULT_INDICES = {
    'Developed Markets': [
        {"ticker": "SPX Index", "name": "S&P 500 (US)"},
        {"ticker": "SXXP Index", "name": "Stoxx 600 (Europe)"},
        {"ticker": "UKX Index", "name": "FTSE 100 (UK)"},
        {"ticker": "NKY Index", "name": "Nikkei 225 (Japan)"},
        {"ticker": "TPX Index", "name": "TOPIX (Japan)"},
        {"ticker": "SX5E Index", "name": "Euro Stoxx 50"},
        {"ticker": "DAX Index", "name": "DAX (Germany)"},
        {"ticker": "CAC Index", "name": "CAC 40 (France)"},
        {"ticker": "IBEX Index", "name": "IBEX 35 (Spain)"},
        {"ticker": "FTSEMIB Index", "name": "FTSE MIB (Italy)"},
        {"ticker": "SMI Index", "name": "SMI (Switzerland)"},
        {"ticker": "AS51 Index", "name": "ASX 200 (Australia)"},
        {"ticker": "SPTSX60 Index", "name": "S&P/TSX 60 (Canada)"},
    ],
    'Emerging Markets': [
        {"ticker": "SHCOMP Index", "name": "Shanghai Composite (China)"},
        {"ticker": "HSCEI Index", "name": "H-Shares (Hong Kong)"},
        {"ticker": "KOSPI Index", "name": "KOSPI (South Korea)"},
        {"ticker": "TWSE Index", "name": "TWSE (Taiwan)"},
        {"ticker": "SENSEX Index", "name": "Sensex (India)"},
        {"ticker": "IBOV Index", "name": "Bovespa (Brazil)"},
        {"ticker": "MEXBOL Index", "name": "IPC (Mexico)"},
    ],
    'US Sectors': [
        {"ticker": "S5INFT Index", "name": "Technology"},
        {"ticker": "S5HLTH Index", "name": "Health Care"},
        {"ticker": "S5FINL Index", "name": "Financials"},
        {"ticker": "S5TELS Index", "name": "Communication Services"},
        {"ticker": "S5INDU Index", "name": "Industrials"},
        {"ticker": "S5MATR Index", "name": "Materials"},
        {"ticker": "S5ENRS Index", "name": "Energy"},
        {"ticker": "S5UTIL Index", "name": "Utilities"},
        {"ticker": "S5RLST Index", "name": "Real Estate"},
        {"ticker": "S5CONS Index", "name": "Consumer Staples"},
    ]
}

def load_indices_config():
    """Load indices configuration from file, or return defaults"""
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"Warning: Could not load config file: {e}")
    return DEFAULT_INDICES

def save_indices_config(config):
    """Save indices configuration to file"""
    os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)

def get_indices():
    """Get current indices configuration"""
    return load_indices_config()

# ============================================
# Portfolio Management Functions
# ============================================

def load_portfolios():
    """Load portfolios from file, or return empty dict"""
    try:
        if os.path.exists(PORTFOLIOS_FILE):
            with open(PORTFOLIOS_FILE, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f"Warning: Could not load portfolios file: {e}")
    return {}

def save_portfolios(portfolios):
    """Save portfolios to file"""
    os.makedirs(os.path.dirname(PORTFOLIOS_FILE), exist_ok=True)
    with open(PORTFOLIOS_FILE, 'w') as f:
        json.dump(portfolios, f, indent=2)

def get_portfolios():
    """Get current portfolios configuration"""
    return load_portfolios()

def download_relative_pe_data():
    """Download forward P/E data for all indices and MXWD, calculate relative P/E"""

    print("Connecting to Bloomberg...")

    # Connect to Bloomberg
    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        return None, "Failed to start Bloomberg session"

    if not session.openService("//blp/refdata"):
        session.stop()
        return None, "Failed to open Bloomberg service"

    refDataService = session.getService("//blp/refdata")

    # Load indices from config
    INDICES = load_indices_config()

    # Prepare all tickers
    all_tickers = ["MXWD Index"]  # Start with MXWD
    ticker_map = {}

    for category, indices in INDICES.items():
        for index in indices:
            all_tickers.append(index['ticker'])
            ticker_map[index['ticker']] = {
                'name': index['name'],
                'category': category
            }

    print(f"Downloading data for {len(all_tickers)} indices...")

    # Request historical data (last 5 years) - P/E and EPS
    request = refDataService.createRequest("HistoricalDataRequest")

    for ticker in all_tickers:
        request.append("securities", ticker)

    request.append("fields", "BEST_PE_RATIO")
    request.append("fields", "BEST_EPS")  # Forward EPS
    request.append("fields", "TRAIL_12M_EPS")  # Trailing EPS (works for indexes too)

    end_date = datetime.now()
    start_date = end_date - timedelta(days=365*5)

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
    pe_data = {}
    forward_eps_data = {}
    trailing_eps_data = {}

    try:
        while True:
            event = session.nextEvent(500)

            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                for msg in event:
                    securityData = msg.getElement("securityData")
                    security = securityData.getElementAsString("security")

                    if securityData.hasElement("fieldData"):
                        fieldDataArray = securityData.getElement("fieldData")

                        pe_values = []
                        fwd_eps_values = []
                        trail_eps_values = []

                        for j in range(fieldDataArray.numValues()):
                            fieldData = fieldDataArray.getValueAsElement(j)

                            # Collect P/E
                            if fieldData.hasElement("BEST_PE_RATIO"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_PE_RATIO")
                                    if value > 0:
                                        pe_values.append(value)
                                except:
                                    pass

                            # Collect Forward EPS
                            if fieldData.hasElement("BEST_EPS"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_EPS")
                                    if value != 0:  # Can be negative
                                        fwd_eps_values.append(value)
                                except:
                                    pass

                            # Collect Trailing EPS
                            if fieldData.hasElement("TRAIL_12M_EPS"):
                                try:
                                    value = fieldData.getElementAsFloat("TRAIL_12M_EPS")
                                    if value != 0:  # Can be negative
                                        trail_eps_values.append(value)
                                except:
                                    pass

                        if pe_values:
                            pe_data[security] = pe_values
                        if fwd_eps_values:
                            forward_eps_data[security] = fwd_eps_values
                        if trail_eps_values:
                            trailing_eps_data[security] = trail_eps_values

                        if pe_values:
                            print(f"  {security:20s} - {len(pe_values)} P/E points, {len(fwd_eps_values)} fwd EPS, {len(trail_eps_values)} trail EPS")

            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        print(f"Error collecting P/E data: {str(e)}")

    # Fetch current price and moving averages
    print("\nFetching price and moving average data...")
    request = refDataService.createRequest("ReferenceDataRequest")
    for ticker in all_tickers:
        request.append("securities", ticker)
    request.append("fields", "PX_LAST")
    request.append("fields", "MOV_AVG_50D")
    request.append("fields", "MOV_AVG_200D")
    
    session.sendRequest(request)
    
    ma_data = {}
    try:
        while True:
            event = session.nextEvent(500)
            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:
                for msg in event:
                    securityDataArray = msg.getElement("securityData")
                    for i in range(securityDataArray.numValues()):
                        securityData = securityDataArray.getValueAsElement(i)
                        security = securityData.getElementAsString("security")
                        
                        if securityData.hasElement("fieldData"):
                            fieldData = securityData.getElement("fieldData")
                            price = None
                            ma_50d = None
                            ma_200d = None
                            
                            if fieldData.hasElement("PX_LAST"):
                                try:
                                    price = fieldData.getElementAsFloat("PX_LAST")
                                except:
                                    pass
                            if fieldData.hasElement("MOV_AVG_50D"):
                                try:
                                    ma_50d = fieldData.getElementAsFloat("MOV_AVG_50D")
                                except:
                                    pass
                            if fieldData.hasElement("MOV_AVG_200D"):
                                try:
                                    ma_200d = fieldData.getElementAsFloat("MOV_AVG_200D")
                                except:
                                    pass
                            
                            ma_data[security] = {
                                'price': price,
                                'ma_50d': ma_50d,
                                'ma_200d': ma_200d
                            }
                            
                            if price and (ma_50d or ma_200d):
                                print(f"  {security:20s} - Price: {price:.2f}, 50D MA: {ma_50d}, 200D MA: {ma_200d}")
            
            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        print(f"Warning: Could not fetch MA data: {str(e)}")

    finally:
        session.stop()

    # Check if we have MXWD data
    if "MXWD Index" not in pe_data:
        return None, "Failed to get MXWD Index data"

    mxwd_pe = pe_data["MXWD Index"]

    # Calculate relative P/E statistics for each index
    results = []

    for category, indices in INDICES.items():
        for index in indices:
            ticker = index['ticker']
            name = index['name']

            if ticker not in pe_data:
                print(f"  Warning: No data for {ticker}")
                continue

            index_pe = pe_data[ticker]

            # Calculate relative P/E (need same number of data points)
            min_len = min(len(index_pe), len(mxwd_pe))
            if min_len < 12:  # Need at least 12 months of data
                print(f"  Warning: Insufficient data for {ticker} ({min_len} points)")
                continue

            # Use the most recent data points
            index_pe_recent = index_pe[-min_len:]
            mxwd_pe_recent = mxwd_pe[-min_len:]

            # Calculate relative P/E for each period
            relative_pe_values = []
            for i in range(min_len):
                if mxwd_pe_recent[i] > 0:
                    rel_pe = index_pe_recent[i] / mxwd_pe_recent[i]
                    relative_pe_values.append(rel_pe)

            if not relative_pe_values:
                continue

            # Calculate statistics
            current_relative_pe = relative_pe_values[-1]
            mean_relative_pe = np.mean(relative_pe_values)
            median_relative_pe = np.median(relative_pe_values)
            std_relative_pe = np.std(relative_pe_values)

            # Z-score: how many std devs from mean
            z_score = (current_relative_pe - mean_relative_pe) / std_relative_pe if std_relative_pe > 0 else 0

            # Current absolute P/E
            current_pe = index_pe_recent[-1]

            # Prepare historical data for charting (last 60 months)
            history_data = []
            for i in range(max(0, len(relative_pe_values) - 60), len(relative_pe_values)):
                history_data.append(round(relative_pe_values[i], 2))

            # Calculate EPS metrics
            eps_growth_5yr = None
            eps_revision_6m = None

            # For indices, we can't easily get 5yr EPS growth, so leave as None
            # Calculate 6-month EPS revision (change in forward 12M EPS over last 6 months)
            if ticker in forward_eps_data and len(forward_eps_data[ticker]) >= 7:
                fwd_eps_values = forward_eps_data[ticker]
                current_fwd_eps = fwd_eps_values[-1]
                fwd_eps_6m_ago = fwd_eps_values[-7]  # 6 months ago (monthly data)
                
                if fwd_eps_6m_ago and fwd_eps_6m_ago != 0 and current_fwd_eps:
                    eps_revision_6m = ((current_fwd_eps / fwd_eps_6m_ago) - 1) * 100

            # Calculate distance from moving averages
            dist_50d_ma = None
            dist_200d_ma = None
            if ticker in ma_data:
                ma_info = ma_data[ticker]
                price = ma_info.get('price')
                ma_50d = ma_info.get('ma_50d')
                ma_200d = ma_info.get('ma_200d')
                
                if price and ma_50d and ma_50d > 0:
                    dist_50d_ma = ((price - ma_50d) / ma_50d) * 100
                if price and ma_200d and ma_200d > 0:
                    dist_200d_ma = ((price - ma_200d) / ma_200d) * 100

            results.append({
                'ticker': ticker,
                'name': name,
                'category': category,
                'current_pe': round(current_pe, 2),
                'current_relative_pe': round(current_relative_pe, 2),
                'mean_relative_pe': round(mean_relative_pe, 2),
                'median_relative_pe': round(median_relative_pe, 2),
                'std_relative_pe': round(std_relative_pe, 2),
                'z_score': round(z_score, 2),
                'discount_to_mean': round((current_relative_pe / mean_relative_pe - 1) * 100, 1),
                'discount_to_median': round((current_relative_pe / median_relative_pe - 1) * 100, 1),
                'history': history_data,  # Last 60 months of relative P/E
                'eps_growth_5yr': round(eps_growth_5yr, 1) if eps_growth_5yr is not None else None,
                'eps_revision_6m': round(eps_revision_6m, 1) if eps_revision_6m is not None else None,
                'dist_50d_ma': round(dist_50d_ma, 1) if dist_50d_ma is not None else None,
                'dist_200d_ma': round(dist_200d_ma, 1) if dist_200d_ma is not None else None
            })

    # Sort by z-score (most undervalued first)
    results.sort(key=lambda x: x['z_score'])

    return results, None

def scan_portfolio_vs_mxwd(tickers):
    """
    Scan a custom portfolio of tickers for relative P/E vs MXWD.
    
    Args:
        tickers: List of ticker strings (will be converted to Bloomberg format)
        
    Returns:
        tuple: (results_list, error_string or None)
    """
    if not tickers:
        return None, "No tickers provided"
    
    # Limit to 50 tickers to avoid timeout
    if len(tickers) > 50:
        return None, f"Too many tickers ({len(tickers)}). Maximum is 50."
    
    print(f"Scanning portfolio of {len(tickers)} tickers vs MXWD...")
    
    # Connect to Bloomberg
    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)
    
    if not session.start():
        return None, "Failed to start Bloomberg session"
    
    if not session.openService("//blp/refdata"):
        session.stop()
        return None, "Failed to open Bloomberg service"
    
    refDataService = session.getService("//blp/refdata")
    
    # Prepare tickers - add MXWD first
    all_tickers = ["MXWD Index"]
    ticker_name_map = {}
    
    for ticker in tickers:
        ticker = ticker.strip()
        if not ticker:
            continue
        # Convert to Bloomberg format using proper conversion function
        bloomberg_ticker = convert_to_bloomberg_ticker(ticker)
        
        all_tickers.append(bloomberg_ticker)
        ticker_name_map[bloomberg_ticker] = ticker.upper()
        print(f"  Converted: {ticker} -> {bloomberg_ticker}")
    
    print(f"Downloading data for {len(all_tickers)} securities (including MXWD)...")
    
    # Request historical data (last 5 years) - P/E and EPS
    request = refDataService.createRequest("HistoricalDataRequest")
    
    for ticker in all_tickers:
        request.append("securities", ticker)
    
    request.append("fields", "BEST_PE_RATIO")
    request.append("fields", "BEST_EPS")
    request.append("fields", "TRAIL_12M_EPS")
    request.append("fields", "PX_LAST")
    request.append("fields", "BEST_TARGET_PRICE")
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365*5)
    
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
    pe_data = {}
    forward_eps_data = {}
    trailing_eps_data = {}
    price_data = {}
    target_price_data = {}
    
    try:
        while True:
            event = session.nextEvent(500)
            
            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:
                
                for msg in event:
                    securityData = msg.getElement("securityData")
                    security = securityData.getElementAsString("security")
                    
                    if securityData.hasElement("fieldData"):
                        fieldDataArray = securityData.getElement("fieldData")
                        
                        pe_values = []
                        fwd_eps_values = []
                        trail_eps_values = []
                        price_values = []
                        target_values = []
                        
                        for j in range(fieldDataArray.numValues()):
                            fieldData = fieldDataArray.getValueAsElement(j)
                            
                            # Collect P/E
                            if fieldData.hasElement("BEST_PE_RATIO"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_PE_RATIO")
                                    if value > 0:
                                        pe_values.append(value)
                                except:
                                    pass
                            
                            # Collect Forward EPS
                            if fieldData.hasElement("BEST_EPS"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_EPS")
                                    if value != 0:
                                        fwd_eps_values.append(value)
                                except:
                                    pass
                            
                            # Collect Trailing EPS
                            if fieldData.hasElement("TRAIL_12M_EPS"):
                                try:
                                    value = fieldData.getElementAsFloat("TRAIL_12M_EPS")
                                    if value != 0:
                                        trail_eps_values.append(value)
                                except:
                                    pass
                            
                            # Collect Price
                            if fieldData.hasElement("PX_LAST"):
                                try:
                                    value = fieldData.getElementAsFloat("PX_LAST")
                                    if value > 0:
                                        price_values.append(value)
                                except:
                                    pass
                            
                            # Collect Target Price
                            if fieldData.hasElement("BEST_TARGET_PRICE"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_TARGET_PRICE")
                                    if value > 0:
                                        target_values.append(value)
                                except:
                                    pass
                        
                        if pe_values:
                            pe_data[security] = pe_values
                        if fwd_eps_values:
                            forward_eps_data[security] = fwd_eps_values
                        if trail_eps_values:
                            trailing_eps_data[security] = trail_eps_values
                        if price_values:
                            price_data[security] = price_values
                        if target_values:
                            target_price_data[security] = target_values
                        
                        if pe_values:
                            print(f"  {security:25s} - {len(pe_values)} P/E points")
            
            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        print(f"Error collecting historical data: {str(e)}")

    # Fetch current price, moving averages, and EPS data with ReferenceDataRequest
    print("\nFetching price, MA, and EPS data for portfolio...")
    request = refDataService.createRequest("ReferenceDataRequest")
    for ticker in all_tickers[1:]:  # Skip MXWD
        request.append("securities", ticker)
    request.append("fields", "PX_LAST")
    request.append("fields", "MOV_AVG_50D")
    request.append("fields", "MOV_AVG_200D")
    request.append("fields", "BEST_EPS")
    request.append("fields", "GEO_GROW_DILUTED_EPS_CONT_OPS")  # 5yr EPS growth
    
    session.sendRequest(request)
    
    ma_data = {}
    try:
        while True:
            event = session.nextEvent(500)
            if event.eventType() == blpapi.Event.RESPONSE or \
               event.eventType() == blpapi.Event.PARTIAL_RESPONSE:
                for msg in event:
                    securityDataArray = msg.getElement("securityData")
                    for i in range(securityDataArray.numValues()):
                        securityData = securityDataArray.getValueAsElement(i)
                        security = securityData.getElementAsString("security")
                        
                        if securityData.hasElement("fieldData"):
                            fieldData = securityData.getElement("fieldData")
                            price = None
                            ma_50d = None
                            ma_200d = None
                            
                            if fieldData.hasElement("PX_LAST"):
                                try:
                                    price = fieldData.getElementAsFloat("PX_LAST")
                                except:
                                    pass
                            if fieldData.hasElement("MOV_AVG_50D"):
                                try:
                                    ma_50d = fieldData.getElementAsFloat("MOV_AVG_50D")
                                except:
                                    pass
                            if fieldData.hasElement("MOV_AVG_200D"):
                                try:
                                    ma_200d = fieldData.getElementAsFloat("MOV_AVG_200D")
                                except:
                                    pass
                            
                            # Also get EPS data from ReferenceDataRequest
                            fwd_eps_ref = None
                            eps_growth_5yr = None
                            
                            if fieldData.hasElement("BEST_EPS"):
                                try:
                                    fwd_eps_ref = fieldData.getElementAsFloat("BEST_EPS")
                                except:
                                    pass
                            if fieldData.hasElement("GEO_GROW_DILUTED_EPS_CONT_OPS"):
                                try:
                                    eps_growth_5yr = fieldData.getElementAsFloat("GEO_GROW_DILUTED_EPS_CONT_OPS")
                                except:
                                    pass
                            
                            ma_data[security] = {
                                'price': price,
                                'ma_50d': ma_50d,
                                'ma_200d': ma_200d,
                                'fwd_eps': fwd_eps_ref,
                                'eps_growth_5yr': eps_growth_5yr
                            }
                            
                            print(f"    {security}: price={price}, fwd_eps={fwd_eps_ref}, 5yr_growth={eps_growth_5yr}")
            
            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        print(f"Warning: Could not fetch MA/EPS data: {str(e)}")
    
    finally:
        session.stop()
    
    # Check if we have MXWD data
    if "MXWD Index" not in pe_data:
        return None, "Failed to get MXWD Index data"
    
    mxwd_pe = pe_data["MXWD Index"]
    
    # Calculate relative P/E statistics for each ticker
    results = []
    errors = []
    
    for ticker in all_tickers[1:]:  # Skip MXWD
        if ticker not in pe_data:
            errors.append({"ticker": ticker, "error": "No P/E data available"})
            continue
        
        ticker_pe = pe_data[ticker]
        
        # Calculate relative P/E (need same number of data points)
        min_len = min(len(ticker_pe), len(mxwd_pe))
        if min_len < 12:
            errors.append({"ticker": ticker, "error": f"Insufficient data ({min_len} points, need 12)"})
            continue
        
        # Use the most recent data points
        ticker_pe_recent = ticker_pe[-min_len:]
        mxwd_pe_recent = mxwd_pe[-min_len:]
        
        # Calculate relative P/E for each period
        relative_pe_values = []
        for i in range(min_len):
            if mxwd_pe_recent[i] > 0:
                rel_pe = ticker_pe_recent[i] / mxwd_pe_recent[i]
                relative_pe_values.append(rel_pe)
        
        if not relative_pe_values:
            errors.append({"ticker": ticker, "error": "Could not calculate relative P/E"})
            continue
        
        # Calculate statistics
        current_relative_pe = relative_pe_values[-1]
        mean_relative_pe = np.mean(relative_pe_values)
        median_relative_pe = np.median(relative_pe_values)
        std_relative_pe = np.std(relative_pe_values)
        
        # Z-score: how many std devs from mean
        z_score = (current_relative_pe - mean_relative_pe) / std_relative_pe if std_relative_pe > 0 else 0
        
        # Current absolute P/E
        current_pe = ticker_pe_recent[-1]
        
        # Prepare historical data for charting (last 60 months)
        history_data = []
        for i in range(max(0, len(relative_pe_values) - 60), len(relative_pe_values)):
            history_data.append(round(relative_pe_values[i], 2))
        
        # Calculate EPS metrics
        eps_growth_5yr = None
        eps_revision_6m = None
        
        # Get 5yr EPS growth from ReferenceDataRequest
        if ticker in ma_data and ma_data[ticker].get('eps_growth_5yr') is not None:
            eps_growth_5yr = ma_data[ticker]['eps_growth_5yr']
        
        # Calculate 6-month EPS revision (change in forward 12M EPS over last 6 months)
        if ticker in forward_eps_data and len(forward_eps_data[ticker]) >= 7:
            fwd_eps_values = forward_eps_data[ticker]
            current_fwd_eps = fwd_eps_values[-1]
            fwd_eps_6m_ago = fwd_eps_values[-7]  # 6 months ago (monthly data)
            
            if fwd_eps_6m_ago and fwd_eps_6m_ago != 0 and current_fwd_eps:
                eps_revision_6m = ((current_fwd_eps / fwd_eps_6m_ago) - 1) * 100
        
        # Fall back to current BEST_EPS from ReferenceDataRequest for display purposes
        current_fwd_eps = None
        if ticker in forward_eps_data and len(forward_eps_data[ticker]) > 0:
            current_fwd_eps = forward_eps_data[ticker][-1]
        elif ticker in ma_data and ma_data[ticker].get('fwd_eps'):
            current_fwd_eps = ma_data[ticker]['fwd_eps']
        
        # Get current price and target price
        current_price = None
        target_price = None
        upside_pct = None
        
        if ticker in price_data and len(price_data[ticker]) > 0:
            current_price = price_data[ticker][-1]
        
        if ticker in target_price_data and len(target_price_data[ticker]) > 0:
            target_price = target_price_data[ticker][-1]
        
        # Calculate upside percentage
        if current_price and target_price and current_price > 0:
            upside_pct = ((target_price / current_price) - 1) * 100
        
        # Get display name from mapping or use ticker
        display_name = ticker_name_map.get(ticker, ticker.replace(' US Equity', '').replace(' Equity', ''))
        
        # Calculate distance from moving averages
        dist_50d_ma = None
        dist_200d_ma = None
        if ticker in ma_data:
            ma_info = ma_data[ticker]
            ma_price = ma_info.get('price')
            ma_50d = ma_info.get('ma_50d')
            ma_200d = ma_info.get('ma_200d')
            
            # Use MA data price if available, otherwise use historical price
            price_for_ma = ma_price if ma_price else current_price
            
            if price_for_ma and ma_50d and ma_50d > 0:
                dist_50d_ma = ((price_for_ma - ma_50d) / ma_50d) * 100
            if price_for_ma and ma_200d and ma_200d > 0:
                dist_200d_ma = ((price_for_ma - ma_200d) / ma_200d) * 100
        
        results.append({
            'ticker': ticker,
            'name': display_name,
            'category': 'Portfolio',
            'current_pe': round(current_pe, 2),
            'current_relative_pe': round(current_relative_pe, 2),
            'mean_relative_pe': round(mean_relative_pe, 2),
            'median_relative_pe': round(median_relative_pe, 2),
            'std_relative_pe': round(std_relative_pe, 2),
            'z_score': round(z_score, 2),
            'discount_to_mean': round((current_relative_pe / mean_relative_pe - 1) * 100, 1),
            'discount_to_median': round((current_relative_pe / median_relative_pe - 1) * 100, 1),
            'history': history_data,
            'eps_growth_5yr': round(eps_growth_5yr, 1) if eps_growth_5yr is not None else None,
            'eps_revision_6m': round(eps_revision_6m, 1) if eps_revision_6m is not None else None,
            'current_price': round(current_price, 2) if current_price else None,
            'target_price': round(target_price, 2) if target_price else None,
            'upside_pct': round(upside_pct, 1) if upside_pct is not None else None,
            'dist_50d_ma': round(dist_50d_ma, 1) if dist_50d_ma is not None else None,
            'dist_200d_ma': round(dist_200d_ma, 1) if dist_200d_ma is not None else None
        })
    
    # Sort by z-score (most undervalued first)
    results.sort(key=lambda x: x['z_score'])
    
    print(f"\nPortfolio scan complete: {len(results)} successful, {len(errors)} failed")
    
    return {'results': results, 'errors': errors}, None


if __name__ == "__main__":
    results, error = download_relative_pe_data()

    if error:
        print(f"\nError: {error}")
    else:
        print(f"\n{'='*100}")
        print(f"RELATIVE P/E SCREENING RESULTS - {len(results)} indices")
        print(f"{'='*100}")
        print(f"\nMost Undervalued (vs MSCI World):")
        for i, item in enumerate(results[:10], 1):
            print(f"{i:2d}. {item['name']:30s} - Rel P/E: {item['current_relative_pe']:.2f}x (Mean: {item['mean_relative_pe']:.2f}x, Z-Score: {item['z_score']:.2f})")

        print(f"\nMost Overvalued (vs MSCI World):")
        for i, item in enumerate(results[-10:][::-1], 1):
            print(f"{i:2d}. {item['name']:30s} - Rel P/E: {item['current_relative_pe']:.2f}x (Mean: {item['mean_relative_pe']:.2f}x, Z-Score: {item['z_score']:.2f})")
