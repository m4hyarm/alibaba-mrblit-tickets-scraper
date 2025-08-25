"""
Alibaba flight scraper.

Notes:
- Selectors are brittle because Alibaba uses dynamic markup. If something breaks,
  update the CSS selectors below.
- The date picker selector currently clicks a visible date cell; adjust the
  `select_date()` function for a specific date if needed.

Usage (as a module):
    from scrapers.alibaba_scraper import scrape_alibaba
    df = scrape_alibaba(origin="تهران", destination="برلین")

Author: Mahyar Maleki
"""

import time
import re
import numpy as np
import pandas as pd
from tqdm import tqdm
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver import ActionChains


# --------------------------- Configurable Selectors ---------------------------

URL = "https://www.alibaba.ir"

SELECTORS = {
    "tab_foreign": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.products-box__tabs > ul > li:nth-child(2)",
    "trip_type_toggle": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.items-stretch.justify-start.mb-5 > span:nth-child(1)",
    "one_way_option": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.items-stretch.justify-start.mb-5 > span:nth-child(1) > div > div > ul > li:nth-child(1)",
    "origin_input": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div:nth-child(1) > div > div.a-input-group.is-horizontal.relative.p-0.mb-0 > div.a-input.is-first.is-lg > div.a-input__input > input",
    "origin_dropdown": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div:nth-child(1) > div > div.v-dropdown.pretty-scroll.is-open > div > ul > li.is-focus",
    "dest_input": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div:nth-child(1) > div > div.a-input-group.is-horizontal.relative.p-0.mb-0 > div.a-input.is-last.is-lg > div.a-input__input > input",
    "dest_dropdown": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div:nth-child(1) > div > div.v-dropdown.pretty-scroll.is-open > div > ul > li.is-focus",
    "date_click": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div.relative > div > div.a-input-group.is-horizontal.is-focus.is-focus-0 > div.a-input.is-first.is-focus.is-lg > div",
    "date_cell_any": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div.relative > div > div.v-dropdown.pretty-scroll.is-open.is-align-left span.calendar-cell:not(.is-disabled)",
    "search_btn": "#app > div.bg-white.wrapper > main > div > div.a-container.relative.px-0.pb-8 > div.a-card.products-box > div.tab-view.z-10 > div > div > form > div.flex.w-full.justify-center > div:nth-child(4) > button",

    # Results
    "loading_banner": "#model_container > div.loading-banner-modal.a-modal.is-loading",
    "available_cards": "#app > div.wrapper > main > div > div.layout-sidebar__main > section > div:nth-child(6) > div",

    "dep_time": "div > div.available-card__details.justify-between > div > div > div > div > div.available-legs > div > div.leg__map > div.leg-times.flex.justify-between > div.leg-times__origin > strong",
    "arr_time": "div > div.available-card__details.justify-between > div > div > div > div > div.available-legs > div > div.leg__map > div.leg-times.flex.justify-between > div.leg-times__destination > strong",
    "duration": "div > div.available-card__details.justify-between > div > div > div > div > div.available-legs > div > div.leg__map > div.leg-times.flex.justify-between > span > span.stops__label",
    "price_class": "text-secondary-400",

    # Modal details
    "modal": "#modal_container > div.a-card.is-flat.a-modal.is-detail.modal",
    "modal_close_if_open": "#modal_container > div.a-card.is-flat.a-modal.is-detail.modal > div > div.flex.items-center.px-2.justify-between > button",
    "first_flight_num": "#modal_container > div.a-card.is-flat.a-modal.is-detail.if-detail > div > div > div > div.available-card__details.detail-padding.bg-grays-100.justify-between > div > div > div.-mx-4.mt-1 > div > div > div > div > div:nth-child(1) > div.flex.w-full.mt-4 > div > div.mt-3 > span:nth-child(1) > span",
    "second_flight_num": "#modal_container > div.a-card.is-flat.a-modal.is-detail.if-detail > div > div > div > div.available-card__details.detail-padding.bg-grays-100.justify-between > div > div > div.-mx-4.mt-1 > div > div > div > div > div:nth-child(3) > div.flex.w-full.mt-4 > div > div.mt-3 > span:nth-child(1) > span",
    "third_flight_num": "#modal_container > div.a-card.is-flat.a-modal.is-detail.if-detail > div > div > div > div.available-card__details.detail-padding.bg-grays-100.justify-between > div > div > div.-mx-4.mt-1 > div > div > div > div > div:nth-child(5) > div.flex.w-full.mt-4 > div > div.mt-3 > span:nth-child(1) > span",
    "first_airline": "#modal_container > div.a-card.is-flat.a-modal.is-detail.if-detail > div > div > div > div.available-card__details.detail-padding.bg-grays-100.justify-between > div > div > div.-mx-4.mt-1 > div > div > div > div > div:nth-child(1) > div.leg-head > div > span",
    "second_airline": "#modal_container > div.a-card.is-flat.a-modal.is-detail.if-detail > div > div > div > div.available-card__details.detail-padding.bg-grays-100.justify-between > div > div > div.-mx-4.mt-1 > div > div > div > div > div:nth-child(3) > div.leg-head > div > span",
    "third_airline": "#modal_container > div.a-card.is-flat.a-modal.is-detail.if-detail > div > div > div > div.available-card__details.detail-padding.bg-grays-100.justify-between > div > div > div.-mx-4.mt-1 > div > div > div > div > div:nth-child(5) > div.leg-head > div > span",
}


AIRLINE_NORMALIZE = {
    "Ajet": "AJET",
    "Qatar Airways": "Qatar",
    "Turkish Airlines": "Turkish",
}


# ------------------------------ Helper Functions -----------------------------

