from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import os
import time
from datetime import datetime
import logging
import sys
from logging import StreamHandler

# Configure logging
class UnicodeStreamHandler(StreamHandler):
    def emit(self, record):
        try:
            msg = self.format(record)
            stream = self.stream
            try:
                stream.write(msg + self.terminator)
            except UnicodeEncodeError:
                msg = msg.encode('ascii', 'replace').decode('ascii')
                stream.write(msg + self.terminator)
            self.flush()
        except Exception:
            self.handleError(record)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("tender_scraper.log", encoding='utf-8'),
        UnicodeStreamHandler(sys.stdout)
    ]
)

class TenderScraper:
    def __init__(self):
        self.output_dir = os.path.join(os.path.expanduser("~"), "Downloads", "filtered_tenders")
        os.makedirs(self.output_dir, exist_ok=True)
        
    def setup_driver(self, headless=False):
        """Initialize Chrome WebDriver with optimized settings"""
        try:
            chrome_options = webdriver.ChromeOptions()
            if headless:
                chrome_options.add_argument("--headless=new")
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_argument("--disable-infobars")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
            chrome_options.add_argument("--log-level=3")
            
            service = ChromeService(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.set_page_load_timeout(45)
            return driver
        except Exception as e:
            logging.error(f"Error setting up Chrome driver: {str(e)}")
            raise

    def scrape_gem(self, keyword, state=None, city=None, headless=False, max_pages=10):
        """Scrape GeM portal with robust pagination"""
        logging.info("Starting GeM scraping...")
        driver = self.setup_driver(headless)
        wait = WebDriverWait(driver, 30)
        results = []
        
        try:
            # Load page with retries
            self.load_page_with_retry(driver, "https://bidplus.gem.gov.in/advance-search", wait)
            
            if not headless:
                input("ℹ️ Apply filters in browser and press Enter to continue...")
            else:
                self.apply_gem_filters(driver, wait, state, city)

            page = 1
            while page <= max_pages:
                logging.info(f"Processing page {page}...")
                
                try:
                    # Wait for content or no results message
                    content = wait.until(lambda d: d.find_elements(By.CLASS_NAME, "bid-desc") or 
                                              d.find_elements(By.XPATH, "//*[contains(text(), 'No Records Found')]"))
                    
                    if driver.find_elements(By.XPATH, "//*[contains(text(), 'No Records Found')]"):
                        logging.info("No results found")
                        break
                        
                    cards = driver.find_elements(By.XPATH, '//div[contains(@class, "border") and .//div[contains(@class, "bid-desc")]]')
                    if not cards:
                        logging.warning("No cards found")
                        break
                        
                    # Process current page
                    for card in cards:
                        try:
                            title = card.find_element(By.CLASS_NAME, "bid-desc").text.strip()
                            if keyword.lower() not in title.lower():
                                continue
                                
                            results.append({
                                "Bid Number": card.find_element(By.TAG_NAME, "a").get_attribute("href").split("/")[-1],
                                "Title": title,
                                "Department": card.find_element(By.CLASS_NAME, "bid-department").text.strip(),
                                "Location": card.find_element(By.CLASS_NAME, "bid-location").text.strip(),
                                "Dates": card.find_element(By.CLASS_NAME, "bid-date").text.strip(),
                                "Link": card.find_element(By.TAG_NAME, "a").get_attribute("href"),
                                "Page": page
                            })
                        except Exception as e:
                            logging.warning(f"Skipping card: {str(e)}")
                            continue
                    
                    # Handle pagination
                    if not self.go_to_next_page(driver, wait, cards[0] if cards else None):
                        break
                        
                    page += 1
                    time.sleep(2)  # Brief pause between pages
                    
                except TimeoutException:
                    logging.error("Timed out waiting for page content")
                    break
                except Exception as e:
                    logging.error(f"Page processing error: {str(e)}")
                    break
                    
            self._save_results(results, f"GeM_{keyword}")
            
        except Exception as e:
            logging.error(f"GeM scraping failed: {str(e)}")
        finally:
            driver.quit()

    def scrape_jk(self, keyword, district=None, headless=False, max_pages=10):
        """Scrape JK Tenders using Chrome with improved waiting"""
        logging.info("Starting JK Tenders scraping...")
        driver = self.setup_driver(headless)
        wait = WebDriverWait(driver, 40)  # Longer timeout for JK Tenders
        results = []
        
        try:
            # Load page with retries
            self.load_page_with_retry(driver, "https://jktenders.gov.in/nicgep/app?page=FrontEndAdvancedSearchByLocation&service=page", wait)
            
            if not headless:
                input("ℹ️ Solve CAPTCHA manually and press Enter to continue...")
            else:
                self.apply_jk_filters(driver, wait, district)
                logging.warning("⚠️ Manual CAPTCHA solving required - waiting 60 seconds")
                time.sleep(60)  # Allow time for manual intervention

            page = 1
            while page <= max_pages:
                logging.info(f"Processing page {page}...")
                
                try:
                    # Wait for table or no results message
                    content = wait.until(lambda d: d.find_elements(By.ID, "searchResultTable") or 
                                              d.find_elements(By.XPATH, "//*[contains(text(), 'No Tenders Found')]"))
                    
                    if driver.find_elements(By.XPATH, "//*[contains(text(), 'No Tenders Found')]"):
                        logging.info("No tenders found")
                        break
                        
                    table = driver.find_element(By.ID, "searchResultTable")
                    rows = table.find_elements(By.XPATH, ".//tr[position()>1]")
                    if not rows:
                        logging.warning("No rows found in table")
                        break
                        
                    # Process current page
                    for row in rows:
                        try:
                            cols = row.find_elements(By.TAG_NAME, "td")
                            if len(cols) < 5:
                                continue
                                
                            title = cols[1].text.strip()
                            if keyword.lower() not in title.lower():
                                continue
                                
                            results.append({
                                "Title": title,
                                "Organisation": cols[2].text.strip(),
                                "Location": cols[3].text.strip(),
                                "Dates": cols[4].text.strip(),
                                "Link": cols[1].find_element(By.TAG_NAME, "a").get_attribute("href"),
                                "Page": page
                            })
                        except Exception as e:
                            logging.warning(f"Skipping row: {str(e)}")
                            continue
                    
                    # Handle pagination
                    if not self.go_to_next_page_jk(driver, wait, table):
                        break
                        
                    page += 1
                    time.sleep(3)  # Longer pause for JK Tenders
                    
                except TimeoutException:
                    logging.error("Timed out waiting for results table")
                    break
                except Exception as e:
                    logging.error(f"Page processing error: {str(e)}")
                    break
                    
            self._save_results(results, f"JK_{keyword}")
            
        except Exception as e:
            logging.error(f"JK Tenders scraping failed: {str(e)}")
        finally:
            driver.quit()

    # =============== HELPER METHODS ===============
    def load_page_with_retry(self, driver, url, wait, max_attempts=3):
        """Load page with retry mechanism"""
        for attempt in range(max_attempts):
            try:
                driver.get(url)
                wait.until(EC.presence_of_element_located((By.TAG_NAME, 'body')))
                return True
            except Exception as e:
                if attempt == max_attempts - 1:
                    raise
                logging.warning(f"Retrying page load ({attempt+1}/{max_attempts})...")
                time.sleep(5)
        return False

    def apply_gem_filters(self, driver, wait, state, city):
        """Apply GeM filters automatically"""
        if state:
            try:
                state_select = wait.until(EC.element_to_be_clickable((By.ID, 'state')))
                Select(state_select).select_by_visible_text(state)
                time.sleep(3)
                
                if city:
                    city_select = wait.until(EC.element_to_be_clickable((By.ID, 'city')))
                    Select(city_select).select_by_visible_text(city)
                    time.sleep(2)
                    
                search_btn = wait.until(EC.element_to_be_clickable(
                    (By.XPATH, '//button[contains(text(), "Search")]')))
                search_btn.click()
                time.sleep(5)
            except Exception as e:
                logging.warning(f"Filter error: {str(e)}")

    def apply_jk_filters(self, driver, wait, district):
        """Apply JK Tenders filters automatically"""
        if district:
            try:
                district_select = wait.until(EC.element_to_be_clickable((By.ID, 'district')))
                Select(district_select).select_by_visible_text(district)
                time.sleep(3)
            except Exception as e:
                logging.warning(f"District filter error: {str(e)}")

    def go_to_next_page(self, driver, wait, stale_element):
        """Handle GeM pagination"""
        try:
            next_btn = wait.until(EC.element_to_be_clickable(
                (By.XPATH, '//a[contains(@class, "page-link") and contains(@class, "next")]')))
            
            if "disabled" in next_btn.get_attribute("class"):
                logging.info("Reached last page")
                return False
                
            driver.execute_script("arguments[0].scrollIntoView();", next_btn)
            driver.execute_script("arguments[0].click();", next_btn)
            
            if stale_element:
                wait.until(EC.staleness_of(stale_element))
            time.sleep(2)
            return True
            
        except Exception as e:
            logging.error(f"Pagination error: {str(e)}")
            return False

    def go_to_next_page_jk(self, driver, wait, stale_element):
        """Handle JK Tenders pagination with Chrome"""
        try:
            next_btn = wait.until(EC.element_to_be_clickable(
                (By.XPATH, '//a[contains(text(), "Next") and not(contains(@class, "disabled"))]')))
            
            driver.execute_script("arguments[0].scrollIntoView();", next_btn)
            driver.execute_script("arguments[0].click();", next_btn)
            
            wait.until(EC.staleness_of(stale_element))
            time.sleep(3)  # Longer wait for JK Tenders
            return True
            
        except TimeoutException:
            logging.info("No more pages available")
            return False
        except Exception as e:
            logging.error(f"Pagination error: {str(e)}")
            return False

    def _save_results(self, data, filename_prefix):
        """Save results to Excel"""
        try:
            df = pd.DataFrame(data)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(self.output_dir, f"{filename_prefix}_{timestamp}.xlsx")
            df.to_excel(filepath, index=False)
            logging.info(f"✅ Saved {len(data)} records to {filepath}")
        except Exception as e:
            logging.error(f"Failed to save results: {str(e)}")

if __name__ == "__main__":
    try:
        print("=== Government Tender Scraper ===")
        print("Using Chrome Browser for both GeM and JK Tenders\n")
        
        keyword = input("Enter keyword to search (e.g., construction, painting): ").strip()
        if not keyword:
            raise ValueError("Keyword cannot be empty")
            
        headless = input("Run in headless mode? (y/n): ").strip().lower() == 'y'
        
        scraper = TenderScraper()
        
        # GeM Portal
        print("\n=== GeM Portal Settings ===")
        state = input("Enter state (optional, press Enter to skip): ").strip()
        city = input("Enter city (optional): ").strip() if state else None
        scraper.scrape_gem(keyword, state, city, headless)
        
        # JK Tenders
        print("\n=== JK Tenders Settings ===")
        district = input("Enter district (optional, press Enter to skip): ").strip()
        scraper.scrape_jk(keyword, district, headless)
        
        print("\n=== Scraping Complete ===")
        print(f"Results saved to: {os.path.join(os.path.expanduser('~'), 'Downloads', 'filtered_tenders')}")
        
    except Exception as e:
        logging.error(f"Application error: {str(e)}")
    finally:
        logging.info("Script execution completed")