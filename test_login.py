import json
import os
import time
import logging

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SimpleERPLogin:

    def __init__(self, config_file="config.json"):
        """Initialize with configuration from JSON file"""
        logger.info("Initializing WebDriver...")

        self.config = self.load_config(config_file)

        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_argument('--headless=new')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--window-size=1920,1080')

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)

        wait_time = self.config.get('wait_time', 10)
        self.wait = WebDriverWait(self.driver, wait_time)

        logger.info("WebDriver ready in Headless Mode")

    def load_config(self, config_file):
        """Load configuration from JSON file"""
        if not os.path.exists(config_file):
            raise FileNotFoundError(f"{config_file} not found")

        with open(config_file, "r") as f:
            config = json.load(f)

        config["valid_username"] = os.getenv("ERP_USERNAME")
        config["valid_password"] = os.getenv("ERP_PASSWORD")

        required = ["base_url", "valid_username", "valid_password"]

        for field in required:
            if field not in config:
                raise ValueError(f"Missing {field} in config")

        logger.info("Configuration loaded successfully")
        return config

    def open_url(self):
        try:
            self.driver.get(self.config["base_url"])
            self.wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            logger.info(f"Page loaded: {self.driver.title}")
            return True
        except Exception as e:
            logger.error(f"Failed to open URL: {e}")
            return False

    def login_with_credentials(self, username, password):
        try:
            self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//input[@type='text']"))
            ).send_keys(username)

            self.driver.find_element(
                By.XPATH, "//input[@type='password']"
            ).send_keys(password)

            self.driver.find_element(
                By.XPATH, "//button[@type='submit']"
            ).click()

            self.wait.until(lambda d: "login" not in d.current_url.lower())

            logger.info("✓ Login successful")
            return True
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False

    def navigate_to_modules(self, module_names):
        for module in module_names:
            try:
                logger.info(f"Navigating to: {module}")

                module_xpath = f"//*[contains(text(), '{module}')]"

                element = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, module_xpath))
                )
                element.click()

                self.wait.until(
                    EC.presence_of_element_located((By.TAG_NAME, "body"))
                )

                logger.info(f"✓ Reached: {module}")
                time.sleep(1.5)

            except Exception as e:
                logger.warning(f"⚠ Could not open {module}: {e}")

    def cleanup(self):
        try:
            self.driver.quit()
            logger.info("Browser closed")
        except:
            pass


def main():
    logger.info("Starting ERP Login & Module Navigation")
    test = SimpleERPLogin()

    if test.open_url():
        if test.login_with_credentials(
            test.config["valid_username"],
            test.config["valid_password"]
        ):
            modules = [
                "Dashboard",
                "Approval List",
                "Master",
                "Vessel Management"
            ]
            test.navigate_to_modules(modules)

    test.cleanup()


if __name__ == "__main__":
    main()
