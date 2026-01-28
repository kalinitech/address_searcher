#!/usr/bin/env python3
"""
Zillow Address Scraper - Extracts property addresses from Zillow.com
Saves results to CSV file with progress displayed in terminal
"""

import csv
import time
import re
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

def setup_driver():
    """Configure and return headless Chrome driver"""
    print("🔧 Setting up headless browser...")
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
    
    driver = webdriver.Chrome(options=options)
    driver.set_page_load_timeout(30)
    return driver

def parse_address(full_address):
    """Parse full address into components"""
    # Example: "1004 Geraghty Ave, Los Angeles, CA 90063"
    parts = {
        'address_line_1': '',
        'city': '',
        'state': '',
        'zipcode': ''
    }
    
    try:
        # Split by comma
        segments = [s.strip() for s in full_address.split(',')]
        
        if len(segments) >= 3:
            parts['address_line_1'] = segments[0]  # Street address
            parts['city'] = segments[1]  # City
            
            # Last segment should contain state and zip
            last_part = segments[-1].strip()
            state_zip = last_part.split()
            if len(state_zip) >= 2:
                parts['state'] = state_zip[0]  # State abbreviation
                parts['zipcode'] = state_zip[-1]  # ZIP code
        else:
            # Fallback: just use what we have
            parts['address_line_1'] = full_address
    except:
        parts['address_line_1'] = full_address
    
    return parts

