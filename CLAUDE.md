# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A Flask-based web application for analyzing stock P/E ratios and growth metrics using Bloomberg Terminal data. The application provides three main features:
1. Forward P/E Dashboard - Historical P/E visualization for SaaS companies
2. Stock Analysis - Bear/base/bull case price targets using EPS growth projections
3. Relative P/E Scanner - Scan global indices for valuation opportunities vs MSCI World

## Development Commands

### Starting the Server
```bash
cd scripts
start_server.bat
```
This kills existing Python processes and starts Flask server on http://localhost:5000 using Bloomberg's Python at `C:\blp\bqnt\bootstrapper\python.exe`.

### Restarting the Server
```bash
cd scripts
restart_server.bat
```

### Running Tests
```bash
cd tests
python test_analysis.py              # Test stock analysis
python test_ticker_formats.py        # Test ticker conversion
python test_bloomberg_fields.py      # Test Bloomberg field availability
```

### Debugging
```bash
cd scripts
run_debug.bat                        # Run debug analysis script
```

Debug output is saved to `data/flask_response_test.json` for inspection.

## Architecture

### Core Components

**Flask Backend (src/app.py)**
- Main web server and API router
- Ticker format conversion (handles 15+ international exchanges)
- Serves HTML frontends from templates/
- Coordinates between Bloomberg API and analysis modules

**Stock Analysis (src/stock_analysis.py)**
- Downloads comprehensive stock data from Bloomberg
- Calculates EPS projections using 3 methods:
  1. Historical extrapolation (6-month median growth rate)
  2. Bloomberg 24M consensus estimates
  3. User-specified custom growth rate
- Generates bear/base/bull price targets using P/E statistics (mean ± 1 std dev)
- Calculates relative P/E vs MSCI World Index

**Relative P/E Scanner (src/relative_pe_scanner.py)**
- Scans 30+ global indices and US sectors
- Calculates 5-year relative P/E vs MSCI World
- Computes z-scores to identify undervalued/overvalued markets
- Includes EPS growth metrics (trailing and forward)

### Bloomberg Integration

**Critical Requirement**: Bloomberg Terminal must be running for the application to work.

**Connection Details**:
- Connects to localhost:8194
- Uses blpapi library (Bloomberg Python API)
- Requires Bloomberg's BQNT Python environment at `C:\blp\bqnt\bootstrapper\python.exe`

**Key Bloomberg Fields**:
- `BEST_PE_RATIO` - Forward P/E (with BEST_FPERIOD_OVERRIDE=BF)
- `PE_RATIO` - Trailing P/E
- `BEST_EPS` - Forward EPS estimate (12M or 24M)
- `TRAIL_12M_EPS` - Trailing 12-month EPS
- `PX_LAST` - Current price
- `BEST_TARGET_PRICE` - Consensus price target
- `VOLATILITY_30D` - 30-day volatility

**Recommended EPS Fields (Per Bloomberg Help Desk)**:
- **For Individual Stocks**:
  - `IS_COMP_EPS_ADJUSTED(fpt=ltm)` - Bloomberg-calculated or company-reported adjusted EPS (Last 12 Months)
  - `HEADLINE_EPS_MARKET(fpt=ltm)` - Also works for stocks
- **For Indexes**:
  - `HEADLINE_EPS_MARKET(fpt=ltm)` - Trailing 12-month EPS for indexes
  - `HEADLINE_EPS_MARKET(fpt=BT, FPO=1)` - Blended forward 12-month EPS estimate for indexes
    - `fpt=BT` sets Fiscal Period Type to "Blended Trailing"
    - `FPO=1` offsets the period forward by one for forward estimate
- **Note**: These field names use BQL (Bloomberg Query Language) syntax. When using the Python blpapi library:
  - For **ReferenceDataRequest** (current data): Use standard fields directly without overrides:
    - `TRAIL_12M_EPS` - Works for stocks (trailing 12-month EPS)
    - `IS_COMP_EPS_ADJUSTED` - Works for stocks (adjusted EPS)
    - `T12_EPS_AGGTE` - Works for indexes (trailing 12-month aggregate EPS)
  - For **HistoricalDataRequest**: Can use overrides with fields:
    - `IS_COMP_EPS_ADJUSTED` with override `FPT=LTM`
    - `HEADLINE_EPS_MARKET` with override `FPT=LTM` or `FPT=BT` and `FPO=1`

**Override Usage**:
- `BEST_FPERIOD_OVERRIDE=BF` - Best Fit forward period for P/E and EPS
- `BEST_FPERIOD_OVERRIDE=2BF` - 24-month forward EPS
- `FPT=LTM` - Last Twelve Months (for EPS fields)
- `FPT=BT` - Blended Trailing (for index EPS)
- `FPO=1` - Forward Period Offset by 1 (for forward estimates)

**Historical EPS Data Retrieval**:
When requesting historical time series EPS data:
- Use HistoricalDataRequest in Python blpapi
- For forward EPS (stocks): Use `BEST_EPS` with override `BEST_FPERIOD_OVERRIDE=BF`
- For trailing EPS: Standard fields like `TRAIL_12M_EPS` work in historical requests
- For indexes: Request `HEADLINE_EPS_MARKET` with override `FPT=LTM`
- For forward estimates on indexes: Use override `FPT=BT` and `FPO=1`
- Set periodicitySelection to 'MONTHLY' for time series data
- BQL equivalent (Excel): `headline_eps_market(fpt=ltm)` with `dates=range(start, end, frq=m)` and `fill=prev`
- Use `pct_diff()` function in BQL to calculate period-over-period growth rates

