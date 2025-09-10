"""
Open Dental API Authentication

Handles authentication for Open Dental FHIR API using Developer Key + Customer Key
"""

from typing import Dict, Optional
from config.settings import OPEN_DENTAL_CONFIG
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class OpenDentalAuth:
    """Handle Open Dental API authentication"""
    
    def __init__(self, developer_key: Optional[str] = None, customer_key: Optional[str] = None):
        """Initialize with API keys"""
        self.developer_key = developer_key or OPEN_DENTAL_CONFIG["developer_key"]
        self.customer_key = customer_key or OPEN_DENTAL_CONFIG["customer_key"] 
        
        if not self.developer_key or not self.customer_key:
            logger.error("Open Dental API keys not found in environment variables")
            raise ValueError("OPEN_DENTAL_DEVELOPER_KEY and OPEN_DENTAL_CUSTOMER_KEY must be set")
    
    def get_auth_headers(self) -> Dict[str, str]:
        """
        Get authentication headers for Open Dental FHIR API
        
        Returns:
            Dict with Authorization header using ODFHIR format
        """
        try:
            # Open Dental uses ODFHIR {DeveloperKey}/{CustomerKey} format
            auth_value = f"ODFHIR {self.developer_key}/{self.customer_key}"
            
            headers = {
                "Authorization": auth_value,
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            logger.info("Generated Open Dental API headers")
            return headers
            
        except Exception as e:
            logger.error(f"Failed to generate Open Dental auth headers: {e}")
            raise
    
    def validate_credentials(self) -> bool:
        """
        Validate that credentials are properly configured
        
        Returns:
            bool: True if credentials look valid
        """
        try:
            if not self.developer_key or len(self.developer_key) < 10:
                logger.error("Developer key appears invalid or too short")
                return False
                
            if not self.customer_key or len(self.customer_key) < 10:
                logger.error("Customer key appears invalid or too short") 
                return False
                
            logger.info("Open Dental credentials validation passed")
            return True
            
        except Exception as e:
            logger.error(f"Credential validation failed: {e}")
            return False
