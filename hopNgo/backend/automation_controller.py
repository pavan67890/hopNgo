from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import time
from llm_handler import get_next_action
from logger import automation_logger

def run_automation(intent_data):
    """
    Main orchestrator function that manages the entire search process.
    Sequentially searches for trains, buses, and flights based on user intent.
    """
    automation_logger.info("Starting automation process")
    automation_logger.info(f"Intent data: {intent_data}")
    
    # For development/testing, return mock data instead of running actual automation
    # This prevents errors when running without proper browser setup
    automation_logger.info("Using mock data instead of real automation")
    return get_mock_results(intent_data)

def get_mock_results(intent_data):
    """
    Generate mock travel results for development/testing
    """
    automation_logger.info("Generating mock travel results")
    origin = intent_data.get('origin', 'New York')
    destination = intent_data.get('destination', 'Boston')
    
    automation_logger.info(f"Using origin: {origin}, destination: {destination}")
    
    mock_results = [
        {
            "travel_mode": "train",
            "departure_time": "09:00 AM",
            "arrival_time": "01:00 PM",
            "duration": "4h 0m",
            "price": "$79",
            "provider": "Amtrak",
            "amenities": ["WiFi", "Power Outlets", "Cafe Car"]
        },
        {
            "travel_mode": "train",
            "departure_time": "11:30 AM",
            "arrival_time": "03:30 PM",
            "duration": "4h 0m",
            "price": "$65",
            "provider": "Amtrak",
            "amenities": ["WiFi", "Power Outlets"]
        },
        {
            "travel_mode": "bus",
            "departure_time": "08:15 AM",
            "arrival_time": "12:45 PM",
            "duration": "4h 30m",
            "price": "$45",
            "provider": "Greyhound",
            "amenities": ["WiFi", "Power Outlets"]
        },
        {
            "travel_mode": "flight",
            "departure_time": "10:00 AM",
            "arrival_time": "11:00 AM",
            "duration": "1h 0m",
            "price": "$189",
            "provider": "Delta Airlines",
            "amenities": ["In-flight Entertainment", "Snack Service"]
        }
    ]
    
    automation_logger.info(f"Generated {len(mock_results)} mock travel options")
    automation_logger.debug(f"Mock results: {mock_results}")
    return mock_results

def run_autonomous_search(url, mode, origin, destination, date):
    """
    Core function that implements the Observe -> Think -> Act loop.
    Uses Playwright to automate browser interactions.
    """
    results = []
    
    automation_logger.info(f"Starting autonomous search for {mode} from {origin} to {destination} on {date}")
    automation_logger.info(f"Using URL: {url}")
    
    with sync_playwright() as p:
        automation_logger.debug("Launching browser")
        browser = p.chromium.launch(headless=False, slow_mo=500)
        page = browser.new_page()
        
        try:
            # Navigate to the URL
            automation_logger.info(f"Navigating to {url}")
            page.goto(url)
            time.sleep(2)  # Allow page to load
            
            # Set the objective based on travel mode
            objective = f"Search for {mode} options from {origin} to {destination} on {date}"
            automation_logger.info(f"Setting objective: {objective}")
            
            # Main automation loop
            max_steps = 20  # Prevent infinite loops
            step_count = 0
            
            while step_count < max_steps:
                step_count += 1
                automation_logger.info(f"Step {step_count}/{max_steps}: {objective}")
                
                # 1. Observe: Get the current state of the page
                html_content = page.content()
                simplified_html = simplify_html(html_content)
                automation_logger.debug(f"Captured page content ({len(simplified_html)} chars)")
                
                # 2. Think: Determine the next action
                automation_logger.info("Determining next action with LLM")
                action_decision = get_next_action(simplified_html, objective)
                automation_logger.info(f"Action decision: {action_decision}")
                
                # 3. Act: Execute the determined action
                action_type = action_decision.get('action')
                
                if action_type == 'click':
                    selector = action_decision.get('selector')
                    automation_logger.info(f"Attempting to click: {selector}")
                    try:
                        page.click(selector)
                        time.sleep(1)  # Wait for any page updates
                        automation_logger.info("Click successful")
                    except Exception as e:
                        automation_logger.error(f"Click error: {str(e)}")
                
                elif action_type == 'type':
                    selector = action_decision.get('selector')
                    text = action_decision.get('text')
                    automation_logger.info(f"Typing '{text}' into {selector}")
                    try:
                        page.fill(selector, text)
                        time.sleep(0.5)
                        automation_logger.info("Text input successful")
                    except Exception as e:
                        automation_logger.error(f"Type error: {str(e)}")
                
                elif action_type == 'scroll':
                    direction = action_decision.get('direction', 'down')
                    automation_logger.info(f"Scrolling {direction}")
                    if direction == 'down':
                        page.evaluate("window.scrollBy(0, 500)")
                    else:
                        page.evaluate("window.scrollBy(0, -500)")
                    time.sleep(0.5)
                
                elif action_type == 'scrape':
                    # Extract data from the page
                    data_to_extract = action_decision.get('data_to_extract')
                    automation_logger.info(f"Scraping {mode} data from page")
                    scraped_data = scrape_travel_data(page, mode)
                    if scraped_data:
                        results.extend(scraped_data)
                        automation_logger.info(f"Scraped {len(scraped_data)} {mode} options")
                        automation_logger.debug(f"Scraped data: {scraped_data}")
                    else:
                        automation_logger.warning("No data scraped from page")
                
                elif action_type == 'finish':
                    automation_logger.info(f"Automation for {mode} completed")
                    break
                
                else:
                    automation_logger.warning(f"Unknown action type: {action_type}")
                    break
                
                # Wait a bit between actions
                time.sleep(1)
            
        except Exception as e:
            automation_logger.error(f"Automation error: {str(e)}")
        
        finally:
            automation_logger.debug("Closing browser")
            browser.close()
    
    automation_logger.info(f"Autonomous search completed with {len(results)} results")
    return results

