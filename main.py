"""
End-to-end runner:
- Scrape Alibaba & MrBilit
- Save CSVs

Author: Mahyar Maleki
"""

import argparse
from scrapers.alibaba_scraper import scrape_alibaba
from scrapers.mrbilit_scraper import scrape_mrbilit


def parse_args():
    p = argparse.ArgumentParser(description="Compare flight prices between Alibaba and MrBilit.")
    p.add_argument("--origin", default="تهران", help="Origin city (Farsi is fine).")
    p.add_argument("--destination", default="برلین", help="Destination city (Farsi is fine).")
    p.add_argument("--headless", action="store_true", help="Run Chrome in headless mode.")
    return p.parse_args()


def main():
    args = parse_args()

    df_alibaba = scrape_alibaba(origin=args.origin, destination=args.destination, headless=args.headless)
    df_alibaba.to_csv("alibaba_flights.csv", index=False)
    print("Alibaba flights saved.")

    df_mrbilit = scrape_mrbilit(origin=args.origin, destination=args.destination, headless=args.headless)
    df_mrbilit.to_csv("mrbilit_flights.csv", index=False)
    print("MrBilit flights saved.")

if __name__ == "__main__":
    main()
