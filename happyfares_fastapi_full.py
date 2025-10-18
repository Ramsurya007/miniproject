from fastapi import FastAPI, Query, HTTPException
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from datetime import datetime, timezone
import json
import time
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="HappyFares Flight Search API")

# --- Helper: parse duration strings like '2h 30m' or '150m' ---
def parse_duration(dur_str):
    """Parse duration string and return total minutes"""
    if not dur_str:
        return None
    dur_str = dur_str.lower().strip()
    hours, minutes = 0, 0
    try:
        if 'h' in dur_str:
            parts = dur_str.split('h')
            hours = int(parts[0].strip())
            if len(parts) > 1 and 'm' in parts[1]:
                minutes = int(parts[1].split('m')[0].strip())
        elif 'm' in dur_str:
            minutes = int(dur_str.replace('m','').strip())
    except Exception as e:
        logger.warning(f"Failed to parse duration '{dur_str}': {e}")
        return None
    return hours * 60 + minutes

# --- Main scraping function ---
def scrape_flights(origin: str, destination: str, journey_date: str, headless: bool = True):
    """
    Scrape flight data from happyfares.in
    
    Args:
        origin: Origin city name
        destination: Destination city name
        journey_date: Journey date in YYYY-MM-DD format
        headless: Run browser in headless mode (default: True)
    
    Returns:
        List of flight dictionaries
    """
    results = []
    search_time = datetime.now(timezone.utc).isoformat()
    
    logger.info(f"Starting flight search: {origin} -> {destination} on {journey_date}")

    try:
        with sync_playwright() as p:
            # Launch browser with proper settings
            browser = p.chromium.launch(
                headless=headless,
                slow_mo=50,
                args=['--disable-blink-features=AutomationControlled']
            )
            
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
            )
            
            page = context.new_page()
            
            try:
                # Navigate to the website
                logger.info("Navigating to happyfares.in...")
                page.goto("https://www.happyfares.in", wait_until="domcontentloaded", timeout=60000)
                
                # Wait for page to be ready
                page.wait_for_load_state("networkidle", timeout=30000)
                time.sleep(2)  # Additional wait for dynamic content
                
                # Take screenshot for debugging
                page.screenshot(path="happyfares_initial.png")
                logger.info("Initial page loaded, screenshot saved")
                
                # Try multiple possible selectors for the "From" field
                from_selectors = [
                    'input[placeholder="From"]',
                    'input[name="from"]',
                    'input[id*="from"]',
                    'input[class*="from"]',
                    '#fromCity',
                    '.from-input'
                ]
                
                from_input = None
                for selector in from_selectors:
                    try:
                        from_input = page.locator(selector).first
                        if from_input.count() > 0:
                            logger.info(f"Found 'From' field using selector: {selector}")
                            break
                    except:
                        continue
                
                if not from_input or from_input.count() == 0:
                    # If no input found, print page content for debugging
                    content = page.content()
                    with open("happyfares_page_content.html", "w", encoding="utf-8") as f:
                        f.write(content)
                    raise Exception("Could not find 'From' input field. Page content saved to happyfares_page_content.html")
                
                # Fill 'From' field
                logger.info(f"Filling 'From' field with: {origin}")
                from_input.click()
                from_input.fill(origin)
                page.keyboard.press("ArrowDown")
                time.sleep(1)
                page.keyboard.press("Enter")
                time.sleep(1)
                
                # Try multiple possible selectors for the "To" field
                to_selectors = [
                    'input[placeholder="To"]',
                    'input[name="to"]',
                    'input[id*="to"]',
                    'input[class*="to"]',
                    '#toCity',
                    '.to-input'
                ]
                
                to_input = None
                for selector in to_selectors:
                    try:
                        to_input = page.locator(selector).first
                        if to_input.count() > 0:
                            logger.info(f"Found 'To' field using selector: {selector}")
                            break
                    except:
                        continue
                
                if not to_input or to_input.count() == 0:
                    raise Exception("Could not find 'To' input field")
                
                # Fill 'To' field
                logger.info(f"Filling 'To' field with: {destination}")
                to_input.click()
                to_input.fill(destination)
                page.keyboard.press("ArrowDown")
                time.sleep(1)
                page.keyboard.press("Enter")
                time.sleep(1)
                
                # Set journey date - try multiple approaches
                date_selectors = [
                    'input[name="journey_date"]',
                    'input[id*="date"]',
                    'input[type="date"]',
                    '.date-input'
                ]
                
                date_set = False
                for selector in date_selectors:
                    try:
                        date_input = page.locator(selector).first
                        if date_input.count() > 0:
                            logger.info(f"Found date field using selector: {selector}")
                            date_input.click()
                            date_input.fill(journey_date)
                            date_set = True
                            break
                    except:
                        continue
                
                if not date_set:
                    logger.warning("Could not set date using standard selectors, trying JavaScript")
                    page.evaluate(f'''
                        const dateInput = document.querySelector("input[name='journey_date']") || 
                                        document.querySelector("input[type='date']");
                        if (dateInput) {{
                            dateInput.value = "{journey_date}";
                            dateInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                        }}
                    ''')
                
                time.sleep(1)
                page.screenshot(path="happyfares_before_search.png")
                
                # Click search button
                search_selectors = [
                    'button[type="submit"]',
                    'button:has-text("Search")',
                    '.search-button',
                    '#searchBtn'
                ]
                
                for selector in search_selectors:
                    try:
                        search_btn = page.locator(selector).first
                        if search_btn.count() > 0:
                            logger.info(f"Found search button using selector: {selector}")
                            search_btn.click()
                            break
                    except:
                        continue
                
                # Wait for results to load
                logger.info("Waiting for flight results...")
                result_selectors = [
                    '.flight-result-item',
                    '.flight-card',
                    '.flight-row',
                    '[class*="flight"]'
                ]
                
                results_loaded = False
                for selector in result_selectors:
                    try:
                        page.wait_for_selector(selector, state="visible", timeout=30000)
                        logger.info(f"Found flight results using selector: {selector}")
                        results_loaded = True
                        result_selector = selector
                        break
                    except PlaywrightTimeoutError:
                        continue
                
                if not results_loaded:
                    page.screenshot(path="happyfares_no_results.png")
                    logger.warning("No flight results found within timeout period")
                    browser.close()
                    return []
                
                time.sleep(2)  # Wait for all results to load
                page.screenshot(path="happyfares_results.png")
                
                # Scrape flight data
                flight_elements = page.locator(result_selector).all()
                logger.info(f"Found {len(flight_elements)} flight elements")
                
                for idx, flight in enumerate(flight_elements):
                    try:
                        # Try to extract data with multiple possible selectors
                        def safe_extract(selectors_list):
                            for sel in selectors_list:
                                try:
                                    elem = flight.locator(sel).first
                                    if elem.count() > 0:
                                        return elem.inner_text().strip()
                                except:
                                    continue
                            return "N/A"
                        
                        airline = safe_extract(['.airline-name', '.airline', '[class*="airline"]'])
                        flight_number = safe_extract(['.flight-number', '.flight-no', '[class*="flight-number"]'])
                        departure = safe_extract(['.departure-time', '.departure', '[class*="departure"]'])
                        arrival = safe_extract(['.arrival-time', '.arrival', '[class*="arrival"]'])
                        price = safe_extract(['.price', '.fare', '[class*="price"]'])
                        duration_text = safe_extract(['.duration', '[class*="duration"]'])
                        
                        duration = parse_duration(duration_text) if duration_text != "N/A" else None
                        
                        flight_data = {
                            "airline": airline,
                            "flight_number": flight_number,
                            "departure": departure,
                            "arrival": arrival,
                            "price": price,
                            "duration_minutes": duration,
                            "origin": origin,
                            "destination": destination,
                            "journey_date": journey_date,
                            "search_datetime": search_time
                        }
                        
                        results.append(flight_data)
                        logger.info(f"Extracted flight {idx + 1}: {airline} {flight_number}")
                        
                    except Exception as e:
                        logger.error(f"Error extracting flight {idx + 1}: {e}")
                        continue
                
            except Exception as e:
                logger.error(f"Error during scraping: {e}")
                try:
                    page.screenshot(path="happyfares_error.png")
                except:
                    pass
                raise
            
            finally:
                browser.close()
        
        # Save results to JSON
        if results:
            output_file = f"happyfares_results_{origin}_{destination}_{journey_date}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
            logger.info(f"Results saved to {output_file}")
        
        logger.info(f"Total flights extracted: {len(results)}")
        return results
        
    except Exception as e:
        logger.error(f"Fatal error in scrape_flights: {e}")
        raise