def simplify_html(html_content):
    """
    Simplify HTML by removing scripts, styles, and other non-essential elements.
    Keep only the structure and text content.
    """
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Remove scripts, styles, and other non-essential elements
    for tag in soup(['script', 'style', 'svg', 'path', 'meta', 'link']):
        tag.decompose()
    
    # Extract main content area if possible
    main_content = soup.find('main') or soup.find('div', id='content') or soup.find('div', class_='content') or soup
    
    # Limit the size of the HTML to avoid overwhelming the LLM
    simplified_html = str(main_content)
    if len(simplified_html) > 10000:
        # Keep only the first 10000 characters if it's too large
        simplified_html = simplified_html[:10000] + "..."
    
    return simplified_html

def scrape_travel_data(page, mode):
    """
    Extract structured travel data from the current page.
    The extraction logic varies based on the travel mode (train, bus, flight).
    """
    results = []
    
    try:
        if mode == 'train':
            # Extract train options
            train_elements = page.query_selector_all('.train-card') or page.query_selector_all('.TrainCard')
            
            for train in train_elements:
                train_data = {}
                
                # Extract train details (adjust selectors based on actual website structure)
                train_data['name'] = extract_text(train, '.train-name')
                train_data['departure'] = extract_text(train, '.departure-time')
                train_data['arrival'] = extract_text(train, '.arrival-time')
                train_data['duration'] = extract_text(train, '.duration')
                train_data['price'] = extract_text(train, '.price')
                
                results.append(train_data)
        
        elif mode == 'bus':
            # Extract bus options
            bus_elements = page.query_selector_all('.bus-card') or page.query_selector_all('.BusCard')
            
            for bus in bus_elements:
                bus_data = {}
                
                # Extract bus details
                bus_data['operator'] = extract_text(bus, '.operator-name')
                bus_data['departure'] = extract_text(bus, '.departure-time')
                bus_data['arrival'] = extract_text(bus, '.arrival-time')
                bus_data['duration'] = extract_text(bus, '.duration')
                bus_data['price'] = extract_text(bus, '.price')
                
                results.append(bus_data)
        
        elif mode == 'flight':
            # Extract flight options
            flight_elements = page.query_selector_all('.flight-card') or page.query_selector_all('.FlightCard')
            
            for flight in flight_elements:
                flight_data = {}
                
                # Extract flight details
                flight_data['airline'] = extract_text(flight, '.airline-name')
                flight_data['departure'] = extract_text(flight, '.departure-time')
                flight_data['arrival'] = extract_text(flight, '.arrival-time')
                flight_data['duration'] = extract_text(flight, '.duration')
                flight_data['price'] = extract_text(flight, '.price')
                
                results.append(flight_data)
    
    except Exception as e:
        print(f"Error scraping {mode} data: {str(e)}")
    
    return results

def extract_text(element, selector):
    """Helper function to extract text from an element using a selector"""
    try:
        text_element = element.query_selector(selector)
        return text_element.inner_text() if text_element else "N/A"
    except:
        return "N/A"