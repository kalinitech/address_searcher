# Address Searcher - Zillow Scraper

## Overview
Automated web scraper for extracting property addresses from Zillow.com using Selenium with headless Chrome browser.

## Files
- `zillow_scraper.py` - Main scraper script for Zillow address extraction

## Purpose
Extracts residential property addresses and related information from Zillow by automating browser interactions and parsing HTML content.

## Technology Stack
- **Selenium**: Headless Chrome for interactive web scraping
- **Python 3**: Core language
- **BeautifulSoup** (implied): HTML parsing

## Key Features
- Headless Chrome automation (no GUI)
- Realistic User-Agent headers to avoid blocking
- Page load timeouts for reliability
- Address parsing into components (street, city, state, zipcode)
- CSV output with progress tracking

## Usage
```bash
python zillow_scraper.py
```

## Requirements
```
selenium
beautifulsoup4
```

## Output
Results saved to `results.csv` with columns: address_line_1, city, state, zipcode

## Notes
- Uses headless Chrome for efficient resource usage
- Includes anti-detection mechanisms (disables automation features)
- Implements request delays to avoid rate limiting