### Ticker Format Conversion

The system automatically converts various ticker formats to Bloomberg format:
- US stocks: `MSFT` → `MSFT US Equity`
- Taiwan: `2330.TW` → `2330 TT Equity`
- Hong Kong: `0700.HK` → `700 HK Equity`
- Japan: `7203.JP` → `7203 JP Equity`
- Europe: `SAP.DE` → `SAP GR Equity`, `MC.PA` → `MC FP Equity`

Full mapping in `convert_to_bloomberg_ticker()` in src/app.py. See docs/ticker_format_examples.txt for comprehensive examples.

### Stock Analysis Methodology

**EPS Projection Methods**:
1. **Historical Extrapolation** (Method 1): Calculates median 6-month growth rate from last 2 years of forward EPS data. Projects forward by applying growth rate twice for 12M.
2. **Bloomberg Consensus** (Method 2): Uses Bloomberg's 24M forward EPS estimate directly. Interpolates linearly for 6M.
3. **Custom Growth Rate** (Method 3): User provides annual growth rate. Applied twice for 12M projection.

**Price Target Calculation**:
- Bear case: (Mean P/E - 1 std dev) × Projected EPS
- Base case: Mean P/E × Projected EPS
- Bull case: (Mean P/E + 1 std dev) × Projected EPS
- Uses 5-year historical forward P/E data for statistics

**Relative P/E Analysis**:
- Calculates stock's forward P/E divided by MSCI World P/E for each month
- Provides mean, median, and current relative P/E
- Helps identify if stock is trading at discount/premium to historical relationship

### Data Flow

1. Frontend sends request to Flask API endpoint
2. Flask validates and converts ticker format
3. Analysis module connects to Bloomberg Terminal
4. Bloomberg returns historical and current data
5. Analysis module calculates projections and statistics
6. Results serialized to JSON and returned to frontend
7. Debug output saved to data/flask_response_test.json
8. CSV exports saved to data/ directory with timestamps

### API Endpoints

**Forward P/E Dashboard**:
- `GET /api/fields` - Available P/E field options
- `POST /api/download` - Download historical P/E data
- `GET /api/files` - List saved CSV files
- `GET /api/load/<filename>` - Load CSV file

**Stock Analysis**:
- `GET /api/analyze/<ticker>` - Analyze with default method
- `POST /api/analyze/<ticker>` - Analyze with custom growth rate (JSON body: `{"growth_rate": 0.15}`)

**Relative P/E Scanner**:
- `GET /api/scan` - Scan all indices

**Frontend Pages**:
- `GET /` - Forward P/E Dashboard
- `GET /analyze` - Stock Analysis page
- `GET /scanner` - Relative P/E Scanner page

## Data Storage

All data files are stored in `data/` directory:
- `pe_data_*.csv` - Historical P/E exports with timestamps
- `flask_response_test.json` - Latest API response for debugging
- `debug_output.json` - Debug information

Files are automatically created and timestamped (YYYYMMDD_HHMMSS format).

## Common Development Tasks

### Adding a New Stock to Default List
Edit the `TICKERS` list in src/app.py (lines 72-78). Use Bloomberg ticker format.

### Adding a New Index to Scanner
Edit the `INDICES` dictionary in src/relative_pe_scanner.py (lines 9-46). Organized by category: Developed Markets, Emerging Markets, US Sectors.

### Modifying EPS Projection Logic
The projection methods are in src/stock_analysis.py:
- `calculate_eps_growth_rate()` - Method 1 calculation (line 263)
- `calculate_eps_projections_all_methods()` - All three methods (line 309)
- `project_forward_eps()` - Helper for applying growth rates (line 294)

### Testing Bloomberg Field Availability
Use test files in tests/:
- `test_bloomberg_fields.py` - Test if specific fields return data
- `test_pe_availability.py` - Test P/E data for specific tickers
- `test_forward_pe_fields.py` - Compare different forward P/E field options

### Debugging API Responses
1. Run the server with `start_server.bat`
2. Make a request through the frontend or via curl
3. Check `data/flask_response_test.json` for the exact JSON response
4. Server console shows detailed print statements for debugging

## Technical Considerations

### Bloomberg Session Management
- Each API call creates a new Bloomberg session
- Sessions are properly closed in finally blocks
- Timeout set to 500ms for event polling
- Always check if Bloomberg Terminal is running before starting server

### Error Handling
- Bloomberg connection failures return descriptive errors
- Missing data fields handled gracefully with None values
- Ticker conversion failures fall back to treating as US stock
- CSV parsing errors caught and returned as JSON error responses

### Data Quality
- P/E values filtered to only include positive values
- EPS values can be negative (for loss-making companies)
- Median growth rates used instead of mean for robustness against outliers
- Minimum 12 months of data required for relative P/E calculations

### Performance Notes
- Historical data requests for 5 years take 10-30 seconds per ticker
- Scanner processes 30+ indices in ~2-3 minutes
- Data is fetched synchronously (no caching between requests)
- Consider the Bloomberg API rate limits for high-frequency usage
