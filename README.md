# Stock Screener - Bloomberg P/E Dashboard

A Flask-based web application for analyzing stock P/E ratios and growth metrics using Bloomberg Terminal data.

## Features

1. **Forward P/E Dashboard** - Download and visualize forward P/E data for SaaS companies
2. **Stock Analysis** - Analyze individual stocks with bear/base/bull case targets using EPS growth
3. **Relative P/E Scanner** - Scan indices for low relative P/E vs MSCI World

## Project Structure

```
stock-screener/
├── src/                          # Source code
│   ├── app.py                   # Main Flask application
│   ├── stock_analysis.py        # Stock analysis backend
│   ├── relative_pe_scanner.py   # Relative P/E scanner backend
│   ├── download_forward_pe.py   # Utility for downloading P/E data
│   └── debug_analysis.py        # Debug utilities
├── templates/                    # HTML frontend files
│   ├── forward_pe_dashboard.html
│   ├── stock_analysis.html
│   └── relative_pe_scanner.html
├── tests/                        # Test files
│   ├── test_2330_pe.py
│   ├── test_analysis.py
│   ├── test_bloomberg_fields.py
│   ├── test_forward_pe_fields.py
│   ├── test_historical_eps.py
│   ├── test_index_eps_fields.py
│   ├── test_pe_availability.py
│   └── test_ticker_formats.py
├── scripts/                      # Batch scripts
│   ├── start_server.bat         # Start Flask server with Bloomberg Python
│   ├── restart_server.bat       # Restart Flask server
│   ├── run_debug.bat           # Run debug analysis
│   ├── test_pe_data.bat        # Test P/E data retrieval
│   └── find_python.bat         # Find Python installation
├── data/                         # Data files (CSV, JSON)
│   └── *.csv, *.json
├── docs/                         # Documentation
│   └── ticker_format_examples.txt
└── README.md                     # This file
```

## Requirements

- Python 3.x
- Bloomberg Terminal (must be running)
- Bloomberg Python API (blpapi)
- Flask
- Flask-CORS
- pandas

## Usage

### Starting the Server

Run from the `scripts/` directory:

```bash
cd scripts
start_server.bat
```

This will:
1. Kill any existing Python processes
2. Navigate to the `src/` directory
3. Start the Flask server on http://localhost:5000

### Accessing the Application

- **Forward P/E Dashboard**: http://localhost:5000/
- **Stock Analysis**: http://localhost:5000/analyze
- **Relative P/E Scanner**: http://localhost:5000/scanner

## API Endpoints

- `GET /api/fields` - Get available P/E field options
- `POST /api/download` - Download Bloomberg P/E data
- `GET /api/files` - List available CSV files
- `GET /api/load/<filename>` - Load a specific CSV file
- `GET /api/analyze/<ticker>` - Analyze a stock (supports multiple ticker formats)
- `GET /api/scan` - Scan for indices with low relative P/E

## Ticker Format Support

The application automatically converts various ticker formats to Bloomberg format:

- US stocks: `MSFT` → `MSFT US Equity`
- Taiwan: `2330.TW` → `2330 TT Equity`
- Hong Kong: `0700.HK` → `700 HK Equity`
- And many more (see `docs/ticker_format_examples.txt`)

## Data Storage

- All downloaded CSV files are saved to `data/`
- Debug output is saved to `data/flask_response_test.json`
- Historical data is preserved in the `data/` directory

## Development

### Running Tests

```bash
cd tests
python test_analysis.py
```

### Debugging

```bash
cd scripts
run_debug.bat
```

## Notes

- Ensure Bloomberg Terminal is running before starting the server
- The application uses Bloomberg's BQNT Python environment at `C:\blp\bqnt\bootstrapper\python.exe`
- Data files are automatically created in the `data/` directory
