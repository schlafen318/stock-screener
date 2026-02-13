"""
Index to Stock Mapping for CIO Workflow
Maps each index/sector to 10 representative stocks for detailed analysis
"""

# Main mapping dictionary: index ticker -> list of stock tickers (Bloomberg format)
SECTOR_STOCKS = {
    # Global Benchmarks
    'MXWD Index': ['MSFT US', 'AAPL US', 'NVDA US', 'GOOGL US', 'AMZN US', 'META US', 'TSLA US', 'BRK/B US', 'LLY US', 'AVGO US'],

    # Developed Markets
    'SPX Index': ['MSFT US', 'AAPL US', 'NVDA US', 'GOOGL US', 'AMZN US', 'META US', 'TSLA US', 'BRK/B US', 'LLY US', 'AVGO US'],
    'MXEA Index': ['ASML NA', 'NVO DC', 'SAP GR', 'TM JP', 'NESN SW', 'RMS FP', 'AZN LN', 'MC FP', 'OR FP', 'PRX NA'],
    'MXEF Index': ['2330 TT', '005930 KS', '700 HK', 'RELIANCE IN', 'VALE US', 'ITUB US', 'BBD US', 'PBR US', '939 HK', 'TSM US'],
    'TPX Index': ['7203 JP', '6758 JP', '6861 JP', '9984 JP', '8306 JP', '9433 JP', '4063 JP', '6098 JP', '4502 JP', '4568 JP'],
    'UKX Index': ['AZN LN', 'SHEL LN', 'HSBA LN', 'ULVR LN', 'BP/ LN', 'GSK LN', 'DGE LN', 'RIO LN', 'LSEG LN', 'RELX LN'],
    'DAX Index': ['SAP GR', 'SIE GR', 'ALV GR', 'AIR GR', 'DTE GR', 'MBG GR', 'VOW3 GR', 'BAS GR', 'BAYN GR', 'MUV2 GR'],
    'CAC Index': ['MC FP', 'OR FP', 'SAN FP', 'AIR FP', 'TTE FP', 'BN FP', 'SU FP', 'AI FP', 'RMS FP', 'DSY FP'],
    'RTY Index': ['SMCI US', 'WDAY US', 'DXCM US', 'OKTA US', 'ZS US', 'ENPH US', 'LSCC US', 'AEIS US', 'BILL US', 'FRPT US'],

    # Emerging Markets
    'MXCN Index': ['2330 TT', '700 HK', 'BABA US', '9988 HK', '9618 HK', 'PDD US', '3690 HK', '1398 HK', '939 HK', '2318 HK'],
    'MXIN Index': ['RELIANCE IN', 'INFY US', 'HDB US', 'IBN US', 'WIT US', 'SIFY US', 'HDFCB IN', 'TCS IN', 'BHARTIARTL IN', 'ITC IN'],
    'MXBR Index': ['VALE US', 'ITUB US', 'BBD US', 'PBR US', 'ABEV US', 'SBS US', 'TIMB US', 'ERJ US', 'BSBR US', 'CIG US'],
    'MXZA Index': ['ANG SJ', 'NPN SJ', 'SHP SJ', 'ABG SJ', 'SBK SJ', 'FSR SJ', 'SOL SJ', 'BTI SJ', 'GLN SJ', 'REM SJ'],
    'MXKR Index': ['005930 KS', '000660 KS', '051910 KS', '035420 KS', '035720 KS', '068270 KS', '005380 KS', '012330 KS', '028260 KS', '207940 KS'],
    'MXMY Index': ['MAYBANK MK', 'PBBANK MK', 'TENAGA MK', 'CIMB MK', 'IOICORP MK', 'PETGAS MK', 'TOPGLOV MK', 'HAPSENG MK', 'SIME MK', 'DIGI MK'],
    'MXID Index': ['BBCA IJ', 'BBRI IJ', 'TLKM IJ', 'ASII IJ', 'BMRI IJ', 'UNVR IJ', 'HMSP IJ', 'KLBF IJ', 'GGRM IJ', 'ICBP IJ'],
    'MXTH Index': ['PTT TB', 'CPALL TB', 'AOT TB', 'ADVANC TB', 'SCB TB', 'KBANK TB', 'BBL TB', 'TRUE TB', 'TOP TB', 'INTUCH TB'],

    # US Sectors (S&P 500)
    'S5INFT Index': ['MSFT US', 'AAPL US', 'NVDA US', 'GOOGL US', 'META US', 'AVGO US', 'ORCL US', 'ADBE US', 'CRM US', 'ACN US'],
    'S5HLTH Index': ['LLY US', 'UNH US', 'JNJ US', 'ABBV US', 'MRK US', 'TMO US', 'ABT US', 'DHR US', 'PFE US', 'AMGN US'],
    'S5FINL Index': ['BRK/B US', 'JPM US', 'V US', 'MA US', 'BAC US', 'WFC US', 'MS US', 'GS US', 'SPGI US', 'BLK US'],
    'S5CONS Index': ['AMZN US', 'TSLA US', 'HD US', 'MCD US', 'NKE US', 'SBUX US', 'LOW US', 'TJX US', 'BKNG US', 'CMG US'],
    'S5COMS Index': ['GOOGL US', 'META US', 'NFLX US', 'DIS US', 'CMCSA US', 'VZ US', 'T US', 'TMUS US', 'CHTR US', 'OMC US'],
    'S5INDU Index': ['CAT US', 'UNP US', 'HON US', 'RTX US', 'UPS US', 'BA US', 'DE US', 'LMT US', 'GE US', 'MMM US'],
    'S5STAPLES Index': ['PG US', 'KO US', 'PEP US', 'COST US', 'WMT US', 'PM US', 'MO US', 'MDLZ US', 'CL US', 'EL US'],
    'S5ENRS Index': ['XOM US', 'CVX US', 'COP US', 'SLB US', 'EOG US', 'MPC US', 'PSX US', 'VLO US', 'OXY US', 'HAL US'],
    'S5UTIL Index': ['NEE US', 'DUK US', 'SO US', 'D US', 'AEP US', 'EXC US', 'SRE US', 'PCG US', 'XEL US', 'ED US'],
    'S5MATR Index': ['LIN US', 'APD US', 'SHW US', 'ECL US', 'NEM US', 'FCX US', 'DOW US', 'NUE US', 'VMC US', 'MLM US'],
    'S5RLST Index': ['AMT US', 'PLD US', 'CCI US', 'EQIX US', 'PSA US', 'WELL US', 'SPG US', 'DLR US', 'O US', 'VICI US'],
}

