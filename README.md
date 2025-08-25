# Flight Price Comparison — Alibaba vs. MrBilit

This project scrapes flight ticket information from **[Alibaba](https://www.alibaba.ir/)** and **[MrBilit](https://www.mrbilit.com/)**, compares the prices of matching flights, and visualizes the results.

> ⚠️ **Disclaimer**: Scraping may violate site Terms of Service and/or trigger anti-bot protections. Use responsibly, respect robots/terms, and only for personal/educational purposes.

## Features

- **Web scraping** with Selenium for both Alibaba & MrBilit.
- **Data cleaning & preprocessing** using Pandas & Regex.
- **Flight matching** based on flight numbers.
- **Visualizations**:
  - Price comparison per flight.
  - Average ticket price by departure hour.

## Project Structure

````
flight-price-comparator/
│
├── scrapers/
│ ├── alibaba_scraper.py # Scrapes Alibaba flights
│ ├── mrbilit_scraper.py # Scrapes MrBilit flights
|
├── notebooks/
│ ├── compare_and_visualize.ipynb # Notebook to compare and plot prices
│
├── alibaba_data.csv # Scraped Alibaba flight data
├── mrbilit_data.csv # Scraped MrBilit flight data
└── README.md
````

## Prerequisites

- Python 3.10+
- Google Chrome (or Chromium) installed
- `chromedriver` available in your `PATH` and compatible with your Chrome version  
  (You can also use a manager if you prefer, but this repo assumes `chromedriver` is in PATH.)

## Usage

Run the full pipeline:
```bash
python main.py --origin "تهران" --destination "برلین" --headless
```
- Omit `--headless` if you prefer to see the browser UI.

This will produce:

- alibaba_flights.csv
- mrbilit_flights.csv

## Compare and Visualize

Open the Jupyter Notebook:
```bash
jupyter notebook compare_and_visualize.ipynb
```
The notebook will:

- Load pre-scraped CSV files
- Find matching flights by flight number
- Create:
    - A line plot comparing prices per flight
    - A bar chart showing average prices by departure hour

## Notes & Tips

- Date selection: The scrapers currently select an available date from the visible calendar. If you need a specific date, adjust the date-picker selectors and logic in each scraper.
- Fragile selectors: Both sites use dynamic front-ends. If something breaks, update CSS selectors in SELECTORS dicts.
- Headless mode: Use --headless for CI or servers.
- Anti-bot: Add randomized sleeps or proxy/rotations if you face rate limits.

