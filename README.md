# HappyFares Flight Scraper

A robust FastAPI-based web scraper for extracting flight data from happyfares.in using Playwright.

## Features

- ✅ **FastAPI REST API** - Easy-to-use HTTP endpoints for flight searches
- ✅ **Robust Scraping** - Multiple fallback selectors and error handling
- ✅ **Debugging Tools** - Automatic screenshots and HTML dumps for troubleshooting
- ✅ **Logging** - Comprehensive logging at each step
- ✅ **Data Persistence** - JSON export of flight results
- ✅ **Headless/Visible Mode** - Run with or without visible browser

## Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### Run Standalone Script

```bash
# Default: Mumbai to Chennai
python happyfares_fastapi_full.py

# Custom route
python happyfares_fastapi_full.py "Delhi" "Bangalore" "2025-10-25"
```

### Run as API Server

```bash
# Start server
uvicorn happyfares_fastapi_full:app --reload --port 8000

# Access API docs
# Open browser to: http://localhost:8000/docs
```

### API Usage Example

```bash
curl "http://localhost:8000/flight-search?origin=Mumbai&destination=Chennai&journey_date=2025-10-19"
```

## Key Improvements

This version fixes common issues from the original script:

1. **Fixed `datetime.utcnow()` deprecation warning**
2. **Multiple fallback selectors** - Won't fail if one selector doesn't work
3. **Better waiting strategies** - Waits for network idle and dynamic content
4. **Debug screenshots** - See what the scraper sees at each step
5. **Comprehensive error handling** - Detailed error messages and logging
6. **Anti-detection measures** - User agent spoofing and automation flag disabled

## Documentation

See [setup_instructions.md](setup_instructions.md) for detailed documentation.

## Troubleshooting

If selectors fail, check the generated debug files:
- `happyfares_initial.png` - Initial page state
- `happyfares_before_search.png` - Before search click
- `happyfares_results.png` - Results page
- `happyfares_page_content.html` - Full HTML for inspection

## License

MIT