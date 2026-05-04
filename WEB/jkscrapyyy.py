from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import pandas as pd
import time
import os

options = Options()
driver = webdriver.Chrome(options=options)

driver.get("https://bidplus.gem.gov.in/advance-search")
input("Manually apply filters (State, City, Date) on GeM, then press Enter here...")

keyword = input("Enter keyword to search: ").lower()
time.sleep(5)

all_data = []

def extract_gem_data():
    bid_cards = driver.find_elements(By.CSS_SELECTOR, ".border")
    for card in bid_cards:
        try:
            bid_no = card.find_element(By.CSS_SELECTOR, "div > div > strong").text.strip()
            item = card.find_element(By.CSS_SELECTOR, "div > div:nth-child(2)").text.strip()
            dept = card.find_element(By.XPATH, ".//div[contains(text(),'Department Name And Address')]/following-sibling::div").text.strip()
            dates = card.find_elements(By.XPATH, ".//div[contains(text(),'Start Date') or contains(text(),'End Date')]")
            start_date = dates[0].text.strip() if len(dates) > 0 else ''
            end_date = dates[1].text.strip() if len(dates) > 1 else ''
            if keyword in item.lower():
                all_data.append({
                    "Bid No": bid_no,
                    "Item": item,
                    "Department": dept,
                    "Start Date": start_date,
                    "End Date": end_date
                })
        except:
            continue

while True:
    extract_gem_data()
    try:
        next_btn = driver.find_element(By.LINK_TEXT, "Next")
        if "disabled" in next_btn.get_attribute("class"):
            break
        next_btn.click()
        time.sleep(3)
    except:
        break

df = pd.DataFrame(all_data)
downloads_path = os.path.join(os.path.expanduser("~"), "Downloads")
df.to_excel(os.path.join(downloads_path, "GeM_Tenders.xlsx"), index=False)
driver.quit()
print("GeM scraping complete. File saved to Downloads.")
