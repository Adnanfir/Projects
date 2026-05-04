import time
import datetime
import os
import requests
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService

# === USER INPUT ===
search_keyword = input("🔎 Enter tender keyword to search (e.g., painting): ").strip().lower()
today = datetime.datetime.now().strftime("%Y-%m-%d")
download_dir = os.path.join(os.getcwd(), "downloads", today)
os.makedirs(download_dir, exist_ok=True)

# === FIREFOX (GeM Portal Scraper with Pagination and Area Filtering) ===
gecko_path = "D:\\PROGRAMMIN\\jkgem\\geckodriver.exe"
firefox_options = FirefoxOptions()
firefox_options.headless = False
firefox_driver = webdriver.Firefox(service=FirefoxService(gecko_path), options=firefox_options)

firefox_driver.get("https://bidplus.gem.gov.in/advanced-search")
time.sleep(5)

# Set Advanced Search State = Jammu & Kashmir
try:
    state_dropdown = firefox_driver.find_element(By.ID, "state")
    for option in state_dropdown.find_elements(By.TAG_NAME, "option"):
        if "jammu" in option.text.lower():
            option.click()
            break

    category_input = firefox_driver.find_element(By.ID, "searchkeyword")
    category_input.send_keys(search_keyword)
    firefox_driver.find_element(By.ID, "searchBtnAdv").click()
    time.sleep(3)
except Exception as e:
    print("⚠️ Error setting GeM filters:", e)

jk_districts = [
    "jammu", "srinagar", "anantnag", "baramulla", "budgam", "bandipora", "kupwara",
    "kulgam", "pulwama", "shopian", "ganderbal", "udhampur", "poonch", "rajouri",
    "doda", "kishtwar", "ramban", "reasi", "samba", "kathua"
]

gem_results = []

page = 1
while True:
    print(f"📄 Scraping GeM page {page}...")
    bids = firefox_driver.find_elements(By.CLASS_NAME, "border")
    for bid in bids:
        try:
            title = bid.find_element(By.CLASS_NAME, "bid-desc").text.strip()
            dept = bid.find_element(By.CLASS_NAME, "bid-department").text.strip()
            location = bid.find_element(By.CLASS_NAME, "bid-location").text.strip()
            date_range = bid.find_element(By.CLASS_NAME, "bid-date").text.strip()
            bid_number = bid.find_element(By.CLASS_NAME, "bid-no").text.strip()

            if any(district in location.lower() for district in jk_districts):
                if search_keyword in title.lower() or search_keyword in dept.lower():
                    gem_results.append({
                        "Bid Number": bid_number,
                        "Title": title,
                        "Department": dept,
                        "Location": location,
                        "Dates": date_range
                    })
        except Exception as e:
            print("⚠️ Error parsing GeM bid:", e)

    try:
        next_button = firefox_driver.find_element(By.LINK_TEXT, str(page + 1))
        next_button.click()
        page += 1
        time.sleep(3)
    except:
        break

firefox_driver.quit()

# === CHROME (JK Tenders Scraper) ===
chrome_options = ChromeOptions()
chrome_options.add_experimental_option("detach", True)
chrome_driver = webdriver.Chrome(service=ChromeService(), options=chrome_options)

chrome_driver.get("https://jktenders.gov.in/nicgep/app?page=FrontEndTendersByLocation&service=page")
print("🔔 Please select district, solve CAPTCHA, and click 'Search'")
input("✅ After tenders are visible, press Enter to scrape...")

jk_results = []
page = 1
while True:
    print(f"📄 Scraping JK page {page}...")
    time.sleep(2)
    rows = chrome_driver.find_elements(By.XPATH, "//table[contains(@class,'list_table')]/tbody/tr[position()>1]")

    for row in rows:
        cols = row.find_elements(By.TAG_NAME, "td")
        if len(cols) >= 6:
            title_col = cols[4]
            title_text = title_col.text.strip().replace("\n", " ").lower()
            if search_keyword in title_text:
                bid_number = cols[0].text.strip()
                jk_results.append({
                    "Bid Number": bid_number,
                    "e-Published Date": cols[1].text.strip(),
                    "Closing Date": cols[2].text.strip(),
                    "Opening Date": cols[3].text.strip(),
                    "Title and Ref. No.": title_col.text.strip().replace("\n", " "),
                    "Organisation Chain": cols[5].text.strip().replace("\n", " ")
                })

    try:
        next_button = chrome_driver.find_element(By.LINK_TEXT, str(page + 1))
        next_button.click()
        page += 1
    except:
        break

chrome_driver.quit()

# === SAVE TO EXCEL ===
if gem_results:
    gem_df = pd.DataFrame(gem_results)
    gem_file = os.path.join(download_dir, f"gem_{search_keyword}_jk_{today}.xlsx")
    gem_df.to_excel(gem_file, index=False)
    print(f"✅ GeM tenders saved to: {gem_file}")
else:
    print("❌ No GeM tenders found matching the keyword.")

if jk_results:
    jk_df = pd.DataFrame(jk_results)
    jk_file = os.path.join(download_dir, f"jk_{search_keyword}_tenders_{today}.xlsx")
    jk_df.to_excel(jk_file, index=False)
    print(f"✅ JK tenders saved to: {jk_file}")
else:
    print("❌ No JK tenders found matching the keyword.")
