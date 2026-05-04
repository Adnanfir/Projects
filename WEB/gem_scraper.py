# gem_scraper.py
import sys
import time
import datetime
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options

keyword = sys.argv[1].lower()
jk_districts = [
    "jammu", "srinagar", "anantnag", "baramulla", "budgam", "bandipora", "kupwara",
    "kulgam", "pulwama", "shopian", "ganderbal", "udhampur", "poonch", "rajouri",
    "doda", "kishtwar", "ramban", "reasi", "samba", "kathua"
]

# Setup driver
service = Service("D:\\PROGRAMMIN\\jkgem\\geckodriver.exe")
options = Options()
options.headless = False
driver = webdriver.Firefox(service=service, options=options)

driver.get("https://bidplus.gem.gov.in/bidlists")
time.sleep(5)

bids = driver.find_elements(By.CLASS_NAME, "border")
results = []

for bid in bids:
    try:
        title = bid.find_element(By.CLASS_NAME, "bid-desc").text.strip()
        dept = bid.find_element(By.CLASS_NAME, "bid-department").text.strip()
        location = bid.find_element(By.CLASS_NAME, "bid-location").text.strip()
        date_range = bid.find_element(By.CLASS_NAME, "bid-date").text.strip()
        link = bid.find_element(By.TAG_NAME, "a").get_attribute("href")

        if any(d in location.lower() for d in jk_districts):
            if keyword in title.lower() or keyword in dept.lower():
                results.append({
                    "Title": title,
                    "Department": dept,
                    "Location": location,
                    "Dates": date_range,
                    "Link": link
                })
    except Exception as e:
        continue

driver.quit()

if results:
    df = pd.DataFrame(results)
    df['Link'] = df['Link'].apply(lambda x: f'=HYPERLINK("{x}", "View Tender")')
    filename = f"gem_tenders_{keyword}_{datetime.date.today()}.xlsx"
    df.to_excel(filename, index=False)
    print(f"✅ GeM tenders saved to {filename}")
else:
    print("❌ No GeM tenders found.")
