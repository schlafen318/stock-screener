"""
Flask Backend for Bloomberg Data Dashboard
Provides API to download different types of P/E data
"""

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import blpapi
import pandas as pd
from datetime import datetime
import os
import json
from stock_analysis import analyze_stock
from relative_pe_scanner import download_relative_pe_data, get_indices, save_indices_config, scan_portfolio_vs_mxwd
from sector_stocks import get_sector_stocks, get_index_name

app = Flask(__name__)
CORS(app)

def convert_to_bloomberg_ticker(ticker):
    """Convert various ticker formats to Bloomberg format"""
    ticker = ticker.strip()

    # If it's an index (ends with "Index"), preserve the case and return as-is
    if ticker.upper().endswith('INDEX'):
        # Normalize to "Index" suffix (proper case)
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
            # Remove the suffix and add Bloomberg format
            base_ticker = ticker[:-len(suffix)]
            # Remove leading zeros for HK stocks (e.g., 0700 -> 700)
            if suffix == '.HK':
                base_ticker = base_ticker.lstrip('0') or '0'  # Keep at least one '0' if all zeros
            return f"{base_ticker}{bloomberg_suffix}"

    # If no suffix and no "Equity", assume US stock
    if ' ' not in ticker:
        return f"{ticker} US Equity"

    # If ticker has a space but doesn't end with "Equity", add it
    # This handles formats like "AMT US", "700 HK", "2330 TT"
    if not ticker.endswith('EQUITY'):
        return f"{ticker} Equity"

    # Otherwise, return as is
    return ticker

# Company list
TICKERS = [
    "MSFT US Equity", "CRM US Equity", "NOW US Equity", "ADBE US Equity",
    "ORCL US Equity", "SAP GY Equity", "INTU US Equity", "WDAY US Equity",
    "SHOP US Equity", "SNOW US Equity", "ZM US Equity", "DDOG US Equity",
    "NET US Equity", "TEAM US Equity", "ZS US Equity", "OKTA US Equity",
    "MDB US Equity", "CRWD US Equity", "PANW US Equity", "VEEV US Equity"
]

# Available P/E fields
# Note: Bloomberg Help Desk recommended BQL-style fields (IS_COMP_EPS_ADJUSTED, HEADLINE_EPS_MARKET)
# but those require BQL syntax with fpt=ltm overrides that don't work in blpapi.
# For blpapi, we use the standard fields that work:
# - TRAIL_12M_EPS for stocks, T12_EPS_AGGTE for indexes (trailing EPS)
# - BEST_EPS for forward EPS estimates
PE_FIELDS = {
    'forward_pe': {
        'field': 'BEST_PE_RATIO',
        'name': 'Forward P/E (Best Estimate)',
        'description': 'Bloomberg consensus forward P/E estimate'
    },
    'trailing_pe': {
        'field': 'PE_RATIO',
        'name': 'Trailing P/E',
        'description': 'Trailing 12-month P/E ratio'
    },
    'pe_12m_fwd': {
        'field': 'BEST_EPS',
        'name': 'Forward 12M P/E (Calculated)',
        'description': 'Calculated from price and 12M forward EPS estimate',
        'requires_calculation': True
    }
}

def download_bloomberg_data(field_name, start_date, end_date, frequency='MONTHLY', custom_tickers=None):
    """Download data from Bloomberg"""

    field_info = PE_FIELDS.get(field_name)
    if not field_info:
        return None, "Invalid field name"

    # Use custom tickers if provided, otherwise use default TICKERS
    if custom_tickers:
        # Convert custom tickers to Bloomberg format (add " Equity" suffix if needed)
        tickers_to_use = [convert_to_bloomberg_ticker(t) for t in custom_tickers]
    else:
        tickers_to_use = TICKERS

    # Connect to Bloomberg
    sessionOptions = blpapi.SessionOptions()
    sessionOptions.setServerHost("localhost")
    sessionOptions.setServerPort(8194)
    session = blpapi.Session(sessionOptions)

    if not session.start():
        return None, "Failed to start Bloomberg session. Is Terminal running?"

    if not session.openService("//blp/refdata"):
        session.stop()
        return None, "Failed to open Bloomberg service"

    refDataService = session.getService("//blp/refdata")
    request = refDataService.createRequest("HistoricalDataRequest")

    # Add securities
    for ticker in tickers_to_use:
        request.append("securities", ticker)

    # Add field
    bloomberg_field = field_info['field']
    request.append("fields", bloomberg_field)

    # If we need to calculate P/E from EPS, also get price
    if field_info.get('requires_calculation'):
        request.append("fields", "PX_LAST")

    # Add override for forward P/E to use Best Fit forward period
    if field_name == 'forward_pe':
        overrides = request.getElement("overrides")
        override1 = overrides.appendElement()
        override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
        override1.setElement("value", "BF")

    # Set date range and frequency
    request.set("startDate", start_date.strftime("%Y%m%d"))
    request.set("endDate", end_date.strftime("%Y%m%d"))
    request.set("periodicitySelection", frequency)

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

                    if securityData.hasElement("fieldData"):
                        fieldDataArray = securityData.getElement("fieldData")

                        for j in range(fieldDataArray.numValues()):
                            fieldData = fieldDataArray.getValueAsElement(j)
                            date = fieldData.getElementAsDatetime("date")

                            # Get value
                            value = None
                            if field_info.get('requires_calculation'):
                                # Calculate P/E from price and EPS
                                if fieldData.hasElement("PX_LAST") and fieldData.hasElement(bloomberg_field):
                                    try:
                                        price = fieldData.getElementAsFloat("PX_LAST")
                                        eps = fieldData.getElementAsFloat(bloomberg_field)
                                        if eps > 0:
                                            value = price / eps
                                    except:
                                        pass
                            else:
                                # Direct P/E field
                                if fieldData.hasElement(bloomberg_field):
                                    try:
                                        value = fieldData.getElementAsFloat(bloomberg_field)
                                    except:
                                        pass

                            if value is not None and value > 0:
                                all_data.append({
                                    'Ticker': ticker,
                                    'Date': date,
                                    'PE_Value': value
                                })

            if event.eventType() == blpapi.Event.RESPONSE:
                break

    finally:
        session.stop()

    return all_data, None