# --- FastAPI endpoints ---
@app.get("/")
def read_root():
    """API root endpoint"""
    return {
        "message": "HappyFares Flight Search API",
        "endpoints": {
            "/flight-search": "Search for flights",
            "/docs": "API documentation"
        }
    }

@app.get("/flight-search")
def flight_search(
    origin: str = Query(..., description="Origin city (e.g., Mumbai, Delhi)"),
    destination: str = Query(..., description="Destination city (e.g., Chennai, Bangalore)"),
    journey_date: str = Query(..., description="Journey date in YYYY-MM-DD format"),
    headless: bool = Query(True, description="Run browser in headless mode")
):
    """
    Search for flights from origin to destination on the specified date.
    
    Returns:
        JSON with total flights count and flight details
    """
    try:
        # Validate date format
        try:
            datetime.strptime(journey_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid date format. Use YYYY-MM-DD"
            )
        
        flights = scrape_flights(origin, destination, journey_date, headless)
        
        return {
            "success": True,
            "total_flights": len(flights),
            "origin": origin,
            "destination": destination,
            "journey_date": journey_date,
            "flights": flights
        }
        
    except Exception as e:
        logger.error(f"Error in flight_search endpoint: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to scrape flights: {str(e)}"
        )

# --- Run standalone for testing ---
if __name__ == "__main__":
    import sys
    
    # Example usage
    origin = "Mumbai"
    destination = "Chennai"
    journey_date = "2025-10-19"
    
    # Allow command line arguments
    if len(sys.argv) >= 4:
        origin = sys.argv[1]
        destination = sys.argv[2]
        journey_date = sys.argv[3]
    
    print(f"\n{'='*60}")
    print(f"HappyFares Flight Search")
    print(f"{'='*60}")
    print(f"Origin: {origin}")
    print(f"Destination: {destination}")
    print(f"Date: {journey_date}")
    print(f"{'='*60}\n")
    
    try:
        results = scrape_flights(origin, destination, journey_date, headless=False)
        
        print(f"\n{'='*60}")
        print(f"RESULTS: Found {len(results)} flights")
        print(f"{'='*60}\n")
        
        for i, flight in enumerate(results, 1):
            print(f"{i}. {flight['airline']} {flight['flight_number']}")
            print(f"   Departure: {flight['departure']} | Arrival: {flight['arrival']}")
            print(f"   Duration: {flight['duration_minutes']} mins | Price: {flight['price']}")
            print()
            
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)
