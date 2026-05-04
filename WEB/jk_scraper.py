# === Prompt for Keyword ===
# === Imports ===
# Import necessary modules for web automation, data handling, file operations, and time management
from selenium import webdriver  # For controlling the web browser
from selenium.webdriver.common.by import By  # For locating elements on web pages
import pandas as pd  # For handling tabular data and saving to Excel
import os  # For file and directory operations
import time  # For adding delays during scraping
import datetime  # For working with dates

# === Prompt for Keyword ===
# Ask user to enter a keyword for filtering tenders
keyword = input("🔎 Enter tender keyword (e.g., painting): ").strip().lower()

# === Output Directory ===
# Set up output directory in user's Downloads/filtered_tenders
output_dir = os.path.join(os.path.expanduser("~"), "Downloads", "filtered_tenders")
os.makedirs(output_dir, exist_ok=True)  # Create directory if it doesn't exist

# === Setup Selenium Browser ===
# Initialize Chrome browser for Selenium
driver = webdriver.Chrome()

# === ----- GeM Portal Scraping ----- ===
def scrape_gem(keyword):
    # Open GeM portal in browser
    print("\n🌐 Opening GeM Portal...")
    driver.get("https://bidplus.gem.gov.in/advance-search")
    # Wait for user to apply filters manually and press Enter
    input("📌 Apply filters (state, city, date), then press Enter to start scraping GeM...\n")

    results = []  # List to store filtered tender data
    page = 1  # Start from page 1

    while True:
        print(f"🔍 GeM - Scanning Page {page}...")

        # Find all tender cards on the page
        cards = driver.find_elements(By.CLASS_NAME, "border")
        if not cards:
            print("⚠️ No more tender cards on GeM.")
            break  # Exit if no cards found

        for card in cards:
            try:
                # Extract tender details from each card
                title = card.find_element(By.CLASS_NAME, "bid-desc").text.strip()
                dept = card.find_element(By.CLASS_NAME, "bid-department").text.strip()
                location = card.find_element(By.CLASS_NAME, "bid-location").text.strip()
                date_range = card.find_element(By.CLASS_NAME, "bid-date").text.strip()
                link = card.find_element(By.TAG_NAME, "a").get_attribute("href")
                bid_no = link.split("/")[-1]

                # Filter tenders by keyword in title or department
                if keyword in title.lower() or keyword in dept.lower():
                    results.append({
                        "Bid Number": bid_no,
                        "Title": title,
                        "Department": dept,
                        "Location": location,
                        "Dates": date_range,
                        "Link": link
                    })
            except:
                continue  # Skip card if any error occurs

        try:
            # Try to click the next page button
            next_btn = driver.find_element(By.LINK_TEXT, str(page + 1))
            next_btn.click()
            page += 1
            time.sleep(3)  # Wait for next page to load
        except:
            break  # Exit loop if no next button

    # Save GeM Results
    if results:
        # Convert results to DataFrame and save as Excel file
        df = pd.DataFrame(results)
        filename = f"GeM_{keyword}_tenders_{datetime.date.today()}.xlsx"
        filepath = os.path.join(output_dir, filename)
        df.to_excel(filepath, index=False)
        print(f"\n✅ GeM: {len(results)} tenders saved to:\n{filepath}")
    else:
        print("❌ GeM: No matching tenders found.")

# === ----- JK Tenders Scraping ----- ===
def scrape_jk_tenders(keyword):
    # Open JK Tenders portal in browser
    print("\n🌐 Opening JK Tenders Portal...")
    driver.get("https://jktenders.gov.in/nicgep/app?page=FrontEndAdvancedSearchByLocation&service=page")
    # Wait for user to enter district, solve CAPTCHA, and press Enter
    input("📌 Enter district, solve CAPTCHA, click 'Search' ➝ Then press Enter to start scraping JK...\n")

    results = []  # List to store filtered tender data
    page = 1  # Start from page 1

    while True:
        print(f"🔍 JK Tenders - Scanning Page {page}...")

        try:
            # Find all tender rows in the results table (skip header)
            rows = driver.find_elements(By.XPATH, "//table[@id='searchResultTable']//tr")[1:]
        except:
            break  # Exit if table not found

        if not rows:
            print("⚠️ No rows found on JK Tenders.")
            break  # Exit if no rows found

        for row in rows:
            try:
                # Extract tender details from each row
                cols = row.find_elements(By.TAG_NAME, "td")
                tender_title = cols[1].text.strip()
                org = cols[2].text.strip()
                location = cols[3].text.strip()
                date_range = cols[4].text.strip()
                link = cols[1].find_element(By.TAG_NAME, "a").get_attribute("href")

                # Filter tenders by keyword in title or organisation
                if keyword in tender_title.lower() or keyword in org.lower():
                    results.append({
                        "Title": tender_title,
                        "Organisation": org,
                        "Location": location,
                        "Dates": date_range,
                        "Link": link
                    })
            except:
                continue  # Skip row if any error occurs

        # Check if "Next" button exists and is clickable
        try:
            next_btn = driver.find_element(By.LINK_TEXT, "Next")
            if "disable" in next_btn.get_attribute("class").lower():
                break  # Exit if next button is disabled
            next_btn.click()
            page += 1
            time.sleep(3)  # Wait for next page to load
        except:
            break  # Exit loop if no next button

    # Save JK Tenders Results
    if results:
        # Convert results to DataFrame and save as Excel file
        df = pd.DataFrame(results)
        filename = f"JK_{keyword}_tenders_{datetime.date.today()}.xlsx"
        filepath = os.path.join(output_dir, filename)
        df.to_excel(filepath, index=False)
        print(f"\n✅ JK Tenders: {len(results)} tenders saved to:\n{filepath}")
    else:
        print("❌ JK Tenders: No matching tenders found.")

# === Run Both ===
# Run GeM scraping function
scrape_gem(keyword)
# Run JK Tenders scraping function
scrape_jk_tenders(keyword)

# === Cleanup ===
# Close the browser and finish
driver.quit()
print("\n🏁 Scraping complete.")
