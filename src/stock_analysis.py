"""
Stock Valuation Analysis - Bear/Base/Bull Case Calculator
Replicates the NVDA.xlsx analysis methodology
"""

import blpapi
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def download_stock_data(ticker):
    """Download comprehensive stock data from Bloomberg"""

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

    # Current data fields
    current_fields = [
        "PX_LAST",              # Last price
        "VOLATILITY_30D",       # 30-day volatility
        "BEST_PE_RATIO",        # Forward P/E
        "PE_RATIO",             # Trailing P/E
        "BEST_TARGET_PRICE",    # Consensus price target
        "TRAIL_12M_EPS",        # Trailing 12-month EPS
    ]

    # Get current data
    request = refDataService.createRequest("ReferenceDataRequest")
    request.append("securities", ticker)
    for field in current_fields:
        request.append("fields", field)

    session.sendRequest(request)

    current_data = {}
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
                        for field in current_fields:
                            if fieldData.hasElement(field):
                                try:
                                    current_data[field] = fieldData.getElementAsFloat(field)
                                except:
                                    current_data[field] = None
                            else:
                                current_data[field] = None

            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        session.stop()
        return None, f"Error getting current data: {str(e)}"

    # Get historical P/E data (last 5 years) for both stock and MXWD index
    request = refDataService.createRequest("HistoricalDataRequest")
    request.append("securities", ticker)
    request.append("securities", "MXWD Index")  # MSCI World Index for relative P/E
    request.append("fields", "BEST_PE_RATIO")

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

    historical_pe = []
    historical_pe_with_dates = []
    mxwd_pe_with_dates = []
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

                        for j in range(fieldDataArray.numValues()):
                            fieldData = fieldDataArray.getValueAsElement(j)
                            date = fieldData.getElementAsDatetime("date")

                            if fieldData.hasElement("BEST_PE_RATIO"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_PE_RATIO")
                                    if value > 0:
                                        if security == ticker:
                                            historical_pe.append(value)
                                            historical_pe_with_dates.append({
                                                'date': date,
                                                'pe': value
                                            })
                                        elif security == "MXWD Index":
                                            mxwd_pe_with_dates.append({
                                                'date': date,
                                                'pe': value
                                            })
                                except:
                                    pass

            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        session.stop()
        return None, f"Error getting historical P/E: {str(e)}"

    # Get historical forward EPS (to calculate growth rate)
    request = refDataService.createRequest("HistoricalDataRequest")
    request.append("securities", ticker)
    request.append("fields", "BEST_EPS")

    # Get last 2 years of monthly data to calculate growth trend
    eps_end_date = datetime.now()
    eps_start_date = eps_end_date - timedelta(days=365*2)

    request.set("startDate", eps_start_date.strftime("%Y%m%d"))
    request.set("endDate", eps_end_date.strftime("%Y%m%d"))
    request.set("periodicitySelection", "MONTHLY")

    # Add override for Best Fit forward period
    overrides = request.getElement("overrides")
    override1 = overrides.appendElement()
    override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
    override1.setElement("value", "BF")

    session.sendRequest(request)

    forward_eps_history = []
    try:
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
                                    if value > 0:
                                        forward_eps_history.append({
                                            'date': date,
                                            'eps': value
                                        })
                                except:
                                    pass

            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        session.stop()
        return None, f"Error getting forward EPS history: {str(e)}"

    # Get 24M forward EPS (for Method 2)
    request = refDataService.createRequest("HistoricalDataRequest")
    request.append("securities", ticker)
    request.append("fields", "BEST_EPS")

    # Get recent data (just need current value)
    eps_24m_end_date = datetime.now()
    eps_24m_start_date = eps_24m_end_date - timedelta(days=90)  # Last 3 months

    request.set("startDate", eps_24m_start_date.strftime("%Y%m%d"))
    request.set("endDate", eps_24m_end_date.strftime("%Y%m%d"))
    request.set("periodicitySelection", "MONTHLY")

    # Add override for 24-month forward period
    overrides = request.getElement("overrides")
    override1 = overrides.appendElement()
    override1.setElement("fieldId", "BEST_FPERIOD_OVERRIDE")
    override1.setElement("value", "2BF")  # 24 months forward

    session.sendRequest(request)

    forward_eps_24m = None
    try:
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

                            if fieldData.hasElement("BEST_EPS"):
                                try:
                                    value = fieldData.getElementAsFloat("BEST_EPS")
                                    if value > 0:
                                        forward_eps_24m = value  # Use most recent value
                                except:
                                    pass

            if event.eventType() == blpapi.Event.RESPONSE:
                break
    except Exception as e:
        # Don't fail if 24M EPS is not available
        print(f"Warning: Could not fetch 24M forward EPS: {str(e)}")
        forward_eps_24m = None

    finally:
        session.stop()

    # Get current forward EPS
    current_forward_eps = forward_eps_history[-1]['eps'] if forward_eps_history else None

    return {
        'current': current_data,
        'historical_pe': historical_pe,
        'historical_pe_with_dates': historical_pe_with_dates,
        'mxwd_pe_with_dates': mxwd_pe_with_dates,
        'forward_eps': current_forward_eps,
        'forward_eps_history': forward_eps_history,
        'forward_eps_24m': forward_eps_24m
    }, None

def calculate_eps_growth_rate(eps_history):
    """Calculate 6-month growth rate of forward EPS"""
    if not eps_history or len(eps_history) < 7:
        return None, None

    # Calculate 6-month growth rates
    growth_rates = []
    growth_details = []

    for i in range(6, len(eps_history)):
        current_eps = eps_history[i]['eps']
        past_eps = eps_history[i-6]['eps']
        if past_eps > 0:
            growth = (current_eps / past_eps) - 1
            growth_rates.append(growth)
            growth_details.append({
                'date': eps_history[i]['date'],
                'eps': current_eps,
                'eps_6m_ago': past_eps,
                'growth_rate': growth
            })

    if not growth_rates:
        return None, None

    # Use median growth rate to be more robust
    median_growth = float(np.median(growth_rates))

    # Return both the median and the detailed calculation data
    return median_growth, growth_details

def project_forward_eps(current_eps, growth_rate_6m):
    """Project forward EPS for 6M and 12M out"""
    # 6 months forward
    eps_6m_fwd = current_eps * (1 + growth_rate_6m)

    # 12 months forward (apply growth rate twice)
    eps_12m_fwd = eps_6m_fwd * (1 + growth_rate_6m)

    return {
        'current': round(current_eps, 1),
        '6m_forward': round(eps_6m_fwd, 1),
        '12m_forward': round(eps_12m_fwd, 1),
        'growth_rate_6m': round(growth_rate_6m * 100, 1)  # As percentage
    }

def calculate_eps_projections_all_methods(current_fwd_eps_12m, fwd_eps_24m, eps_history, trailing_eps, user_growth_rate=None):
    """
    Calculate future 12M forward EPS using 3 methods:

    Method 1: Historical extrapolation (current method)
    Method 2: Bloomberg 24M consensus
    Method 3: User input growth rate

    Returns: dict with all 3 methods' results
    """

    # Method 1: Historical extrapolation
    growth_rate, _ = calculate_eps_growth_rate(eps_history)
    method1 = None
    if growth_rate is not None:
        method1 = {
            'eps_6m': round(current_fwd_eps_12m * (1 + growth_rate), 1),
            'eps_12m': round(current_fwd_eps_12m * (1 + growth_rate) ** 2, 1),
            'growth_rate': round(growth_rate * 100, 1),  # As percentage
            'methodology': 'Historical median 6M growth rate',
            'formula_6m': f'{current_fwd_eps_12m:.1f} × (1 + {growth_rate*100:.1f}%)',
            'formula_12m': f'{current_fwd_eps_12m:.1f} × (1 + {growth_rate*100:.1f}%)²'
        }

    # Method 2: Bloomberg 24M consensus
    method2 = None
    if fwd_eps_24m is not None and fwd_eps_24m > 0:
        eps_6m = (current_fwd_eps_12m + fwd_eps_24m) / 2  # Linear interpolation

        # Calculate implied 12-month growth rate from 12M to 24M consensus
        implied_growth_rate = None
        if current_fwd_eps_12m and current_fwd_eps_12m > 0:
            implied_growth_rate = (fwd_eps_24m - current_fwd_eps_12m) / current_fwd_eps_12m

        method2 = {
            'eps_6m': round(eps_6m, 1),
            'eps_12m': round(fwd_eps_24m, 1),
            'growth_rate': round(implied_growth_rate * 100, 1) if implied_growth_rate is not None else None,  # As percentage
            'methodology': 'Bloomberg 24M consensus estimate',
            'formula_6m': f'({current_fwd_eps_12m:.1f} + {fwd_eps_24m:.1f}) / 2',
            'formula_12m': f'Bloomberg 24M estimate: {fwd_eps_24m:.1f}'
        }

    # Method 3: User input
    method3 = None
    if user_growth_rate is not None:
        method3 = {
            'eps_6m': round(current_fwd_eps_12m * (1 + user_growth_rate), 1),
            'eps_12m': round(current_fwd_eps_12m * (1 + user_growth_rate) ** 2, 1),
            'growth_rate': round(user_growth_rate * 100, 1),  # As percentage
            'methodology': 'User-specified growth rate',
            'formula_6m': f'{current_fwd_eps_12m:.1f} × (1 + {user_growth_rate*100:.1f}%)',
            'formula_12m': f'{current_fwd_eps_12m:.1f} × (1 + {user_growth_rate*100:.1f}%)²'
        }

    return {
        'method1_historical': method1,
        'method2_consensus': method2,
        'method3_custom': method3,
        'current_12m_fwd': round(current_fwd_eps_12m, 1) if current_fwd_eps_12m else None,
        'trailing_eps': round(trailing_eps, 1) if trailing_eps else None,
        'fwd_24m_consensus': round(fwd_eps_24m, 1) if fwd_eps_24m else None
    }

def calculate_pe_statistics(historical_pe):
    """Calculate P/E statistics from historical data"""
    if not historical_pe or len(historical_pe) < 2:
        return None

    pe_array = np.array(historical_pe)

    return {
        'mean': float(np.mean(pe_array)),
        'median': float(np.median(pe_array)),
        'std': float(np.std(pe_array)),
        'min': float(np.min(pe_array)),
        'max': float(np.max(pe_array)),
        'count': len(historical_pe)
    }

def calculate_price_targets(current_price, eps_projections, pe_stats, consensus_target=None):
    """Calculate bear/base/bull case price targets using projected EPS"""

    if not eps_projections:
        return None

    # Calculate P/E multiples for each scenario
    # Bear case: mean - 1 standard deviation
    bear_pe = pe_stats['mean'] - pe_stats['std']

    # Base case: mean
    base_pe = pe_stats['mean']

    # Bull case: mean + 1 standard deviation
    bull_pe = pe_stats['mean'] + pe_stats['std']

    # Calculate price targets using projected EPS
    # 6-month target = 6M forward EPS × P/E multiple
    bear_price_6m = bear_pe * eps_projections['6m_forward']
    base_price_6m = base_pe * eps_projections['6m_forward']
    bull_price_6m = bull_pe * eps_projections['6m_forward']

    # 12-month target = 12M forward EPS × P/E multiple
    bear_price_12m = bear_pe * eps_projections['12m_forward']
    base_price_12m = base_pe * eps_projections['12m_forward']
    bull_price_12m = bull_pe * eps_projections['12m_forward']

    # Calculate upside/downside
    results = {
        'bear': {
            'pe': round(bear_pe, 1),
            'price_6m': round(bear_price_6m, 1),
            'price_12m': round(bear_price_12m, 1),
            'upside_6m': round((bear_price_6m / current_price - 1) * 100, 1),
            'upside_12m': round((bear_price_12m / current_price - 1) * 100, 1)
        },
        'base': {
            'pe': round(base_pe, 1),
            'price_6m': round(base_price_6m, 1),
            'price_12m': round(base_price_12m, 1),
            'upside_6m': round((base_price_6m / current_price - 1) * 100, 1),
            'upside_12m': round((base_price_12m / current_price - 1) * 100, 1)
        },
        'bull': {
            'pe': round(bull_pe, 1),
            'price_6m': round(bull_price_6m, 1),
            'price_12m': round(bull_price_12m, 1),
            'upside_6m': round((bull_price_6m / current_price - 1) * 100, 1),
            'upside_12m': round((bull_price_12m / current_price - 1) * 100, 1)
        }
    }

    # Add consensus if available
    if consensus_target:
        results['consensus'] = {
            'price_12m': round(consensus_target, 1),
            'upside_12m': round((consensus_target / current_price - 1) * 100, 1)
        }

    return results

def analyze_stock(ticker, user_growth_rate=None):
    """Complete stock analysis

    Args:
        ticker: Stock ticker symbol
        user_growth_rate: Optional user-specified growth rate (as decimal, e.g., 0.15 for 15%)
    """

    # Download data
    data, error = download_stock_data(ticker)
    if error:
        return None, error

    current_price = data['current'].get('PX_LAST')
    forward_eps = data['forward_eps']
    eps_history = data['forward_eps_history']
    forward_eps_24m = data.get('forward_eps_24m')
    trailing_eps = data['current'].get('TRAIL_12M_EPS')

    if not current_price or not forward_eps:
        return None, "Missing required data (price or forward EPS)"

    # Calculate EPS projections using all 3 methods
    print(f"\n=== Calculating EPS Projections ===")
    print(f"Current 12M fwd EPS: {forward_eps}")
    print(f"24M fwd EPS: {forward_eps_24m}")
    print(f"Trailing EPS: {trailing_eps}")
    print(f"User growth rate: {user_growth_rate}")

    eps_projections_all = calculate_eps_projections_all_methods(
        forward_eps,
        forward_eps_24m,
        eps_history,
        trailing_eps,
        user_growth_rate
    )

    print(f"eps_projections_all calculated:")
    print(f"  method1_historical: {eps_projections_all.get('method1_historical') is not None}")
    print(f"  method2_consensus: {eps_projections_all.get('method2_consensus') is not None}")
    print(f"  method3_custom: {eps_projections_all.get('method3_custom') is not None}")

    # For backward compatibility, use Method 1 as default eps_projections
    eps_growth_rate, growth_details = calculate_eps_growth_rate(eps_history)
    if eps_growth_rate is None:
        # Fallback: try to use Method 2 or Method 3
        if eps_projections_all['method2_consensus']:
            method = eps_projections_all['method2_consensus']
        elif eps_projections_all['method3_custom']:
            method = eps_projections_all['method3_custom']
        else:
            return None, "Insufficient EPS data for any projection method"

        eps_projections = {
            'current': forward_eps,
            '6m_forward': method['eps_6m'],
            '12m_forward': method['eps_12m'],
            'growth_rate_6m': method.get('growth_rate', 0)
        }
    else:
        eps_projections = project_forward_eps(forward_eps, eps_growth_rate)

    # Calculate P/E statistics
    pe_stats = calculate_pe_statistics(data['historical_pe'])
    if not pe_stats:
        return None, "Insufficient historical P/E data"

    # Calculate price targets
    consensus_target = data['current'].get('BEST_TARGET_PRICE')
    price_targets = calculate_price_targets(
        current_price,
        eps_projections,
        pe_stats,
        consensus_target
    )

    # Prepare EPS history for visualization - use the raw forward_eps_history from Bloomberg
    print(f"\n=== Preparing Visualization Data ===")
    print(f"forward_eps_history from data available: {data.get('forward_eps_history') is not None}")
    print(f"forward_eps_history length: {len(data.get('forward_eps_history', [])) if data.get('forward_eps_history') else 0}")

    eps_history_viz = []
    fwd_eps_data = data.get('forward_eps_history', [])

    if fwd_eps_data:
        for item in fwd_eps_data:
            date_val = item.get('date')
            if hasattr(date_val, 'strftime'):
                date_str = date_val.strftime('%Y-%m-%d')
            elif hasattr(date_val, 'year'):  # Bloomberg datetime object
                date_str = f"{date_val.year}-{date_val.month:02d}-{date_val.day:02d}"
            else:
                date_str = str(date_val)

            eps_history_viz.append({
                'date': date_str,
                'eps': round(item['eps'], 1)
            })

    # Calculate growth rates for visualization from the same data
    growth_viz = []
    if fwd_eps_data and len(fwd_eps_data) >= 7:
        for i in range(6, len(fwd_eps_data)):
            current_item = fwd_eps_data[i]
            past_item = fwd_eps_data[i-6]

            if past_item['eps'] > 0:
                growth_rate = (current_item['eps'] / past_item['eps'] - 1) * 100  # As percentage

                date_val = current_item['date']
                if hasattr(date_val, 'strftime'):
                    date_str = date_val.strftime('%Y-%m-%d')
                elif hasattr(date_val, 'year'):
                    date_str = f"{date_val.year}-{date_val.month:02d}-{date_val.day:02d}"
                else:
                    date_str = str(date_val)

                growth_viz.append({
                    'date': date_str,
                    'eps': round(current_item['eps'], 1),
                    'eps_6m_ago': round(past_item['eps'], 1),
                    'growth_rate': round(growth_rate, 1)
                })

    print(f"After processing:")
    print(f"eps_history_viz length: {len(eps_history_viz)}")
    print(f"growth_viz length: {len(growth_viz)}")
    if eps_history_viz:
        print(f"First eps_history_viz: {eps_history_viz[0]}")
    if growth_viz:
        print(f"First growth_viz: {growth_viz[0]}")

    # Prepare historical P/E for visualization
    pe_history_viz = []
    pe_history_data = data.get('historical_pe_with_dates', [])

    if pe_history_data:
        for item in pe_history_data:
            date_val = item.get('date')
            if hasattr(date_val, 'strftime'):
                date_str = date_val.strftime('%Y-%m-%d')
            elif hasattr(date_val, 'year'):
                date_str = f"{date_val.year}-{date_val.month:02d}-{date_val.day:02d}"
            else:
                date_str = str(date_val)

            pe_history_viz.append({
                'date': date_str,
                'pe': round(item['pe'], 1)
            })

    print(f"pe_history_viz length: {len(pe_history_viz)}")
    if pe_history_viz:
        print(f"First pe_history_viz: {pe_history_viz[0]}")

    # Calculate relative P/E vs MXWD Index
    relative_pe_viz = []
    mxwd_data = data.get('mxwd_pe_with_dates', [])

    if pe_history_data and mxwd_data:
        # Create a dictionary for MXWD data for easy lookup by date
        mxwd_dict = {}
        for item in mxwd_data:
            date_val = item.get('date')
            if hasattr(date_val, 'strftime'):
                date_str = date_val.strftime('%Y-%m-%d')
            elif hasattr(date_val, 'year'):
                date_str = f"{date_val.year}-{date_val.month:02d}-{date_val.day:02d}"
            else:
                date_str = str(date_val)
            mxwd_dict[date_str] = item['pe']

        # Calculate relative P/E for each date
        relative_pe_values = []
        for pe_item in pe_history_viz:
            date_str = pe_item['date']
            if date_str in mxwd_dict:
                stock_pe = pe_item['pe']
                mxwd_pe = mxwd_dict[date_str]
                if mxwd_pe > 0:
                    relative_pe = stock_pe / mxwd_pe
                    relative_pe_viz.append({
                        'date': date_str,
                        'relative_pe': round(relative_pe, 1),
                        'stock_pe': stock_pe,
                        'mxwd_pe': round(mxwd_pe, 1)
                    })
                    relative_pe_values.append(relative_pe)

        # Calculate relative P/E statistics
        relative_pe_stats = None
        if relative_pe_values:
            relative_pe_stats = {
                'mean': round(np.mean(relative_pe_values), 1),
                'median': round(np.median(relative_pe_values), 1),
                'current': round(relative_pe_values[-1], 1) if relative_pe_values else None
            }

    print(f"relative_pe_viz length: {len(relative_pe_viz)}")
    if relative_pe_viz:
        print(f"First relative_pe_viz: {relative_pe_viz[0]}")
        if relative_pe_stats:
            print(f"Relative P/E stats: {relative_pe_stats}")
    print("=" * 50)

    # Compile results
    results = {
        'ticker': ticker,
        'date': datetime.now().strftime('%Y-%m-%d'),
        'current': {
            'price': round(current_price, 1),
            'volatility_30d': round(data['current'].get('VOLATILITY_30D', 0), 1),
            'forward_pe': round(data['current'].get('BEST_PE_RATIO', 0), 1),
            'trailing_pe': round(data['current'].get('PE_RATIO', 0), 1),
            'trailing_eps': round(trailing_eps, 1) if trailing_eps else None,
        },
        'forward_eps': round(forward_eps, 1),
        'eps_projections': eps_projections,  # Backward compatibility (Method 1)
        'eps_projections_all': eps_projections_all,  # All 3 methods
        'pe_stats': pe_stats,
        'price_targets': price_targets,
        'eps_history': eps_history_viz,
        'growth_calculation': growth_viz,
        'pe_history': pe_history_viz,
        'relative_pe_history': relative_pe_viz,
        'relative_pe_stats': relative_pe_stats if relative_pe_viz else None
    }

    return results, None
