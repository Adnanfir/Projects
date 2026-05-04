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

# ================== UNICODE LOGGING SETUP ==================
class UnicodeStreamHandler(StreamHandler):
    """Handler that ensures Unicode characters are properly handled"""
    def emit(self, record):
        try:
            msg = self.format(record)
            stream = self.stream
            # Try UTF-8 first
            try:
                stream.write(msg + self.terminator)
            except UnicodeEncodeError:
                # Fallback to ASCII with replacement
                msg = msg.encode('ascii', 'replace').decode('ascii')
                stream.write(msg + self.terminator)
            self.flush()
        except Exception:
            self.handleError(record)

def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("tender_scraper.log", encoding='utf-8'),
            UnicodeStreamHandler(sys.stdout)
        ]
    )

configure_logging()
# ===========================================================

class TenderScraper:
    def __init__(self):
        self.output_dir = os.path.join(os.path.expanduser("~"), "Downloads", "filtered_tenders")
        os.makedirs(self.output_dir, exist_ok=True)
        
    def setup_driver(self, headless=False):
        """Initialize WebDriver with configurable mode"""
        try:
            chrome_options = webdriver.ChromeOptions()
            if headless:
                chrome_options.add_argument("--headless=new")  # New headless mode
            chrome_options.add_argument("--start-maximized")
            chrome_options.add_argument("--disable-infobars")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            
            service = ChromeService(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=chrome_options)
            driver.set_page_load_timeout(30)
            return driver
        except Exception as e:
            logging.error(f"Error setting up driver: {str(e)}")
            raise

    def scrape_gem(self, keyword, state=None, city=None, headless=False, max_pages=10):
        """Scrape GeM portal with improved pagination handling"""
        logging.info("[GeM] Starting scraping...")
        driver = self.setup_driver(headless)
        wait = WebDriverWait(driver, 20)
        results = []
        
        try:
            driver.get("https://bidplus.gem.gov.in/advance-search")
            
            if not headless:
                input("ℹ️ Apply your filters in the browser and press Enter to continue...")
            else:
                if state:
                    try:
                        state_dropdown = wait.until(EC.presence_of_element_located(
                            (By.XPATH, '//select[@id="state"]')))
                        Select(state_dropdown).select_by_visible_text(state)
                        time.sleep(2)
                        
                        if city:
                            city_dropdown = wait.until(EC.presence_of_element_located(
                                (By.XPATH, '//select[@id="city"]')))
                            Select(city_dropdown).select_by_visible_text(city)
                            
                        search_btn = wait.until(EC.element_to_be_clickable(
                            (By.XPATH, '//button[contains(text(), "Search")]')))
                        search_btn.click()
                        time.sleep(3)
                    except Exception as e:
                        logging.warning(f"Couldn't apply filters automatically: {str(e)}")

            page = 1
            while page <= max_pages:
                logging.info(f"[GeM] Processing page {page}...")
                
                try:
                    # Wait for cards to load
                    wait.until(EC.presence_of_element_located((By.CLASS_NAME, "bid-desc")))
                    cards = driver.find_elements(By.XPATH, '//div[contains(@class, "border") and .//div[contains(@class, "bid-desc")]]')
                    if not cards:
                        logging.warning("No tender cards found")
                        break
                    
                    # Process current page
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
                                "Page": page,
                                "Scraped At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            }
                            results.append(result)
                        except NoSuchElementException as e:
                            logging.warning(f"Skipping card: {str(e)}")
                            continue
                    
                    # Improved pagination handling
                    try:
                        # Find all page number elements
                        page_links = driver.find_elements(By.XPATH, '//a[contains(@class, "page-link") and not(contains(@class, "next"))]')
                        next_btn = driver.find_element(By.XPATH, '//a[contains(@class, "page-link") and contains(@class, "next")]')
                        
                        # Check if we're on the last page
                        if "disabled" in next_btn.get_attribute("class"):
                            logging.info("Reached last page")
                            break
                        
                        # Click the next page button
                        driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                        driver.execute_script("arguments[0].click();", next_btn)
                        
                        # Wait for page to load (wait for an element from new page)
                        wait.until(EC.staleness_of(cards[0]))
                        time.sleep(2)  # Additional small delay
                        page += 1
                        
                    except Exception as e:
                        logging.error(f"Pagination failed: {str(e)}")
                        break
                        
                except TimeoutException:
                    logging.warning("Timed out waiting for page elements")
                    break
            
            self._save_results(results, f"GeM_{keyword}")
            
        except Exception as e:
            logging.error(f"[GeM] Fatal error: {str(e)}")
        finally:
            driver.quit()

    def scrape_jk(self, keyword, district=None, headless=False, max_pages=10):
        """Scrape JK Tenders portal with improved pagination"""
        logging.info("[JK] Starting scraping...")
        driver = self.setup_driver(headless)
        wait = WebDriverWait(driver, 20)
        results = []
        
        try:
            driver.get("https://jktenders.gov.in/nicgep/app?page=FrontEndAdvancedSearchByLocation&service=page")
            
            if not headless:
                input("ℹ️ Select district, solve CAPTCHA, and press Enter to continue...")
            else:
                if district:
                    try:
                        district_dropdown = wait.until(EC.presence_of_element_located(
                            (By.XPATH, '//select[@id="district"]')))
                        Select(district_dropdown).select_by_visible_text(district)
                        
                        if not headless:
                            input("ℹ️ Please solve the CAPTCHA and press Enter...")
                        else:
                            logging.warning("⚠️ CAPTCHA requires manual solving - waiting 60s")
                            time.sleep(60)
                            
                        search_btn = wait.until(EC.element_to_be_clickable(
                            (By.XPATH, '//button[contains(text(), "Search")]')))
                        search_btn.click()
                        time.sleep(3)
                    except Exception as e:
                        logging.warning(f"Filter application failed: {str(e)}")

            page = 1
            while page <= max_pages:
                logging.info(f"[JK] Processing page {page}...")
                
                try:
                    # Wait for table to load
                    wait.until(EC.presence_of_element_located((By.ID, "searchResultTable")))
                    table = driver.find_element(By.ID, "searchResultTable")
                    rows = table.find_elements(By.XPATH, ".//tr[position()>1]")
                    
                    if not rows:
                        logging.warning("No results found")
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
                                
                            result = {
                                "Title": title,
                                "Organisation": cols[2].text.strip(),
                                "Location": cols[3].text.strip(),
                                "Dates": cols[4].text.strip(),
                                "Link": cols[1].find_element(By.TAG_NAME, "a").get_attribute("href"),
                                "Page": page,
                                "Scraped At": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            }
                            results.append(result)
                        except Exception as e:
                            logging.warning(f"Skipping row: {str(e)}")
                            continue
                    
                    # Improved pagination handling
                    try:
                        next_btn = driver.find_element(By.XPATH, '//a[contains(text(), "Next")]')
                        
                        # Check if next button is disabled (last page)
                        if "disabled" in next_btn.get_attribute("class"):
                            logging.info("Reached last page")
                            break
                        
                        # Click next page
                        driver.execute_script("arguments[0].click();", next_btn)
                        
                        # Wait for new page to load
                        wait.until(EC.staleness_of(table))
                        time.sleep(2)  # Additional small delay
                        page += 1
                        
                    except Exception as e:
                        logging.error(f"Pagination failed: {str(e)}")
                        break
                        
                except TimeoutException:
                    logging.warning("Timed out waiting for results")
                    break
            
            self._save_results(results, f"JK_{keyword}")
            
        except Exception as e:
            logging.error(f"[JK] Fatal error: {str(e)}")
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
            logging.info(f"Saved {len(data)} records to {filepath}")
        except Exception as e:
            logging.error(f"Failed to save results: {str(e)}")

if __name__ == "__main__":
    try:
        print("=== Tender Scraping Tool ===")
        keyword = input("Enter keyword to search: ").strip().lower()
        if not keyword:
            raise ValueError("Keyword cannot be empty")
            
        headless = input("Run in headless mode? (y/n): ").strip().lower() == 'y'
        
        scraper = TenderScraper()
        
        # GeM scraping
        print("\n=== GeM Portal Settings ===")
        gem_state = input("Enter state (optional): ").strip()
        gem_city = input("Enter city (optional): ").strip() if gem_state else None
        scraper.scrape_gem(keyword, state=gem_state, city=gem_city, headless=headless)
        
        # JK Tenders scraping
        print("\n=== JK Tenders Settings ===")
        jk_district = input("Enter district (optional): ").strip()
        scraper.scrape_jk(keyword, district=jk_district, headless=headless)
        
    except Exception as e:
        logging.error(f"Application error: {str(e)}")
    finally:
        logging.info("Scraping completed. Check the output folder for results.")