# Index names for display purposes
INDEX_NAMES = {
    'MXWD Index': 'MSCI World',
    'SPX Index': 'S&P 500',
    'MXEA Index': 'MSCI EAFE',
    'MXEF Index': 'MSCI Emerging Markets',
    'TPX Index': 'TOPIX',
    'UKX Index': 'FTSE 100',
    'DAX Index': 'DAX',
    'CAC Index': 'CAC 40',
    'RTY Index': 'Russell 2000',
    'MXCN Index': 'MSCI China',
    'MXIN Index': 'MSCI India',
    'MXBR Index': 'MSCI Brazil',
    'MXZA Index': 'MSCI South Africa',
    'MXKR Index': 'MSCI Korea',
    'MXMY Index': 'MSCI Malaysia',
    'MXID Index': 'MSCI Indonesia',
    'MXTH Index': 'MSCI Thailand',
    'S5INFT Index': 'S&P 500 Information Technology',
    'S5HLTH Index': 'S&P 500 Health Care',
    'S5FINL Index': 'S&P 500 Financials',
    'S5CONS Index': 'S&P 500 Consumer Discretionary',
    'S5COMS Index': 'S&P 500 Communication Services',
    'S5INDU Index': 'S&P 500 Industrials',
    'S5STAPLES Index': 'S&P 500 Consumer Staples',
    'S5ENRS Index': 'S&P 500 Energy',
    'S5UTIL Index': 'S&P 500 Utilities',
    'S5MATR Index': 'S&P 500 Materials',
    'S5RLST Index': 'S&P 500 Real Estate',
}


def get_sector_stocks(index_ticker):
    """
    Get the list of representative stocks for a given index/sector

    Args:
        index_ticker (str): Bloomberg ticker for the index (e.g., 'SPX Index')

    Returns:
        list: List of stock tickers in Bloomberg format, or empty list if not found
    """
    return SECTOR_STOCKS.get(index_ticker, [])


def get_index_name(index_ticker):
    """
    Get the display name for an index

    Args:
        index_ticker (str): Bloomberg ticker for the index

    Returns:
        str: Display name, or the ticker itself if not found
    """
    return INDEX_NAMES.get(index_ticker, index_ticker)


def get_all_indices():
    """
    Get list of all indices that have stock mappings

    Returns:
        list: List of index tickers
    """
    return list(SECTOR_STOCKS.keys())
