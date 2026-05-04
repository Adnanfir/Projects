from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
import pandas as pd
import os
import time
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(os.path.expanduser("~"), "Downloads", "tender_scraper.log")),
        logging.StreamHandler()
    ]
)

class TenderScraper:
    def __init__(self):
        self.output_dir = os.path.join(os.path.expanduser("~"), "Downloads", "filtered_tenders")
        os.makedirs(self.output_dir, exist_ok=True)
        
    def setup_driver(self, browser='chrome'):
        """Initialize WebDriver with optimized settings"""
        try:
            if browser.lower() == 'chrome':
                chrome_options = webdriver.ChromeOptions()
                chrome_options.add_argument("--headless")  # Run in headless mode for faster execution
                chrome_options.add_argument("--disable-gpu")
                chrome_options.add_argument("--no-sandbox")
                chrome_options.add_argument("--disable-dev-shm-usage")
                chrome_options.add_argument("--window-size=1920,1080")
                service = ChromeService(ChromeDriverManager().install())
                driver = webdriver.Chrome(service=service, options=chrome_options)
            else:
                firefox_options = webdriver.FirefoxOptions()
                firefox_options.add_argument("--headless")
                service = FirefoxService(GeckoDriverManager().install())
                driver = webdriver.Firefox(service=service, options=firefox_options)
            
            driver.set_page_load_timeout(30)
            return driver
        except Exception as e:
            logging.error(f"Error setting up {browser} driver: {str(e)}")
            raise

    def scrape_gem(self, keyword, max_pages=10):
        """Scrape GeM portal with improved pagination handling"""
        logging.info("🌐 Starting GeM scraping...")
        driver = self.setup_driver('chrome')
        wait = WebDriverWait(driver, 15)
        results = []
        
        try:
            driver.get("https://bidplus.gem.gov.in/advance-search")
            input("ℹ️ Apply your filters in the browser and press Enter to continue...")
            
            for page in range(1, max_pages + 1):
                logging.info(f"🔍 Processing GeM page {page}...")
                
                # Wait for cards to load
                try:
                    wait.until(EC.presence_of_element_located((By.CLASS_NAME, "bid-desc")))
                    cards = driver.find_elements(By.XPATH, '//div[contains(@class, "border") and .//div[contains(@class, "bid-desc")]]')
                except TimeoutException:
                    logging.warning("No tender cards found on this page")
                    break
                
                # Process each tender card
                for card in cards:
                    try:
                        title = card.find_element(By.CLASS_NAME, "bid-desc").text.strip()
                        if keyword.lower() not in title.lower():
                            continue
                            
                        result = {
                            "Bid Number": card.find_element(By.TAG_NAME, "a").get_attribute("href").split("/")[-1],
                            "Title": title,
                            "Department": card.find_element(By.CLASS_NAME, "bid-department").text.strip(),
                            "Location": card.find_element(By.CLASS_NAME, "bid-location").text.strip(),
                            "Dates": card.find_element(By.CLASS_NAME, "bid-date").text.strip(),
                            "Link": card.find_element(By.TAG_NAME, "a").get_attribute("href"),
                            "Scraped At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }
                        results.append(result)
                    except NoSuchElementException as e:
                        logging.warning(f"Couldn't extract some data from a card: {str(e)}")
                        continue
                
                # Pagination handling
                try:
                    next_btn = driver.find_element(By.XPATH, '//a[contains(text(), "Next")]')
                    if "disabled" in next_btn.get_attribute("class").lower():
                        logging.info("✅ Reached last page of GeM results")
                        break
                    
                    # Scroll to button and click using JavaScript
                    driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                    driver.execute_script("arguments[0].click();", next_btn)
                    
                    # Wait for next page to load
                    time.sleep(2)
                    wait.until(EC.staleness_of(cards[0]))
                except Exception as e:
                    logging.warning(f"Couldn't navigate to next page: {str(e)}")
                    break
            
            self._save_results(results, f"GeM_{keyword}_tenders")
            
        except Exception as e:
            logging.error(f"Error during GeM scraping: {str(e)}")
        finally:
            driver.quit()

    def scrape_jk(self, keyword, max_pages=10):
        """Scrape JK Tenders portal with improved error handling"""
        logging.info("🌐 Starting JK Tenders scraping...")
        driver = self.setup_driver('firefox')
        wait = WebDriverWait(driver, 15)
        results = []
        
        try:
            driver.get("https://jktenders.gov.in/nicgep/app?page=FrontEndAdvancedSearchByLocation&service=page")
            input("ℹ️ Select district, solve CAPTCHA, and press Enter to continue...")
            
            for page in range(1, max_pages + 1):
                logging.info(f"🔍 Processing JK Tenders page {page}...")
                
                try:
                    wait.until(EC.presence_of_element_located((By.ID, "searchResultTable")))
                    table = driver.find_element(By.ID, "searchResultTable")
                    rows = table.find_elements(By.XPATH, ".//tr[position()>1]")  # Skip header
                except TimeoutException:
                    logging.warning("No results table found")
                    break
                
                for row in rows:
                    try:
                        cols = row.find_elements(By.TAG_NAME, "td")
                        if len(cols) < 5:
                            continue
                            
                        title = cols[1].text.strip()
                        if keyword.lower() not in title.lower():
                            continue
                            
                        result = {
                            "Title": title,
                            "Organisation": cols[2].text.strip(),
                            "Location": cols[3].text.strip(),
                            "Dates": cols[4].text.strip(),
                            "Link": cols[1].find_element(By.TAG_NAME, "a").get_attribute("href"),
                            "Scraped At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        }
                        results.append(result)
                    except Exception as e:
                        logging.warning(f"Couldn't process a row: {str(e)}")
                        continue
                
                # Pagination handling
                try:
                    next_btn = driver.find_element(By.XPATH, '//a[contains(text(), "Next")]')
                    if "disabled" in next_btn.get_attribute("class").lower():
                        logging.info("✅ Reached last page of JK Tenders results")
                        break
                    
                    driver.execute_script("arguments[0].click();", next_btn)
                    time.sleep(2)
                    wait.until(EC.staleness_of(table))
                except Exception as e:
                    logging.warning(f"Couldn't navigate to next page: {str(e)}")
                    break
            
            self._save_results(results, f"JK_{keyword}_tenders")
            
        except Exception as e:
            logging.error(f"Error during JK Tenders scraping: {str(e)}")
        finally:
            driver.quit()

    def _save_results(self, data, filename_prefix):
        """Save results to Excel file"""
        if not data:
            logging.warning("No results to save")
            return
            
        df = pd.DataFrame(data)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.xlsx"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            df.to_excel(filepath, index=False)
            logging.info(f"💾 Saved {len(data)} records to {filepath}")
        except Exception as e:
            logging.error(f"Failed to save results: {str(e)}")

if __name__ == "__main__":
    try:
        keyword = input("🔎 Enter keyword to search in tenders: ").strip().lower()
        if not keyword:
            raise ValueError("Keyword cannot be empty")
            
        scraper = TenderScraper()
        scraper.scrape_gem(keyword)
        scraper.scrape_jk(keyword)
        
    except Exception as e:
        logging.error(f"Application error: {str(e)}")
    finally:
        logging.info("🏁 Scraping completed. Check the output folder for results.")