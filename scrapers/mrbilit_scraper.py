"""
MrBilit flight scraper.

Notes:
- Selectors are brittle because MrBilit uses dynamic markup. If something breaks,
  update the CSS selectors below.
- The date picker selector currently clicks a visible date cell; adjust the
  `select_date()` function for a specific date if needed.

Usage (as a module):
    from scrapers.mrbilit_scraper import scrape_mrbilit
    df = scrape_mrbilit(origin="تهران", destination="برلین")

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


# --------------------------- Configurable Selectors ---------------------------

URL = "https://mrbilit.com/plane-ticket"

SELECTORS = {
    "foreign_tab": "#search-flight > div.form-header > div:nth-child(1) > a:nth-child(2) > span",
    "one_way": "#search-flight > div.form-header > div.mr-radio-button-root.row.desktop-only > label.mr-checkbox-container.radio.large.bold-label.mr-checkbox.active > span",
    "origin_input": "#search-flight > div.inputs-container > div.location-picker-container > div.origin-picker-container > div > div > div.mr-inputs-container.dense.select-input > div > label > input",
    "origin_choice": "#search-flight > div.inputs-container > div.location-picker-container > div.origin-picker-container > div > div > div.dropdown-container > div > div > div.select-item-container.with-sub-label.focused",
    "dest_input": "#search-flight > div.inputs-container > div.location-picker-container > div.have-origin.destination-picker-container > div > div > div.mr-inputs-container.dense.select-input > div > label > input",
    "dest_choice": "#search-flight > div.inputs-container > div.location-picker-container > div.have-origin.destination-picker-container > div > div > div.dropdown-container > div > div > div.select-item-container.with-sub-label.focused",
    "date_input": "#search-flight > div.inputs-container > div.have-pax-picker.date-picker-container > div > div.joined.datepicker-inputs-container > div.mr-inputs-container.flat-left.dense.datepicker-input.start > div > label > input",
    "date_cell_any": "#search-flight > div.inputs-container > div.have-pax-picker.date-picker-container > div > div.datepicker-modal-container div.month-days-container div:not(.disabled)",  # permissive
    "search_btn": "#search-flight > div.inputs-container > div.submit-container",

    "loading": "#__nuxt > div > div.view-page-wrapper > div.list-loading-container",
    "cards": "#__nuxt > div > div.view-page-wrapper > div.view-panel-container > div.view-body > section > div.card-section-container > div",

    "dep": "div > div > section.info-section > div.segment-view-container > section > div:nth-child(1) > div.time > div > span",
    "arr": "div > div > section.info-section > div.segment-view-container > section > div:nth-child(3) > div.time > div > span",
    "price": "div > div > section.reserve-section > div.pricing-container > div > p.font-configs.display4.m-x-large.reset.price",
    "duration": "div > div > section.info-section > div.segment-view-container > section > div.route-view-container > div.duration",
    "details_btn": "div > div > section.info-section > div.details-container > div.mr-dropdown-container.details-button > button",
    "details_btn_close": "div > div.trip-card-container > section.info-section > div.details-container > div.mr-dropdown-container.active.details-button > button",

    "airline_1": "#package-info > div > div > div:nth-child(1) > div.info-section > div.trip-info > p:nth-child(2)",
    "airline_2": "#package-info > div > div > div:nth-child(3) > div.info-section > div.trip-info > p:nth-child(2)",
    "airline_3": "#package-info > div > div > div:nth-child(5) > div.info-section > div.trip-info > p:nth-child(2)",
}

AIRLINE_MAP_FA_TO_EN = {
    "Vueling Airlines": "Vueling",
    "فلای سااکس": "FlySax",
    "فلای دوبی\u200c": "Flydubai",
    "کندر فلوگدینست": "Flugdienst",
    "ایژین": "Aegean",
    "اي جت": "AJET",
    "KLM": "KLM",
    "لوط پولیش": "LOT Polish",
    "قطر ایرویز": "Qatar",
    "آذربایجان": "AZAL",
    "سکندینوین": "SAS",
    "پگاسوس": "Pegasus",
    "ترکیش": "Turkish",
    "لوفتهانزا": "Lufthansa",
    "امارات": "Emirates",
}


# ------------------------------ Helper Functions -----------------------------

def _init_driver(headless: bool = False) -> webdriver.Chrome:
    opts = Options()
    if headless:
        opts.add_argument("--headless")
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

def scrape_mrbilit(origin: str, destination: str, headless: bool = False) -> pd.DataFrame:
    driver = _init_driver(headless=headless)
    wait = WebDriverWait(driver, 10)
    long_wait = WebDriverWait(driver, 60)

    try:
        driver.get(URL)
        driver.maximize_window()

        _safe_click(wait, SELECTORS["foreign_tab"])
        _safe_click(wait, SELECTORS["one_way"])

        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["origin_input"]))).send_keys(origin)
        _safe_click(wait, SELECTORS["origin_choice"])

        wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, SELECTORS["dest_input"]))).send_keys(destination)
        _safe_click(wait, SELECTORS["dest_choice"])

        # Date
        _safe_click(wait, SELECTORS["date_input"])
        _select_any_date(wait)

        # Search
        _safe_click(wait, SELECTORS["search_btn"])

        # loading mask visible, then disappears
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["loading"])))
        long_wait.until(EC.invisibility_of_element((By.CSS_SELECTOR, SELECTORS["loading"])))

        # Scroll to load all cards
        _scroll_all(driver)

        cards = driver.find_elements(By.CSS_SELECTOR, SELECTORS["cards"])
        # Remove last two non-flight elements if present
        if len(cards) >= 2:
            cards = cards[:-2]

        dep, arr, price, dur = [], [], [], []
        a1, a2, a3 = [], [], []

        for card in tqdm(cards):
            dep.append(card.find_element(By.CSS_SELECTOR, SELECTORS["dep"]).text)
            arr.append(card.find_element(By.CSS_SELECTOR, SELECTORS["arr"]).text)
            price.append(card.find_element(By.CSS_SELECTOR, SELECTORS["price"]).text)
            dur.append(card.find_element(By.CSS_SELECTOR, SELECTORS["duration"]).text)

            # Click to see more details
            driver.execute_script("arguments[0].scrollIntoView({behavior: 'auto', block: 'center'});", card)
            time.sleep(0.5)
            card.find_element(By.CSS_SELECTOR, SELECTORS["details_btn"]).click()
            time.sleep(0.5)

            a1_text = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["airline_1"]))).text
            a1.append(a1_text)

            # Optional legs
            if card.find_elements(By.CSS_SELECTOR, SELECTORS["airline_2"]):
                a2.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["airline_2"]))).text)
            else:
                a2.append(np.nan)

            if card.find_elements(By.CSS_SELECTOR, SELECTORS["airline_3"]):
                a3.append(wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, SELECTORS["airline_3"]))).text)
            else:
                a3.append(np.nan)

            card.find_element(By.CSS_SELECTOR, SELECTORS["details_btn_close"]).click()
            time.sleep(0.5)

        # Build DF
        df = pd.DataFrame({
            "Departure_time": dep,
            "Arrival_time": arr,
            "Duration": dur,
            "MrBilit_price": pd.Series(price).astype(str).str.replace(",", "", regex=False),
        })

        # Airlines (remove digits and parentheses; map FA->EN)
        tuples = list(zip(a1, a2, a3))
        def clean_airline(item: str) -> str:
            if pd.isna(item) or item is None:
                return ""
            # remove digits and parenthetical codes
            parts = [w for w in str(item).split() if not w.isdigit() and "(" not in w and ")" not in w]
            label = " ".join(parts).strip()
            return AIRLINE_MAP_FA_TO_EN.get(label, label)

        airlines = []
        for t in tuples:
            cleaned = [clean_airline(x) for x in t if (x and str(x) != "nan")]
            airlines.append(", ".join([s for s in cleaned if s]))

        df["Airlines"] = airlines

        # Flight numbers: digits only
        df["Flight_numbers"] = [", ".join(re.findall(r"[0-9]+", str(t))) for t in tuples]

        # Normalize & dedupe
        df["MrBilit_price"] = pd.to_numeric(df["MrBilit_price"], errors="coerce")
        df["Departure_time"] = df["Departure_time"].apply(lambda x: "".join(re.findall(r"([A-z]+|[0-9:]+)", str(x))[:1]))
        df["Arrival_time"] = df["Arrival_time"].apply(lambda x: "".join(re.findall(r"([A-z]+|[0-9:]+)", str(x))[:1]))
        df["Duration"] = df["Duration"].apply(lambda x: ":".join(re.findall(r"[0-9]+", str(x))))

        df = df.sort_values("MrBilit_price").drop_duplicates("Flight_numbers", keep="first").reset_index(drop=True)
        return df

    finally:
        driver.quit()
