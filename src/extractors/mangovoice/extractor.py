"""
Professional Mango Voice data extractor

Clean, modular architecture following Single Responsibility Principle
"""
from typing import Dict, Optional
from pathlib import Path

from config.settings import MANGO_VOICE_CONFIG
from src.utils.logger import setup_logger
from src.utils.webdriver import WebDriverManager

# Import our modular components
from .auth import MangoVoiceAuthenticator
from .api import MangoVoiceAPIClient
from .processing import CallDataProcessor, PBXManager
from .models import OfficeData

logger = setup_logger(__name__)


class MangoVoiceExtractor:
    """
    Main orchestrator for Mango Voice data extraction
    
    Responsibilities:
    - Coordinate authentication, API calls, and processing
    - Manage WebDriver lifecycle
    - Provide clean public interface
    
    Architecture:
    - Uses dependency injection for modularity
    - Delegates specialized tasks to focused modules
    - Maintains clean separation of concerns
    """
    
    def __init__(self, username: str = None, password: str = None):
        """
        Initialize extractor with modular components
        
        Args:
            username: Mango Voice username (optional, uses env var if not provided)
            password: Mango Voice password (optional, uses env var if not provided)
        """
        self.username = username or MANGO_VOICE_CONFIG["username"]
        self.password = password or MANGO_VOICE_CONFIG["password"]
        
        # Validate credentials
        if not self.username or not self.password:
            raise ValueError("Mango Voice credentials not provided")
        
        # Initialize components
        self.web_manager = WebDriverManager()
        self.driver = None
        
        # Modular components (initialized when driver is available)
        self.authenticator = None
        self.api_client = None
        self.data_processor = None
        self.pbx_manager = None
    
    def __enter__(self):
        """Context manager entry - initialize WebDriver and components"""
        self.driver = self.web_manager.get_driver()
        
        # Initialize modular components with driver
        self.authenticator = MangoVoiceAuthenticator(
            self.driver, self.username, self.password
        )
        self.api_client = MangoVoiceAPIClient()
        self.data_processor = CallDataProcessor()
        self.pbx_manager = PBXManager(self.driver)
        
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup WebDriver"""
        if self.driver:
            self.driver.quit()
    
    def extract_all_office_data(self) -> Dict[str, Dict]:
        """
        Main extraction method - orchestrates the entire process
        
        Returns:
            Dictionary with processed call data for all offices
        """
        try:
            logger.info("Starting comprehensive call data extraction...")
            
            # Step 1: Authenticate and get access token
            access_token = self._authenticate()
            if not access_token:
                logger.error("Authentication failed")
                return {}
            
            # Step 2: Get PBX mappings
            pbx_mapping = self._get_pbx_mappings()
            if not pbx_mapping:
                logger.error("No PBX mappings available")
                return {}
            
            # Step 3: Extract data for each office
            all_office_data = self._extract_office_data(access_token, pbx_mapping)
            
            logger.info(f"Successfully extracted data for {len(all_office_data)} offices")
            return all_office_data
            
        except Exception as e:
            logger.error(f"Error in extract_all_office_data: {str(e)}")
            return {}
    
    def _authenticate(self) -> Optional[str]:
        """
        Handle authentication flow
        
        Returns:
            Access token string or None if authentication failed
        """
        try:
            logger.info("Starting authentication...")
            
            # Login and get auth data
            auth_data = self.authenticator.login_and_get_auth()
            if not auth_data:
                return None
            
            # Extract access token
            access_token = self.authenticator.extract_access_token(auth_data)
            if not access_token:
                logger.error("Failed to extract access token")
                return None
            
            logger.info("Authentication successful")
            return access_token
            
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            return None
    
    def _get_pbx_mappings(self) -> Dict[str, str]:
        """
        Get PBX mappings for all offices
        
        Returns:
            Dictionary mapping office names to PBX IDs
        """
        try:
            logger.info("Getting PBX mappings...")
            pbx_mapping = self.pbx_manager.get_pbx_mapping()
            
            if not self.pbx_manager.validate_pbx_mapping(pbx_mapping):
                logger.error("PBX mapping validation failed")
                return {}
            
            logger.info(f"Using PBX mapping for {len(pbx_mapping)} offices")
            return pbx_mapping
            
        except Exception as e:
            logger.error(f"Error getting PBX mappings: {str(e)}")
            return {}
    
    def _extract_office_data(self, access_token: str, 
                           pbx_mapping: Dict[str, str]) -> Dict[str, Dict]:
        """
        Extract and process data for all offices
        
        Args:
            access_token: Authentication token
            pbx_mapping: Office name to PBX ID mapping
            
        Returns:
            Dictionary with processed office data
        """
        all_office_data = {}
        
        logger.info(f"Processing {len(pbx_mapping)} offices: {list(pbx_mapping.keys())}")
        
        for office_name, pbx_id in pbx_mapping.items():
            office_data = self._extract_single_office_data(
                access_token, office_name, pbx_id
            )
            
            if office_data:
                all_office_data[office_name] = office_data
        
        return all_office_data
    
    def _extract_single_office_data(self, access_token: str, 
                                   office_name: str, pbx_id: str) -> Optional[Dict]:
        """
        Extract and process data for a single office
        
        Args:
            access_token: Authentication token
            office_name: Name of the office
            pbx_id: PBX identifier
            
        Returns:
            Processed office data or None if extraction failed
        """
        try:
            logger.info(f"Getting calls for {office_name} (PBX: {pbx_id})")
            
            # Get raw call data from API
            calls_response = self.api_client.get_yesterday_calls(access_token, pbx_id)
            
            if not calls_response or 'results' not in calls_response:
                logger.warning(f"No call data received for {office_name}")
                calls = []
            else:
                calls = calls_response['results']
            
            logger.info(f"Retrieved {len(calls)} calls for {office_name}")
            
            # Process call data into metrics
            metrics = self.data_processor.process_call_data(calls, office_name)
            
            # Create structured office data
            office_data = OfficeData.create(office_name, pbx_id, calls, metrics)
            
            # Convert to dictionary format for backward compatibility
            return {
                'raw_calls': office_data.raw_calls,
                'metrics': metrics,  # Keep as dict for existing code
                'pbx_id': office_data.pbx_id,
                'call_count': office_data.call_count
            }
            
        except Exception as e:
            logger.error(f"Error extracting data for {office_name}: {str(e)}")
            return None
    
    def extract_office_data(self, office_name: str) -> Optional[Dict]:
        """
        Extract data for a specific office
        
        Args:
            office_name: Name of the office to extract
            
        Returns:
            Processed office data or None if extraction failed
        """
        try:
            # Get PBX ID for the office
            pbx_id = self.pbx_manager.get_office_pbx_id(office_name)
            if not pbx_id:
                logger.error(f"No PBX ID found for office: {office_name}")
                return None
            
            # Authenticate
            access_token = self._authenticate()
            if not access_token:
                return None
            
            # Extract data for the specific office
            return self._extract_single_office_data(access_token, office_name, pbx_id)
            
        except Exception as e:
            logger.error(f"Error extracting data for {office_name}: {str(e)}")
            return None
    
    def get_available_offices(self) -> list[str]:
        """
        Get list of available offices
        
        Returns:
            List of office names
        """
        try:
            pbx_mapping = self.pbx_manager.get_pbx_mapping()
            return list(pbx_mapping.keys())
        except Exception as e:
            logger.error(f"Error getting available offices: {str(e)}")
            return []
    
    def scrape_calls_with_api(self) -> Dict[str, any]:
        """
        Legacy compatibility method
        
        Returns:
            Dictionary with processed call data for all offices
        """
        return self.extract_all_office_data()


# Backward compatibility - alias to the legacy method name
def scrape_calls_with_api() -> Dict[str, any]:
    """
    Legacy compatibility function
    
    Returns:
        Dictionary with processed call data for all offices
    """
    with MangoVoiceExtractor() as extractor:
        return extractor.extract_all_office_data()
