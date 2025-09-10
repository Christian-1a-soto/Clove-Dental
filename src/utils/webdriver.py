"""
Selenium WebDriver utilities for web scraping
"""
import sys
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from webdriver_manager.chrome import ChromeDriverManager

# Add parent directory to path to import config
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from config.settings import SELENIUM_CONFIG
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class WebDriverManager:
    """Manages Selenium WebDriver instances"""
    
    def __init__(self, headless: bool = None):
        """
        Initialize WebDriver manager
        
        Args:
            headless: Whether to run browser in headless mode
        """
        self.headless = headless if headless is not None else SELENIUM_CONFIG["headless"]
        self.driver = None
        self.wait = None
        
    def create_driver(self) -> webdriver.Chrome:
        """
        Create and configure Chrome WebDriver
        
        Returns:
            Configured Chrome WebDriver instance
        """
        try:
            # Chrome options
            options = Options()
            
            # Headless mode
            if self.headless:
                options.add_argument("--headless")
                options.add_argument("--disable-gpu")
                
            # Window size
            width, height = SELENIUM_CONFIG["window_size"]
            options.add_argument(f"--window-size={width},{height}")
            
            # Other optimizations
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option("useAutomationExtension", False)
            
            # User agent to appear more like a real browser
            options.add_argument(
                "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
            
            # Create driver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=options)
            
            # Set implicit wait
            self.driver.implicitly_wait(SELENIUM_CONFIG["implicit_wait"])
            
            # Create WebDriverWait instance
            self.wait = WebDriverWait(self.driver, SELENIUM_CONFIG["implicit_wait"])
            
            logger.info("WebDriver created successfully")
            return self.driver
            
        except Exception as e:
            logger.error(f"Failed to create WebDriver: {str(e)}")
            raise
            
    def get_driver(self) -> webdriver.Chrome:
        """Get or create WebDriver instance"""
        if self.driver is None:
            self.create_driver()
        return self.driver
        
    def get_wait(self) -> WebDriverWait:
        """Get WebDriverWait instance"""
        if self.wait is None:
            self.get_driver()  # This will create wait as well
        return self.wait
        
    def quit(self):
        """Quit WebDriver and cleanup"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("WebDriver closed successfully")
            except Exception as e:
                logger.error(f"Error closing WebDriver: {str(e)}")
            finally:
                self.driver = None
                self.wait = None
                
    def __enter__(self):
        """Context manager entry"""
        self.get_driver()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.quit()


def safe_click(driver: webdriver.Chrome, element):
    """
    Safely click an element with JavaScript fallback
    
    Args:
        driver: WebDriver instance
        element: WebElement to click
    """
    try:
        element.click()
    except Exception:
        # Fallback to JavaScript click
        driver.execute_script("arguments[0].click();", element)
        
        
def wait_for_element(driver: webdriver.Chrome, by, value, timeout: int = 10):
    """
    Wait for element to be present and return it
    
    Args:
        driver: WebDriver instance
        by: Selenium By method
        value: Element selector value
        timeout: Maximum wait time in seconds
        
    Returns:
        WebElement if found, None otherwise
    """
    try:
        wait = WebDriverWait(driver, timeout)
        element = wait.until(EC.presence_of_element_located((by, value)))
        return element
    except TimeoutException:
        logger.warning(f"Timeout waiting for element: {by}={value}")
        return None
