"""
Authentication module for Mango Voice platform

Handles login, session management, and token extraction
"""
import time
import json
from typing import Dict, Optional
from selenium.webdriver.common.by import By

from config.settings import MANGO_VOICE_CONFIG
from src.utils.logger import setup_logger
from src.utils.webdriver import safe_click, wait_for_element

logger = setup_logger(__name__)


class MangoVoiceAuthenticator:
    """
    Handles authentication with Mango Voice platform
    
    Responsibilities:
    - Login to platform
    - Extract authentication tokens
    - Manage session data
    """
    
    def __init__(self, driver, username: str, password: str):
        """
        Initialize authenticator
        
        Args:
            driver: Selenium WebDriver instance
            username: Mango Voice username
            password: Mango Voice password
        """
        self.driver = driver
        self.username = username
        self.password = password
        
        if not self.username or not self.password:
            raise ValueError("Username and password are required")
    
    def login(self) -> bool:
        """
        Login to Mango Voice platform
        
        Returns:
            True if login successful, False otherwise
        """
        try:
            logger.info("Logging into Mango Voice...")
            
            # Navigate to login page
            self.driver.get(MANGO_VOICE_CONFIG["login_url"])
            time.sleep(2)
            
            # Wait for page to fully load
            time.sleep(3)
            
            # Find and fill username field
            if not self._fill_username():
                return False
                
            # Find and fill password field  
            if not self._fill_password():
                return False
                
            # Click login button
            if not self._click_login_button():
                return False
            
            # Verify login success
            return self._verify_login()
                
        except Exception as e:
            logger.error(f"Login error: {str(e)}")
            return False
    
    def _fill_username(self) -> bool:
        """Fill username field with multiple selector fallbacks"""
        username_field = wait_for_element(
            self.driver, 
            By.CSS_SELECTOR, 
            'input[type="email"]',
            timeout=MANGO_VOICE_CONFIG["wait_time"]
        )
        
        # Try alternative selector if first fails
        if not username_field:
            username_field = wait_for_element(
                self.driver,
                By.CSS_SELECTOR,
                'input[placeholder*="email"]',
                timeout=5
            )
            
        if not username_field:
            logger.error("Username field not found")
            return False
            
        username_field.clear()
        username_field.send_keys(self.username)
        return True
    
    def _fill_password(self) -> bool:
        """Fill password field"""
        password_field = wait_for_element(
            self.driver,
            By.CSS_SELECTOR,
            'input[type="password"]',
            timeout=5
        )
        
        if not password_field:
            logger.error("Password field not found")
            return False
            
        password_field.clear()
        password_field.send_keys(self.password)
        return True
    
    def _click_login_button(self) -> bool:
        """Click login button with multiple selector fallbacks"""
        login_button = wait_for_element(
            self.driver,
            By.XPATH,
            "//button[contains(.,'Log In')]",
            timeout=5
        )
        
        # Alternative selector if first one fails
        if not login_button:
            login_button = wait_for_element(
                self.driver,
                By.XPATH,
                "//button[@type='button'][contains(text(),'Log In')]",
                timeout=5
            )
            
        if not login_button:
            logger.error("Login button not found")
            return False
            
        safe_click(self.driver, login_button)
        time.sleep(3)  # Wait for redirect
        return True
    
    def _verify_login(self) -> bool:
        """Verify login was successful by checking URL"""
        current_url = self.driver.current_url
        if "select-pbx" in current_url:
            logger.info("Login successful")
            return True
        else:
            logger.error(f"Login failed, current URL: {current_url}")
            return False
    
    def get_auth_data(self) -> Dict[str, any]:
        """
        Extract authentication data from browser storage after login
        
        Returns:
            Dictionary containing auth tokens and session data
        """
        try:
            logger.info("Extracting authentication data from browser storage...")
            
            # Get session and local storage data
            session_storage = self.driver.execute_script("return window.sessionStorage;")
            local_storage = self.driver.execute_script("return window.localStorage;")
            
            logger.info(f"Session storage keys: {list(session_storage.keys()) if session_storage else 'None'}")
            logger.info(f"Local storage keys: {list(local_storage.keys()) if local_storage else 'None'}")
            
            # Extract authentication data
            auth_data = {}
            
            # Extract from session storage
            self._extract_from_session_storage(session_storage, auth_data)
            
            # Extract from local storage
            self._extract_from_local_storage(local_storage, auth_data)
            
            logger.info(f"Extracted auth data keys: {list(auth_data.keys())}")
            return auth_data
            
        except Exception as e:
            logger.error(f"Error extracting auth data: {str(e)}")
            return {}
    
    def _extract_from_session_storage(self, session_storage: Dict, auth_data: Dict) -> None:
        """Extract authentication data from session storage"""
        if not session_storage:
            return
            
        # Known auth keys
        auth_keys = ['authData', 'access_token', 'refresh_token']
        for key in auth_keys:
            if key in session_storage:
                auth_data[key] = session_storage[key]
                logger.info(f"Found {key} in session storage")
        
        # Additional useful session data
        useful_keys = ['app-settings', 'user-session-data', 'pbx-app-settings']
        for key in useful_keys:
            if key in session_storage:
                auth_data[key] = session_storage[key]
                logger.info(f"Found {key} in session storage")
    
    def _extract_from_local_storage(self, local_storage: Dict, auth_data: Dict) -> None:
        """Extract authentication data from local storage"""
        if not local_storage:
            return
            
        auth_keys = ['authData', 'access_token', 'refresh_token']
        for key in auth_keys:
            if key in local_storage:
                auth_data[f"local_{key}"] = local_storage[key]
                logger.info(f"Found {key} in local storage")
    
    def extract_access_token(self, auth_data: Dict[str, any]) -> str:
        """
        Extract access token from authentication data
        
        Args:
            auth_data: Authentication data dictionary
            
        Returns:
            Access token string or empty string if not found
        """
        try:
            # Try different possible locations for the access token
            token_locations = [
                'access_token',
                'local_authData',
                'authData'
            ]
            
            for location in token_locations:
                if location in auth_data:
                    token_data = auth_data[location]
                    
                    # If it's a JSON string, parse it
                    if isinstance(token_data, str):
                        try:
                            token_data = json.loads(token_data)
                        except json.JSONDecodeError:
                            continue
                    
                    # Extract token from nested structure
                    if isinstance(token_data, dict):
                        token = self._extract_token_from_dict(token_data)
                        if token:
                            logger.info(f"Successfully extracted access token from {location}")
                            return token
            
            logger.warning("No access token found in auth data")
            return ""
            
        except Exception as e:
            logger.error(f"Error extracting access token: {str(e)}")
            return ""
    
    def _extract_token_from_dict(self, data: Dict) -> Optional[str]:
        """Extract token from nested dictionary structure"""
        # Check specific Mango Voice structure first
        if 'appSessionJwts' in data and isinstance(data['appSessionJwts'], dict):
            if 'access_token' in data['appSessionJwts']:
                return data['appSessionJwts']['access_token']
        
        # Common token field names as fallback
        token_fields = ['access_token', 'accessToken', 'token', 'authToken']
        
        for field in token_fields:
            if field in data:
                return data[field]
        
        # Check nested structures
        if 'tokens' in data and isinstance(data['tokens'], dict):
            for field in token_fields:
                if field in data['tokens']:
                    return data['tokens'][field]
        
        return None
    
    def login_and_get_auth(self) -> Dict[str, any]:
        """
        Complete authentication flow: login and extract auth data
        
        Returns:
            Dictionary containing authentication data
        """
        try:
            # Login first
            if not self.login():
                logger.error("Login failed")
                return {}
            
            logger.info("Login successful, extracting auth data...")
            
            # Wait for storage to be populated
            time.sleep(2)
            
            # Extract auth data
            auth_data = self.get_auth_data()
            
            if auth_data:
                logger.info("Successfully extracted authentication data")
                return auth_data
            else:
                logger.warning("No auth data found")
                return {}
                
        except Exception as e:
            logger.error(f"Error in login_and_get_auth: {str(e)}")
            return {}