@app.route('/api/fields', methods=['GET'])
def get_fields():
    """Return available P/E field options"""
    return jsonify(PE_FIELDS)

@app.route('/api/download', methods=['POST'])
def download_data():
    """Download Bloomberg data based on parameters"""
    try:
        data = request.json
        field_name = data.get('field', 'forward_pe')
        start_date_str = data.get('start_date', '2019-01-01')
        end_date_str = data.get('end_date', datetime.now().strftime('%Y-%m-%d'))
        frequency = data.get('frequency', 'MONTHLY')
        custom_tickers = data.get('tickers', None)  # Optional custom ticker list

        # Parse dates
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d')

        # Download data
        data_points, error = download_bloomberg_data(field_name, start_date, end_date, frequency, custom_tickers)

        if error:
            return jsonify({'success': False, 'error': error}), 500

        if not data_points:
            return jsonify({'success': False, 'error': 'No data retrieved'}), 500

        # Convert to DataFrame and pivot
        df = pd.DataFrame(data_points)
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values(['Ticker', 'Date'])
        df_pivot = df.pivot(index='Date', columns='Ticker', values='PE_Value')

        # Save to CSV
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"pe_data_{field_name}_{timestamp}.csv"
        data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        os.makedirs(data_dir, exist_ok=True)
        filepath = os.path.join(data_dir, filename)
        df_pivot.to_csv(filepath)

        # Return summary
        return jsonify({
            'success': True,
            'filename': filename,
            'records': len(df),
            'companies': df['Ticker'].nunique(),
            'date_range': {
                'start': df['Date'].min().strftime('%Y-%m-%d'),
                'end': df['Date'].max().strftime('%Y-%m-%d')
            }
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/files', methods=['GET'])
def list_files():
    """List available CSV files"""
    try:
        data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        os.makedirs(data_dir, exist_ok=True)
        files = [f for f in os.listdir(data_dir) if f.endswith('.csv') and ('pe_data' in f or 'forward_pe' in f)]
        file_info = []

        for f in files:
            filepath = os.path.join(data_dir, f)
            stat = os.stat(filepath)
            file_info.append({
                'filename': f,
                'size': stat.st_size,
                'modified': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            })

        return jsonify({'success': True, 'files': file_info})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/load/<filename>', methods=['GET'])
def load_file(filename):
    """Load a specific CSV file"""
    try:
        if not filename.endswith('.csv'):
            return jsonify({'success': False, 'error': 'Invalid file'}), 400

        data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        filepath = os.path.join(data_dir, filename)

        if not os.path.exists(filepath):
            return jsonify({'success': False, 'error': 'File not found'}), 404

        return send_file(filepath, mimetype='text/csv')
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analyze/<path:ticker>', methods=['GET', 'POST'])
def analyze_stock_endpoint(ticker):
    """Analyze a stock and return bear/base/bull case targets

    GET: Use default method (historical extrapolation)
    POST: Can include custom growth_rate and ma_backtest_years in request body
          e.g., {"growth_rate": 0.15, "ma_backtest_years": 5}
    """
    try:
        original_ticker = ticker
        # Convert ticker to Bloomberg format if needed
        ticker = convert_to_bloomberg_ticker(ticker)

        # Get parameters from POST body if provided
        user_growth_rate = None
        ma_backtest_years = 3  # Default to 3 years
        if request.method == 'POST':
            data = request.json
            if data:
                if 'growth_rate' in data:
                    user_growth_rate = data.get('growth_rate')
                    print(f"Received custom growth rate: {user_growth_rate}")
                if 'ma_backtest_years' in data:
                    ma_backtest_years = int(data.get('ma_backtest_years', 3))
                    if ma_backtest_years not in [3, 5, 10]:
                        ma_backtest_years = 3
                    print(f"Received MA backtest years: {ma_backtest_years}")

        print(f"\n=== Ticker Conversion ===")
        print(f"Input: {original_ticker}")
        print(f"Bloomberg format: {ticker}")
        print(f"User growth rate: {user_growth_rate}")
        print(f"MA backtest years: {ma_backtest_years}")
        print("=" * 50)

        results, error = analyze_stock(ticker, user_growth_rate, ma_backtest_years)

        if error:
            return jsonify({'success': False, 'error': error}), 500

        # Debug: Check if visualization data exists
        print(f"\n=== API Response Debug ===")
        print(f"Ticker: {ticker}")
        print(f"Has eps_history: {'eps_history' in results}")
        print(f"Has growth_calculation: {'growth_calculation' in results}")
        if 'eps_history' in results:
            print(f"eps_history length: {len(results['eps_history'])}")
            if results['eps_history']:
                print(f"First eps_history entry: {results['eps_history'][0]}")
        if 'growth_calculation' in results:
            print(f"growth_calculation length: {len(results['growth_calculation'])}")
            if results['growth_calculation']:
                print(f"First growth_calculation entry: {results['growth_calculation'][0]}")
        print("=" * 50)

        # Test: Save what we're about to send
        import json
        data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        os.makedirs(data_dir, exist_ok=True)
        test_file = os.path.join(data_dir, 'flask_response_test.json')
        with open(test_file, 'w') as f:
            json.dump({'success': True, 'data': results}, f, indent=2, default=str)
        print(f"Saved response to {test_file}")

        return jsonify({'success': True, 'data': results})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/')
def index():
    """Serve the new homepage with 3 workflow options"""
    templates_dir = os.path.join(os.path.dirname(__file__), '..', 'templates')
    return send_file(os.path.join(templates_dir, 'home.html'))

@app.route('/dashboard')
def dashboard():
    """Serve the Forward P/E Dashboard"""
    templates_dir = os.path.join(os.path.dirname(__file__), '..', 'templates')
    return send_file(os.path.join(templates_dir, 'forward_pe_dashboard.html'))

@app.route('/analyze')
def analyze_page():
    """Serve the stock analysis page"""
    templates_dir = os.path.join(os.path.dirname(__file__), '..', 'templates')
    return send_file(os.path.join(templates_dir, 'stock_analysis.html'))

@app.route('/scanner')
def scanner_page():
    """Serve the relative P/E scanner page"""
    templates_dir = os.path.join(os.path.dirname(__file__), '..', 'templates')
    return send_file(os.path.join(templates_dir, 'relative_pe_scanner.html'))

@app.route('/settings')
def settings_page():
    """Serve the settings page"""
    templates_dir = os.path.join(os.path.dirname(__file__), '..', 'templates')
    return send_file(os.path.join(templates_dir, 'settings.html'))

@app.route('/api/scanner/config', methods=['GET'])
def get_scanner_config():
    """Get the current scanner index configuration"""
    try:
        config = get_indices()
        return jsonify({'success': True, 'config': config})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scanner/config', methods=['POST'])
def save_scanner_config():
    """Save the scanner index configuration"""
    try:
        config = request.json.get('config')
        if not config:
            return jsonify({'success': False, 'error': 'No config provided'}), 400
        
        save_indices_config(config)
        return jsonify({'success': True, 'message': 'Configuration saved'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/scan', methods=['GET'])
def scan_relative_pe():
    """Scan for indices with low relative P/E vs MXWD"""
    try:
        print("\n=== Starting Relative P/E Scan ===")
        results, error = download_relative_pe_data()

        if error:
            return jsonify({'success': False, 'error': error}), 500

        print(f"Scan completed: {len(results)} indices")
        return jsonify({'success': True, 'data': results})

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/scan/portfolio', methods=['POST'])
def scan_portfolio_relative_pe():
    """Scan custom portfolio tickers for relative P/E vs MXWD
    
    POST body: {
        "tickers": ["MSFT", "AAPL", "GOOGL", ...]
    }
    
    Returns same structure as /api/scan but for custom tickers
    """
    try:
        data = request.json
        tickers = data.get('tickers', [])
        
        if not tickers:
            return jsonify({'success': False, 'error': 'No tickers provided'}), 400
        
        print(f"\n=== Starting Portfolio Relative P/E Scan ===")
        print(f"Tickers: {tickers}")
        
        result, error = scan_portfolio_vs_mxwd(tickers)
        
        if error:
            return jsonify({'success': False, 'error': error}), 500
        
        print(f"Portfolio scan completed: {len(result['results'])} successful, {len(result['errors'])} failed")
        
        return jsonify({
            'success': True,
            'data': result['results'],
            'errors': result['errors'],
            'total': len(tickers),
            'successful': len(result['results']),
            'failed': len(result['errors'])
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/sector/<index_ticker>/stocks', methods=['GET'])
def get_sector_stocks_endpoint(index_ticker):
    """Get the list of representative stocks for a given index/sector"""
    try:
        stocks = get_sector_stocks(index_ticker)
        index_name = get_index_name(index_ticker)

        if not stocks:
            return jsonify({
                'success': False,
                'error': f'No stock mapping found for {index_ticker}'
            }), 404

        return jsonify({
            'success': True,
            'index': index_ticker,
            'name': index_name,
            'stocks': stocks,
            'count': len(stocks)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/analyze/batch', methods=['POST'])
def analyze_batch():
    """Analyze multiple stocks in batch

    POST body: {"tickers": ["MSFT US", "AAPL US", ...]}
    Returns: {"results": [{"ticker": "MSFT US", "analysis": {...}}, ...]}
    """
    try:
        data = request.json
        tickers = data.get('tickers', [])

        if not tickers:
            return jsonify({'success': False, 'error': 'No tickers provided'}), 400

        print(f"\n=== Batch Analysis Starting ===")
        print(f"Analyzing {len(tickers)} stocks")

        results = []
        errors = []

        for i, ticker in enumerate(tickers):
            print(f"Analyzing {i+1}/{len(tickers)}: {ticker}")

            # Convert to Bloomberg format if needed
            bloomberg_ticker = convert_to_bloomberg_ticker(ticker)

            # Analyze the stock
            analysis, error = analyze_stock(bloomberg_ticker)

            if error:
                errors.append({'ticker': ticker, 'error': error})
                print(f"  ERROR: {error}")
            else:
                results.append({
                    'ticker': ticker,
                    'bloomberg_ticker': bloomberg_ticker,
                    'analysis': analysis
                })
                print(f"  SUCCESS")

        print(f"Batch complete: {len(results)} successful, {len(errors)} errors")

        return jsonify({
            'success': True,
            'results': results,
            'errors': errors,
            'total': len(tickers),
            'successful': len(results),
            'failed': len(errors)
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/forward_pe/compare', methods=['POST'])
def forward_pe_compare():
    """Download historical forward P/E data for multiple stocks for comparison

    POST body: {"tickers": ["MSFT US", "AAPL US", ...], "months": 24}
    Returns time series data for comparative chart
    """
    try:
        data = request.json
        tickers = data.get('tickers', [])
        months = data.get('months', 24)

        if not tickers:
            return jsonify({'success': False, 'error': 'No tickers provided'}), 400

        print(f"\n=== Forward P/E Comparison ===")
        print(f"Fetching {months} months of data for {len(tickers)} stocks")

        # Calculate date range
        end_date = datetime.now()
        # Approximate: months * 30 days
        from datetime import timedelta
        start_date = end_date - timedelta(days=months * 30)

        # Connect to Bloomberg
        sessionOptions = blpapi.SessionOptions()
        sessionOptions.setServerHost("localhost")
        sessionOptions.setServerPort(8194)
        session = blpapi.Session(sessionOptions)

        if not session.start():
            return jsonify({'success': False, 'error': 'Failed to start Bloomberg session'}), 500

        if not session.openService("//blp/refdata"):
            session.stop()
            return jsonify({'success': False, 'error': 'Failed to open Bloomberg service'}), 500

        try:
            refDataService = session.getService("//blp/refdata")
            request_obj = refDataService.createRequest("HistoricalDataRequest")

            # Add securities (convert to Bloomberg format)
            bloomberg_tickers = []
            for ticker in tickers:
                bloomberg_ticker = convert_to_bloomberg_ticker(ticker)
                bloomberg_tickers.append(bloomberg_ticker)
                request_obj.append("securities", bloomberg_ticker)

            # Add forward P/E field with override
            request_obj.append("fields", "BEST_PE_RATIO")

            # Add override for Best Fit forward period
            overrides = request_obj.getElement("overrides")
            override1 = overrides.appendElement()
            override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
            override1.setElement("value", "BF")

            # Set date range
            request_obj.set("startDate", start_date.strftime("%Y%m%d"))
            request_obj.set("endDate", end_date.strftime("%Y%m%d"))
            request_obj.set("periodicitySelection", "MONTHLY")

            session.sendRequest(request_obj)

            # Collect data
            pe_data = {ticker: {} for ticker in bloomberg_tickers}

            while True:
                event = session.nextEvent(500)

                if event.eventType() == blpapi.Event.RESPONSE or \
                   event.eventType() == blpapi.Event.PARTIAL_RESPONSE:

                    for msg in event:
                        securityData = msg.getElement("securityData")
                        ticker = securityData.getElementAsString("security")

                        if securityData.hasElement("fieldData"):
                            fieldDataArray = securityData.getElement("fieldData")

                            for j in range(fieldDataArray.numValues()):
                                fieldData = fieldDataArray.getValueAsElement(j)
                                date = fieldData.getElementAsDatetime("date")

                                if fieldData.hasElement("BEST_PE_RATIO"):
                                    try:
                                        pe_value = fieldData.getElementAsFloat("BEST_PE_RATIO")
                                        if pe_value > 0:
                                            date_str = date.strftime('%Y-%m-%d')
                                            pe_data[ticker][date_str] = pe_value
                                    except:
                                        pass

                if event.eventType() == blpapi.Event.RESPONSE:
                    break

        finally:
            session.stop()

        # Format data for charting
        # Get all unique dates and sort
        all_dates = set()
        for ticker_data in pe_data.values():
            all_dates.update(ticker_data.keys())
        all_dates = sorted(list(all_dates))

        # Build series data
        series_data = {}
        for ticker in bloomberg_tickers:
            series_data[ticker] = []
            for date in all_dates:
                value = pe_data[ticker].get(date, None)
                series_data[ticker].append(value)

        print(f"Comparison complete: {len(all_dates)} dates, {len(series_data)} stocks")

        return jsonify({
            'success': True,
            'dates': all_dates,
            'tickers': bloomberg_tickers,
            'pe_data': series_data,
            'months': months
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/etf/analyze', methods=['POST'])
def analyze_etf():
    """Analyze an ETF - validate it's an ETF, get underlying index and top holdings
    
    POST body: {"ticker": "SPY"}
    
    Returns: {
        "success": true,
        "etf_ticker": "SPY US Equity",
        "etf_name": "SPDR S&P 500 ETF Trust",
        "fund_type": "ETF",
        "index_ticker": "SPX Index",
        "index_name": "S&P 500 Index",
        "holdings": [
            {"ticker": "AAPL US Equity", "name": "Apple Inc", "weight": 7.2},
            ...
        ]
    }
    """
    try:
        data = request.json
        ticker = data.get('ticker', '').strip().upper()
        
        if not ticker:
            return jsonify({'success': False, 'error': 'No ticker provided'}), 400
        
        # Convert to Bloomberg format
        if not ticker.endswith('EQUITY'):
            if ' ' not in ticker:
                ticker = f"{ticker} US Equity"
            else:
                ticker = f"{ticker} Equity"
        
        print(f"\n=== ETF Analysis: {ticker} ===")
        
        # Connect to Bloomberg
        sessionOptions = blpapi.SessionOptions()
        sessionOptions.setServerHost("localhost")
        sessionOptions.setServerPort(8194)
        session = blpapi.Session(sessionOptions)
        
        if not session.start():
            return jsonify({'success': False, 'error': 'Failed to start Bloomberg session'}), 500
        
        if not session.openService("//blp/refdata"):
            session.stop()
            return jsonify({'success': False, 'error': 'Failed to open Bloomberg service'}), 500
        
        try:
            refDataService = session.getService("//blp/refdata")
            
            # Step 1: Get ETF basic info and validate it's an ETF
            request_obj = refDataService.createRequest("ReferenceDataRequest")
            request_obj.append("securities", ticker)
            request_obj.append("fields", "FUND_TYP")
            request_obj.append("fields", "NAME")
            request_obj.append("fields", "FUND_BENCHMARK_PRIM")
            request_obj.append("fields", "FUND_TOTAL_ASSETS")
            
            session.sendRequest(request_obj)
            
            etf_info = {}
            
            while True:
                event = session.nextEvent(500)
                
                if event.eventType() == blpapi.Event.RESPONSE or \
                   event.eventType() == blpapi.Event.PARTIAL_RESPONSE:
                    
                    for msg in event:
                        securityDataArray = msg.getElement("securityData")
                        for i in range(securityDataArray.numValues()):
                            securityData = securityDataArray.getValueAsElement(i)
                            
                            if securityData.hasElement("fieldData"):
                                fieldData = securityData.getElement("fieldData")
                                
                                if fieldData.hasElement("FUND_TYP"):
                                    etf_info['fund_type'] = fieldData.getElementAsString("FUND_TYP")
                                if fieldData.hasElement("NAME"):
                                    etf_info['name'] = fieldData.getElementAsString("NAME")
                                if fieldData.hasElement("FUND_BENCHMARK_PRIM"):
                                    etf_info['benchmark'] = fieldData.getElementAsString("FUND_BENCHMARK_PRIM")
                                if fieldData.hasElement("FUND_TOTAL_ASSETS"):
                                    try:
                                        etf_info['aum'] = fieldData.getElementAsFloat("FUND_TOTAL_ASSETS")
                                    except:
                                        pass
                
                if event.eventType() == blpapi.Event.RESPONSE:
                    break
            
            print(f"ETF Info: {etf_info}")
            
            # Validate it's an ETF
            fund_type = etf_info.get('fund_type', '').upper()
            if 'ETF' not in fund_type and 'EXCHANGE' not in fund_type:
                return jsonify({
                    'success': False, 
                    'error': f"'{ticker}' is not an ETF. Fund type: {etf_info.get('fund_type', 'Unknown')}"
                }), 400
            
            # Step 2: Get holdings using TOP_MUTUAL_FUND_HOLDINGS
            holdings_request = refDataService.createRequest("ReferenceDataRequest")
            holdings_request.append("securities", ticker)
            holdings_request.append("fields", "TOP_MUTUAL_FUND_HOLDINGS")
            
            session.sendRequest(holdings_request)
            
            holdings = []
            
            while True:
                event = session.nextEvent(500)
                
                if event.eventType() == blpapi.Event.RESPONSE or \
                   event.eventType() == blpapi.Event.PARTIAL_RESPONSE:
                    
                    for msg in event:
                        securityDataArray = msg.getElement("securityData")
                        for i in range(securityDataArray.numValues()):
                            securityData = securityDataArray.getValueAsElement(i)
                            
                            if securityData.hasElement("fieldData"):
                                fieldData = securityData.getElement("fieldData")
                                
                                # Get holdings from TOP_MUTUAL_FUND_HOLDINGS
                                holdingsArray = None
                                if fieldData.hasElement("TOP_MUTUAL_FUND_HOLDINGS"):
                                    holdingsArray = fieldData.getElement("TOP_MUTUAL_FUND_HOLDINGS")
                                
                                if holdingsArray and holdingsArray.numValues() > 0:
                                    
                                    for j in range(min(holdingsArray.numValues(), 10)):  # Top 10
                                        holding = holdingsArray.getValueAsElement(j)
                                        holding_data = {}
                                        
                                        # Get ticker (Bloomberg returns "Ticker" field)
                                        if holding.hasElement("Ticker"):
                                            try:
                                                holding_data['ticker'] = holding.getElementAsString("Ticker")
                                            except:
                                                pass
                                        
                                        # Get name
                                        if holding.hasElement("Name"):
                                            try:
                                                holding_data['name'] = holding.getElementAsString("Name")
                                            except:
                                                pass
                                        
                                        # Get position (shares)
                                        if holding.hasElement("Position"):
                                            try:
                                                holding_data['shares'] = holding.getElementAsFloat("Position")
                                            except:
                                                pass
                                        
                                        # Get weight (Bloomberg returns "Percentage of Fund's Total Asset Value")
                                        if holding.hasElement("Percentage of Fund's Total Asset Value"):
                                            try:
                                                holding_data['weight'] = holding.getElementAsFloat("Percentage of Fund's Total Asset Value")
                                            except:
                                                pass
                                        
                                        # Add holding if we got a ticker
                                        if holding_data.get('ticker'):
                                            holdings.append(holding_data)
                
                if event.eventType() == blpapi.Event.RESPONSE:
                    break
            
            print(f"\nFound {len(holdings)} holdings total")
            for h in holdings[:5]:
                print(f"  {h}")
            
        finally:
            session.stop()
        
        # Build response - map benchmark to Bloomberg index ticker
        benchmark = etf_info.get('benchmark', '')
        etf_name_upper = etf_info.get('name', '').upper()
        ticker_upper = ticker.upper()
        
        # Map common benchmarks/ETFs to their Bloomberg index tickers
        index_ticker_map = {
            # S&P indices
            'S&P 500': 'SPX Index',
            'S&P 500 INDEX': 'SPX Index',
            'S&P500': 'SPX Index',
            # NASDAQ
            'NASDAQ 100': 'NDX Index',
            'NASDAQ-100': 'NDX Index',
            'NASDAQ 100 INDEX': 'NDX Index',
            # Russell
            'RUSSELL 2000': 'RTY Index',
            'RUSSELL 2000 INDEX': 'RTY Index',
            # MSCI
            'MSCI EAFE': 'MXEA Index',
            'MSCI EMERGING': 'MXEF Index',
            'MSCI EMERGING MARKETS': 'MXEF Index',
            'MSCI WORLD': 'MXWD Index',
            # Dow
            'DOW JONES': 'INDU Index',
            'DJIA': 'INDU Index',
        }
        
        # ETF ticker to index ticker mapping (common ETFs)
        etf_to_index = {
            'SPY US EQUITY': 'SPX Index',
            'IVV US EQUITY': 'SPX Index',
            'VOO US EQUITY': 'SPX Index',
            'QQQ US EQUITY': 'NDX Index',
            'IWM US EQUITY': 'RTY Index',
            'EFA US EQUITY': 'MXEA Index',
            'EEM US EQUITY': 'MXEF Index',
            'VEA US EQUITY': 'MXEA Index',
            'VWO US EQUITY': 'MXEF Index',
            'DIA US EQUITY': 'INDU Index',
            'VTI US EQUITY': 'SPX Index',  # Approximate with S&P 500
            'SCHD US EQUITY': 'SPX Index',  # Dividend ETF
            'XLK US EQUITY': 'S5INFT Index',  # Tech sector
            'XLF US EQUITY': 'S5FINL Index',  # Financials sector
            'XLE US EQUITY': 'S5ENRS Index',  # Energy sector
            'XLV US EQUITY': 'S5HLTH Index',  # Healthcare sector
            'XLI US EQUITY': 'S5INDU Index',  # Industrials sector
            'XLY US EQUITY': 'S5CONS Index',  # Consumer discretionary
            'XLP US EQUITY': 'S5CONS Index',  # Consumer staples (approximate)
            'XLU US EQUITY': 'S5UTIL Index',  # Utilities sector
            'XLB US EQUITY': 'S5MATR Index',  # Materials sector
            'XLRE US EQUITY': 'S5RLST Index',  # Real estate sector
        }
        
        # Try to find index ticker
        index_ticker = ''
        
        # First, try direct ETF mapping
        if ticker_upper in etf_to_index:
            index_ticker = etf_to_index[ticker_upper]
        # Then try benchmark mapping
        elif benchmark:
            benchmark_upper = benchmark.upper()
            for key, value in index_ticker_map.items():
                if key in benchmark_upper:
                    index_ticker = value
                    break
        
        # If still no match, try to infer from ETF name
        if not index_ticker:
            if 'S&P 500' in etf_name_upper or 'S&P500' in etf_name_upper:
                index_ticker = 'SPX Index'
            elif 'NASDAQ' in etf_name_upper:
                index_ticker = 'NDX Index'
            elif 'RUSSELL 2000' in etf_name_upper:
                index_ticker = 'RTY Index'
            elif 'EMERGING' in etf_name_upper:
                index_ticker = 'MXEF Index'
            elif 'EAFE' in etf_name_upper or 'DEVELOPED' in etf_name_upper:
                index_ticker = 'MXEA Index'
        
        # Fallback: use ETF ticker itself for relative comparison
        if not index_ticker:
            index_ticker = ticker  # Use ETF as benchmark
        
        result = {
            'success': True,
            'etf_ticker': ticker,
            'etf_name': etf_info.get('name', ticker),
            'fund_type': etf_info.get('fund_type', 'ETF'),
            'index_ticker': index_ticker,
            'index_name': benchmark or index_ticker,
            'holdings': holdings,
            'holdings_count': len(holdings)
        }
        
        print(f"Returning ETF data: index={index_ticker}, {len(holdings)} holdings")
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/relative_pe/stocks', methods=['POST'])
def relative_pe_stocks():
    """Calculate relative P/E for stocks vs their sector/country index
    
    POST body: {
        "sector_index": "S5RLST Index",
        "tickers": ["AMT US", "PLD US", ...]
    }
    
    Returns: {
        "success": true,
        "sector_index": "S5RLST Index",
        "data": [
            {
                "ticker": "AMT US",
                "name": "American Tower",
                "current_pe": 45.2,
                "current_relative_pe": 1.15,
                "mean_relative_pe": 1.08,
                "median_relative_pe": 1.05,
                "std_relative_pe": 0.12,
                "z_score": 0.58,
                "discount_to_mean": 6.5,
                "history": [1.02, 1.05, ...]
            },
            ...
        ]
    }
    """
    try:
        import numpy as np
        from datetime import timedelta
        
        data = request.json
        sector_index = data.get('sector_index')
        tickers = data.get('tickers', [])
        
        if not sector_index:
            return jsonify({'success': False, 'error': 'No sector_index provided'}), 400
        if not tickers:
            return jsonify({'success': False, 'error': 'No tickers provided'}), 400
        
        print(f"\n=== Relative P/E Analysis: Stocks vs {sector_index} ===")
        print(f"Analyzing {len(tickers)} stocks")
        
        # Connect to Bloomberg
        sessionOptions = blpapi.SessionOptions()
        sessionOptions.setServerHost("localhost")
        sessionOptions.setServerPort(8194)
        session = blpapi.Session(sessionOptions)
        
        if not session.start():
            return jsonify({'success': False, 'error': 'Failed to start Bloomberg session'}), 500
        
        if not session.openService("//blp/refdata"):
            session.stop()
            return jsonify({'success': False, 'error': 'Failed to open Bloomberg service'}), 500
        
        try:
            refDataService = session.getService("//blp/refdata")
            request_obj = refDataService.createRequest("HistoricalDataRequest")
            
            # Add sector index first
            request_obj.append("securities", sector_index)
            
            # Add stock tickers (convert to Bloomberg format)
            bloomberg_tickers = []
            for ticker in tickers:
                bloomberg_ticker = convert_to_bloomberg_ticker(ticker)
                bloomberg_tickers.append(bloomberg_ticker)
                request_obj.append("securities", bloomberg_ticker)
            
            # Add forward P/E field
            request_obj.append("fields", "BEST_PE_RATIO")
            
            # Add override for Best Fit forward period
            overrides = request_obj.getElement("overrides")
            override1 = overrides.appendElement()
            override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
            override1.setElement("value", "BF")
            
            # Set date range (5 years)
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365 * 5)
            request_obj.set("startDate", start_date.strftime("%Y%m%d"))
            request_obj.set("endDate", end_date.strftime("%Y%m%d"))
            request_obj.set("periodicitySelection", "MONTHLY")
            
            session.sendRequest(request_obj)
            
            # Collect P/E data by date for each security
            pe_data = {}  # ticker -> {date_str: pe_value}
            
            while True:
                event = session.nextEvent(500)
                
                if event.eventType() == blpapi.Event.RESPONSE or \
                   event.eventType() == blpapi.Event.PARTIAL_RESPONSE:
                    
                    for msg in event:
                        securityData = msg.getElement("securityData")
                        ticker = securityData.getElementAsString("security")
                        
                        if ticker not in pe_data:
                            pe_data[ticker] = {}
                        
                        if securityData.hasElement("fieldData"):
                            fieldDataArray = securityData.getElement("fieldData")
                            
                            for j in range(fieldDataArray.numValues()):
                                fieldData = fieldDataArray.getValueAsElement(j)
                                date = fieldData.getElementAsDatetime("date")
                                date_str = date.strftime('%Y-%m-%d')
                                
                                if fieldData.hasElement("BEST_PE_RATIO"):
                                    try:
                                        pe_value = fieldData.getElementAsFloat("BEST_PE_RATIO")
                                        if pe_value > 0:
                                            pe_data[ticker][date_str] = pe_value
                                    except:
                                        pass
                
                if event.eventType() == blpapi.Event.RESPONSE:
                    break
        
        finally:
            session.stop()
        
        # Check if we have sector index data
        if sector_index not in pe_data or not pe_data[sector_index]:
            return jsonify({'success': False, 'error': f'No P/E data for sector index {sector_index}'}), 500
        
        sector_pe = pe_data[sector_index]
        print(f"Sector index {sector_index}: {len(sector_pe)} data points")
        
        # Get all dates where we have sector data
        sector_dates = sorted(sector_pe.keys())
        
        # Calculate relative P/E for each stock
        results = []
        
        for bloomberg_ticker in bloomberg_tickers:
            if bloomberg_ticker not in pe_data:
                print(f"  Warning: No data for {bloomberg_ticker}")
                continue
            
            stock_pe = pe_data[bloomberg_ticker]
            
            # Calculate relative P/E for dates where both have data
            relative_pe_values = []
            relative_pe_history = []
            
            for date_str in sector_dates:
                if date_str in stock_pe and date_str in sector_pe:
                    if sector_pe[date_str] > 0:
                        rel_pe = stock_pe[date_str] / sector_pe[date_str]
                        relative_pe_values.append(rel_pe)
                        relative_pe_history.append(round(rel_pe, 3))
            
            if len(relative_pe_values) < 12:
                print(f"  Warning: Insufficient data for {bloomberg_ticker} ({len(relative_pe_values)} points)")
                continue
            
            # Calculate statistics
            current_relative_pe = relative_pe_values[-1]
            mean_relative_pe = float(np.mean(relative_pe_values))
            median_relative_pe = float(np.median(relative_pe_values))
            std_relative_pe = float(np.std(relative_pe_values))
            
            # Z-score: how many std devs from mean
            z_score = (current_relative_pe - mean_relative_pe) / std_relative_pe if std_relative_pe > 0 else 0
            
            # Get current absolute P/E
            latest_date = max(stock_pe.keys())
            current_pe = stock_pe[latest_date]
            
            # Discount to mean (negative = trading cheap)
            discount_to_mean = ((current_relative_pe / mean_relative_pe) - 1) * 100
            
            # Get display name (strip " Equity" suffix for cleaner display)
            display_name = bloomberg_ticker.replace(' Equity', '').replace(' US', '')
            
            results.append({
                'ticker': bloomberg_ticker,
                'name': display_name,
                'current_pe': round(current_pe, 2),
                'current_relative_pe': round(current_relative_pe, 3),
                'mean_relative_pe': round(mean_relative_pe, 3),
                'median_relative_pe': round(median_relative_pe, 3),
                'std_relative_pe': round(std_relative_pe, 3),
                'z_score': round(z_score, 2),
                'discount_to_mean': round(discount_to_mean, 1),
                'history': relative_pe_history[-60:]  # Last 60 months
            })
            
            print(f"  {bloomberg_ticker}: Rel P/E={current_relative_pe:.2f}x, Mean={mean_relative_pe:.2f}x, Z={z_score:.2f}")
        
        # Sort by z-score (most undervalued first)
        results.sort(key=lambda x: x['z_score'])
        
        print(f"\nAnalysis complete: {len(results)} stocks with sufficient data")
        
        return jsonify({
            'success': True,
            'sector_index': sector_index,
            'data': results,
            'dates': sector_dates[-60:]  # Last 60 months of dates
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    print("="*60)
    print("Bloomberg P/E Dashboard Backend")
    print("="*60)
    print("Server starting on http://localhost:5000")
    print("Make sure Bloomberg Terminal is running!")
    print("="*60)
    app.run(debug=True, port=5000, use_reloader=False)
