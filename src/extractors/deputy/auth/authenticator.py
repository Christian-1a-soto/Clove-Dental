"""
Deputy API Authentication Module

Handles authentication for Deputy API using OAuth tokens.
Simple and focused compared to MangoVoice's complex web scraping authentication.
"""

import logging
import requests
from typing import Optional, Dict
from config.settings import DEPUTY_CONFIG

# Set up logger
logger = logging.getLogger(__name__)


class DeputyAPIAuth:
    """
    Handles Deputy API authentication using OAuth tokens.
    Much simpler than MangoVoice since Deputy has proper API access.
    """
    
    def __init__(self):
        """Initialize Deputy API authenticator with configuration"""
        self.api_token = DEPUTY_CONFIG["api_token"]
        self.base_url = DEPUTY_CONFIG["base_url"]
        self.timeout = DEPUTY_CONFIG["timeout"]
        
        if not self.api_token:
            raise ValueError("Deputy API token not found. Please check your .env file.")
        
        logger.info("Deputy API authenticator initialized")
    
    def get_auth_headers(self) -> Dict[str, str]:
        """
        Get authentication headers for Deputy API requests.
        
        Returns:
            Dict containing authorization headers
        """
        return {
            'Authorization': f'OAuth {self.api_token}',
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
    
    def test_authentication(self) -> bool:
        """
        Test if the API token is valid by making a small test request.
        
        Returns:
            bool: True if authentication is successful, False otherwise
        """
        try:
            headers = self.get_auth_headers()
            
            # Test with a minimal query to verify authentication
            test_payload = {
                "search": {
                    "s1": {"field": "Id", "data": 1, "type": "gt"}
                },
                "max": 1  # Only get 1 record for testing
            }
            
            logger.info("Testing Deputy API authentication...")
            response = requests.post(
                self.base_url,
                headers=headers,
                json=test_payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                logger.info("✅ Deputy API authentication successful")
                return True
            else:
                logger.error(f"❌ Deputy API authentication failed: {response.status_code} - {response.text}")
                return False
                
        except requests.RequestException as e:
            logger.error(f"❌ Deputy API connection error: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Deputy API authentication error: {e}")
            return False
    
    def is_valid_token(self) -> bool:
        """
        Check if the current token is valid.
        
        Returns:
            bool: True if token is valid, False otherwise
        """
        return bool(self.api_token and len(self.api_token) > 20)  # Basic validation
    
    def get_api_config(self) -> Dict[str, any]:
        """
        Get API configuration for use by other components.
        
        Returns:
            Dict containing API configuration
        """
        return {
            'headers': self.get_auth_headers(),
            'base_url': self.base_url,
            'timeout': self.timeout,
            'rate_limit_delay': DEPUTY_CONFIG["rate_limit_delay"]
        }