def extract_addresses(driver, location, max_pages=10, min_addresses=50):
    """
    Extract addresses from Zillow search results
    
    Args:
        driver: Selenium WebDriver instance
        location: Search location (e.g., "East Los Angeles, CA")
        max_pages: Maximum number of pages to scrape
        min_addresses: Minimum number of addresses to collect
    
    Returns:
        List of dictionaries containing address data
    """
    addresses = []
    seen_addresses = set()
    base_url = f"https://www.zillow.com/homes/{location.replace(' ', '-').replace(',', '')}_rb/"
    
    print(f"🔍 Starting search for: {location}")
    print(f"📄 Target: {min_addresses} addresses (up to {max_pages} pages)\n")
    
    for page in range(1, max_pages + 1):
        if len(addresses) >= min_addresses:
            print(f"\n✅ Target reached! Collected {len(addresses)} addresses")
            break
            
        url = f"{base_url}{page}_p/" if page > 1 else base_url
        
        try:
            print(f"📍 Loading page {page}... ", end='', flush=True)
            driver.get(url)
            time.sleep(5)  # Increased wait time
            
            # Wait for property cards to load with increased timeout
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "article, li[class*='ListItem'], div[data-test='property-card']"))
            )
            print("✓")
            
            # Scroll to load more content
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
            time.sleep(2)
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            # Find property listings - multiple selectors for robustness
            listings = driver.find_elements(By.CSS_SELECTOR, "article, li[class*='ListItem'], div[data-test='property-card'], div[class*='property-card']")
            
            if not listings:
                print(f"⚠️  No listings found on page {page}")
                # Try alternative approach - find links with addresses
                try:
                    address_links = driver.find_elements(By.CSS_SELECTOR, "a[href*='/homedetails/']")
                    for link in address_links:
                        href = link.get_attribute('href')
                        if href and '/homedetails/' in href:
                            # Extract address from URL
                            match = re.search(r'/homedetails/([^/]+)/', href)
                            if match:
                                addr = match.group(1).replace('-', ' ')
                                if addr not in seen_addresses and re.search(r'\d+', addr):
                                    seen_addresses.add(addr)
                                    parsed = parse_address(addr)
                                    parsed['scraped_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                    parsed['page'] = page
                                    addresses.append(parsed)
                                    print(f"   ✓ [{len(addresses)}] {addr}")
                except:
                    pass
                    
                if len(addresses) == 0:
                    break
                else:
                    continue
            
            print(f"   Found {len(listings)} listings on page {page}")
            
            for idx, listing in enumerate(listings, 1):
                if len(addresses) >= min_addresses:
                    break
                    
                try:
                    # Try multiple address selectors
                    address_selectors = [
                        "address",
                        "[data-test='property-card-addr']",
                        "a[data-test='property-card-link']",
                        "div[class*='address']",
                        "span[class*='address']",
                        "[class*='StyledPropertyCardDataArea'] address"
                    ]
                    
                    address_text = None
                    for selector in address_selectors:
                        try:
                            element = listing.find_element(By.CSS_SELECTOR, selector)
                            address_text = element.text.strip()
                            if address_text:
                                break
                        except NoSuchElementException:
                            continue
                    
                    # Also try to get from links
                    if not address_text:
                        try:
                            link = listing.find_element(By.CSS_SELECTOR, "a[href*='/homedetails/']")
                            href = link.get_attribute('href')
                            if href:
                                match = re.search(r'/homedetails/([^/]+)/', href)
                                if match:
                                    address_text = match.group(1).replace('-', ' ').replace('%2C', ',')
                        except:
                            pass
                    
                    if not address_text:
                        continue
                    
                    # Clean and validate address
                    address_text = re.sub(r'\s+', ' ', address_text)
                    
                    # Check if it's a valid US address (contains street number and name)
                    if re.search(r'\d+\s+\w+', address_text) and address_text not in seen_addresses:
                        seen_addresses.add(address_text)
                        
                        # Parse address into components
                        parsed = parse_address(address_text)
                        parsed['scraped_date'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        parsed['page'] = page
                        
                        addresses.append(parsed)
                        print(f"   ✓ [{len(addresses)}] {address_text}")
                
                except Exception as e:
                    continue
            
            print(f"   Progress: {len(addresses)}/{min_addresses} addresses collected")
            print()
            
            # Check if there's a next page
            if len(addresses) < min_addresses:
                try:
                    next_button = driver.find_element(By.CSS_SELECTOR, "a[title='Next page'], button[aria-label='Next page']")
                    if 'disabled' in next_button.get_attribute('class') or not next_button.is_enabled():
                        print("📌 Reached last page")
                        break
                except NoSuchElementException:
                    print("📌 No more pages available")
                    break
            
            time.sleep(3)  # Be respectful to the server
            
        except TimeoutException:
            print(f"⏱️  Timeout on page {page} - continuing with collected data")
            continue
        except Exception as e:
            print(f"❌ Error on page {page}: {str(e)}")
            continue
    
    return addresses

def save_to_csv(addresses, filename):
    """Save addresses to CSV file with parsed components"""
    if not addresses:
        print("\n⚠️  No addresses found to save")
        return
    
    print(f"\n💾 Saving {len(addresses)} addresses to {filename}...")
    
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['address_line_1', 'city', 'state', 'zipcode', 'scraped_date', 'page']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(addresses)
    
    print(f"✅ Successfully saved to {filename}")

def main():
    """Main execution function"""
    print("=" * 60)
    print("        ZILLOW ADDRESS SCRAPER")
    print("=" * 60)
    print()
    
    # Configuration
    LOCATION = "East Los Angeles, CA"  # Change this to your desired location
    MIN_ADDRESSES = 50  # Minimum addresses to collect
    MAX_PAGES = 15  # Number of pages to scrape
    OUTPUT_FILE = f"zillow_addresses_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    driver = None
    
    try:
        driver = setup_driver()
        addresses = extract_addresses(driver, LOCATION, MAX_PAGES, MIN_ADDRESSES)
        save_to_csv(addresses, OUTPUT_FILE)
        
        print("\n" + "=" * 60)
        print(f"📊 SUMMARY")
        print("=" * 60)
        print(f"Total addresses collected: {len(addresses)}")
        print(f"Target: {MIN_ADDRESSES} addresses")
        print(f"Location searched: {LOCATION}")
        print(f"Output file: {OUTPUT_FILE}")
        
        if len(addresses) < MIN_ADDRESSES:
            print(f"\n⚠️  Warning: Only collected {len(addresses)}/{MIN_ADDRESSES} addresses")
            print("   Try increasing MAX_PAGES or checking if the location has enough listings")
        
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Fatal error: {str(e)}")
    
    finally:
        if driver:
            driver.quit()
            print("\n🔒 Browser closed")

if __name__ == "__main__":
    main()