def _init_driver(headless: bool = False) -> webdriver.Chrome:
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    service = Service("/usr/local/bin/chromedriver")  # relies on chromedriver in PATH
    return webdriver.Chrome(service=service, options=opts)


def _safe_click(wait: WebDriverWait, selector: str):
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector))).click()


def _scroll_all(driver: webdriver.Chrome, step: int = 50, pause: float = 0.1):
    current, new_height = 0, 1
    while current < new_height:
        time.sleep(pause)
        current += step
        driver.execute_script(f"window.scrollTo(0, {current});")
        new_height = driver.execute_script("return document.body.scrollHeight")
    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(1)


def _select_any_date(wait: WebDriverWait):
    # Click any enabled date cell (you can refine this to click a specific date)
    cells = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, SELECTORS["date_cell_any"])))
    cells[-1].click() # Last available date of the page
    return


# ----------------------------------- Main ------------------------------------

def scrape_alibaba(origin: str, destination: str, headless: bool = False) -> pd.DataFrame:
    driver = _init_driver(headless=headless)
    wait = WebDriverWait(driver, 10)
    long_wait = WebDriverWait(driver, 60)

    try:
        driver.get(URL)
        driver.maximize_window()

        # Switch to foreign flights & one-way
        _safe_click(wait, SELECTORS["tab_foreign"])
        _safe_click(wait, SELECTORS["trip_type_toggle"])
        _safe_click(wait, SELECTORS["one_way_option"])

        # Fill origin/destination
        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["origin_input"]))).send_keys(origin)
        _safe_click(wait, SELECTORS["origin_dropdown"])

        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["dest_input"]))).send_keys(destination)
        _safe_click(wait, SELECTORS["dest_dropdown"])

        # Date
        _safe_click(wait, SELECTORS["date_click"])
        _select_any_date(wait)

        # Search
        _safe_click(wait, SELECTORS["search_btn"])

        # Wait until loading disappears (allow a short fixed delay to start)
        time.sleep(10)
        # Use invisibility_of_element_located
        long_wait.until(EC.invisibility_of_element((By.CSS_SELECTOR, SELECTORS["loading_banner"])))

        # Scroll to load all cards
        _scroll_all(driver)

        flights = driver.find_elements(By.CSS_SELECTOR, SELECTORS["available_cards"])
        # Drop ad card if present at index 2
        if len(flights) > 2:
            del flights[2]

        dep, arr, dur, price = [], [], [], []
        fnum1, fnum2, fnum3 = [], [], []
        air1, air2, air3 = [], [], []

        for card in tqdm(flights):
            time.sleep(1)
            dep.append(card.find_element(By.CSS_SELECTOR, SELECTORS["dep_time"]).text)
            arr.append(card.find_element(By.CSS_SELECTOR, SELECTORS["arr_time"]).text)
            dur.append(card.find_element(By.CSS_SELECTOR, SELECTORS["duration"]).text)
            price.append(card.find_element(By.CLASS_NAME, SELECTORS["price_class"]).text)

            # Open details by clicking the card
            card.click()
            time.sleep(1)

            # If an intermediate modal shows, close it
            modals = driver.find_elements(By.CSS_SELECTOR, SELECTORS["modal"])
            if modals:
                _safe_click(wait, SELECTORS["modal_close_if_open"])
                time.sleep(1)

            fnum1.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["first_flight_num"])) ).text)
            air1.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["first_airline"])) ).text)

            # Optional legs
            if driver.find_elements(By.CSS_SELECTOR, SELECTORS["second_flight_num"]):
                fnum2.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["second_flight_num"])) ).text)
                air2.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["second_airline"])) ).text)
            else:
                fnum2.append(np.nan)
                air2.append(np.nan)

            if driver.find_elements(By.CSS_SELECTOR, SELECTORS["third_flight_num"]):
                fnum3.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["third_flight_num"])) ).text)
                air3.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["third_airline"])) ).text)
            else:
                fnum3.append(np.nan)
                air3.append(np.nan)

            # Dismiss any open overlay by clicking outside
            ActionChains(driver).move_by_offset(0, 0).double_click().perform()

        # Build DF (raw)
        df_raw = pd.DataFrame({
            "Airline_num1": air1,
            "Airline_num2": air2,
            "Airline_num3": air3,
            "Departure": dep,
            "Arrival": arr,
            "Duration": dur,
            "Price": price,
            "Flight_num1": fnum1,
            "Flight_num2": fnum2,
            "Flight_num3": fnum3,
        })

        # Normalize to final schema
        df = pd.DataFrame({
            "Departure_time": df_raw["Departure"].astype(str),
            "Arrival_time": df_raw["Arrival"].astype(str),
            "Duration": df_raw["Duration"].astype(str),
            "Alibaba_price": df_raw["Price"].astype(str).str.replace(",", "", regex=False),
        })

        # Airlines list (normalize names)
        airlines_tuples = list(zip(df_raw["Airline_num1"], df_raw["Airline_num2"], df_raw["Airline_num3"]))
        df["Airlines"] = [
            ", ".join([AIRLINE_NORMALIZE.get(str(a), str(a)) for a in t if pd.notna(a)]) for t in airlines_tuples
        ]

        # Flight numbers list -> digits only combined
        fnums_tuples = list(zip(df_raw["Flight_num1"], df_raw["Flight_num2"], df_raw["Flight_num3"]))
        df["Flight_numbers"] = [", ".join(re.findall(r"[0-9]+", str(t))) for t in fnums_tuples]

        # Sort & dedupe
        df["Alibaba_price"] = pd.to_numeric(df["Alibaba_price"], errors="coerce")
        df = df.sort_values("Alibaba_price").drop_duplicates("Flight_numbers", keep="first").reset_index(drop=True)
        return df

    finally:
        driver.quit()
