
import time
import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

# Chrome setup
options = Options()
options.add_experimental_option("detach", True)
driver = webdriver.Chrome(service=Service(), options=options)

# Open JK Tenders by Location
driver.get("https://jktenders.gov.in/nicgep/app?page=FrontEndTendersByLocation&service=page")
print("🔔 Please select location, solve CAPTCHA, and click 'Search'")
input("✅ After tenders are visible, press Enter to scrape...")

# Scrape and filter
time.sleep(2)
rows = driver.find_elements(By.XPATH, "//table[contains(@class,'list_table')]/tbody/tr[position()>1]")

tenders = []
for row in rows:
    cols = row.find_elements(By.TAG_NAME, "td")
    if len(cols) >= 6:
        title_col = cols[4]
        title_text = title_col.text.strip().replace("\n", " ")
        title_lower = title_text.lower()

        if "professional painting" in title_lower:
            link_element = title_col.find_element(By.TAG_NAME, "a")
            tender_link = link_element.get_attribute("href")

            tenders.append({
                "S.No": cols[0].text.strip(),
                "e-Published Date": cols[1].text.strip(),
                "Closing Date": cols[2].text.strip(),
                "Opening Date": cols[3].text.strip(),
                "Title and Ref. No.": title_text,
                "Organisation Chain": cols[5].text.strip().replace("\n", " "),
                "Tender Link": tender_link
            })

# Export to Excel
if tenders:
    df = pd.DataFrame(tenders)
    
    # Save as Excel with clickable links
    filename = "jk_professional_painting_tenders.xlsx"
    with pd.ExcelWriter(filename, engine='xlsxwriter') as writer:
        df.to_excel(writer, index=False, sheet_name='Tenders')
        workbook = writer.book
        worksheet = writer.sheets['Tenders']

        # Format hyperlinks
        for idx, url in enumerate(df["Tender Link"], start=2):
            worksheet.write_url(f'G{idx}', url, string="Click Here")

    print(f"\n✅ Filtered tenders with links saved to: {filename}")
else:
    print("⚠️ No tenders found with keyword 'professional painting'.")
