
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
import pandas as pd
import time
import datetime

# === SETUP FIREFOX DRIVER ===
gecko_path = "D:\\PROGRAMMIN\\jkgem\\geckodriver.exe"  # Update path if needed
service = Service(gecko_path)
options = Options()
options.headless = False  # Change to True to run in background

driver = webdriver.Firefox(service=service, options=options)
driver.get("https://bidplus.gem.gov.in/bidlists")
time.sleep(5)  # Allow page to fully load

# === J&K DISTRICTS LIST ===
jk_districts = [
    "jammu", "srinagar", "anantnag", "baramulla", "budgam", "bandipora", "kupwara",
    "kulgam", "pulwama", "shopian", "ganderbal", "udhampur", "poonch", "rajouri",
    "doda", "kishtwar", "ramban", "reasi", "samba", "kathua"
]

# === SCRAPE BIDS ===
bids = driver.find_elements(By.CLASS_NAME, "border")
results = []

for bid in bids:
    try:
        title = bid.find_element(By.CLASS_NAME, "bid-desc").text.strip()
        dept = bid.find_element(By.CLASS_NAME, "bid-department").text.strip()
        location = bid.find_element(By.CLASS_NAME, "bid-location").text.strip()
        date_range = bid.find_element(By.CLASS_NAME, "bid-date").text.strip()
        link = bid.find_element(By.TAG_NAME, "a").get_attribute("href")

        location_lower = location.lower()
        title_lower = title.lower()
        dept_lower = dept.lower()

        # Filter by district and painting keyword
        if any(district in location_lower for district in jk_districts):
            if "paint" in title_lower or "paint" in dept_lower:
                results.append({
                    "Title": title,
                    "Department": dept,
                    "Location": location,
                    "Dates": date_range,
                    "Link": link
                })
    except Exception as e:
        print("⚠️ Error parsing a bid:", e)
        continue

driver.quit()

# === SAVE TO EXCEL ===
if results:
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    df = pd.DataFrame(results)
    
    # Format link column as hyperlinks
    df['Link'] = df['Link'].apply(lambda x: f'=HYPERLINK("{x}", "View Tender")')

    filename = f"gem_painting_tenders_jk_{today}.xlsx"
    df.to_excel(filename, index=False)
    print(f"✅ Saved {len(results)} results to: {filename}")
else:
    print("❌ No painting-related tenders found in Jammu & Kashmir today.")
