# HappyFares Flight Scraper Setup Instructions

## Installation

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Playwright Browsers

After installing the Python packages, you need to install the browser binaries:

```bash
playwright install chromium
```

Or install all browsers:

```bash
playwright install
```

## Usage

### Option 1: Run as Standalone Script

```bash
# Basic usage with default values (Mumbai to Chennai)
python happyfares_fastapi_full.py

# With custom parameters
python happyfares_fastapi_full.py "Delhi" "Bangalore" "2025-10-25"
```

### Option 2: Run as FastAPI Server

```bash
# Start the server
uvicorn happyfares_fastapi_full:app --reload --host 0.0.0.0 --port 8000
```

Then access the API:

**API Documentation:** http://localhost:8000/docs

**Example API Call:**
```bash
curl "http://localhost:8000/flight-search?origin=Mumbai&destination=Chennai&journey_date=2025-10-19"
```

Or use your browser:
```
http://localhost:8000/flight-search?origin=Mumbai&destination=Chennai&journey_date=2025-10-19&headless=false
```

## API Endpoints

### GET /
Root endpoint with API information

### GET /flight-search
Search for flights

**Parameters:**
- `origin` (required): Origin city name (e.g., "Mumbai", "Delhi")
- `destination` (required): Destination city name (e.g., "Chennai", "Bangalore")
- `journey_date` (required): Date in YYYY-MM-DD format (e.g., "2025-10-25")
- `headless` (optional): Run browser in headless mode (default: true)

**Response:**
```json
{
  "success": true,
  "total_flights": 5,
  "origin": "Mumbai",
  "destination": "Chennai",
  "journey_date": "2025-10-19",
  "flights": [
    {
      "airline": "Air India",
      "flight_number": "AI123",
      "departure": "10:00",
      "arrival": "12:30",
      "price": "₹5000",
      "duration_minutes": 150,
      "origin": "Mumbai",
      "destination": "Chennai",
      "journey_date": "2025-10-19",
      "search_datetime": "2025-10-18T..."
    }
  ]
}
```

## Improvements Over Original Script

### 1. **Fixed Deprecated datetime.utcnow()**
- Changed from `datetime.utcnow()` to `datetime.now(timezone.utc)`

### 2. **Robust Selector Strategy**
- Multiple fallback selectors for each element
- Automatic detection of correct selectors
- Graceful degradation if elements not found

### 3. **Better Error Handling**
- Try-catch blocks around critical operations
- Detailed logging at each step
- Proper HTTP error responses in API

### 4. **Debugging Features**
- Screenshots saved at different stages:
  - `happyfares_initial.png` - Initial page load
  - `happyfares_before_search.png` - Before clicking search
  - `happyfares_results.png` - After results load
  - `happyfares_error.png` - On error
  - `happyfares_no_results.png` - If no results found
- HTML content saved for analysis if elements not found
- Comprehensive logging

### 5. **Enhanced Browser Settings**
- User agent spoofing to avoid detection
- Proper viewport size
- Anti-automation detection disabled
- Network idle state waiting

### 6. **Better Wait Strategies**
- Wait for network idle after page load
- Multiple timeout settings for different operations
- Strategic time.sleep() calls for dynamic content

### 7. **API Improvements**
- RESTful design with proper status codes
- Input validation
- Structured error messages
- Interactive API documentation via Swagger UI

### 8. **Data Persistence**
- Results saved to JSON with dynamic filenames
- Includes search metadata (timestamp, route, date)

## Troubleshooting

### Issue: "Could not find 'From' input field"
- Check `happyfares_initial.png` and `happyfares_page_content.html` for debugging
- The website structure may have changed
- Try running with `headless=False` to see what's happening

### Issue: Timeout errors
- Increase timeout values in the script
- Check your internet connection
- The website may be slow or blocking automated access

### Issue: No results found
- Check `happyfares_no_results.png` screenshot
- The route may not have flights on that date
- The website may require CAPTCHA solving

### Issue: Browser not found
- Run `playwright install chromium` to install browser binaries
- Make sure Playwright is properly installed

## Notes

- The script uses Chromium browser by default
- Set `headless=False` to see the browser in action (useful for debugging)
- Results are saved to JSON files with format: `happyfares_results_{origin}_{destination}_{date}.json`
- The script may need adjustments if the website structure changes
