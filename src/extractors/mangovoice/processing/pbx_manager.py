"""
PBX manager for Mango Voice platform

Handles PBX discovery and office mapping
"""
import time
import re
from typing import Dict, Optional
from selenium.webdriver.common.by import By

from config.settings import MANGO_VOICE_CONFIG, PBX_MAPPING
from src.utils.logger import setup_logger
from src.utils.webdriver import wait_for_element

logger = setup_logger(__name__)


class PBXManager:
    """
    Manages PBX discovery and office mappings
    
    Responsibilities:
    - Discover available PBXes from the platform
    - Map office names to PBX IDs
    - Provide fallback to configured mappings
    """
    
    def __init__(self, driver):
        """
        Initialize PBX manager
        
        Args:
            driver: Selenium WebDriver instance
        """
        self.driver = driver
        self.configured_mapping = PBX_MAPPING.copy()
    
    def get_all_pbx_ids(self) -> Dict[str, str]:
        """
        Extract PBX IDs for all offices from the select-pbx page
        
        Returns:
            Dictionary mapping office names to PBX IDs
        """
        try:
            logger.info("Extracting PBX IDs from select-pbx page...")
            
            # Ensure we're on the select-pbx page
            self._navigate_to_select_pbx()
            
            # Discover PBXes dynamically
            discovered_mapping = self._discover_pbx_mapping()
            
            # Fall back to configured mapping if discovery fails
            if not discovered_mapping:
                logger.warning("PBX discovery failed, using configured mapping")
                discovered_mapping = self.configured_mapping
            
            logger.info(f"Final PBX mapping: {discovered_mapping}")
            return discovered_mapping
            
        except Exception as e:
            logger.error(f"Error extracting PBX IDs: {str(e)}")
            return self.configured_mapping
    
    def _navigate_to_select_pbx(self) -> None:
        """Navigate to the select-pbx page if not already there"""
        current_url = self.driver.current_url
        if "select-pbx" not in current_url:
            logger.info("Navigating to select-pbx page...")
            self.driver.get(MANGO_VOICE_CONFIG["select_pbx_url"])
            time.sleep(3)
    
    def _discover_pbx_mapping(self) -> Dict[str, str]:
        """
        Dynamically discover PBX IDs by examining the select-pbx page
        
        Returns:
            Dictionary mapping office names to PBX IDs
        """
        try:
            # Find all office elements on the page
            office_elements = self._find_office_elements()
            
            if not office_elements:
                logger.warning("No office elements found on select-pbx page")
                return {}
            
            pbx_mapping = {}
            
            for element in office_elements:
                office_name = element.text.strip()
                
                if office_name:
                    pbx_id = self._extract_pbx_id_for_office(element, office_name)
                    if pbx_id:
                        pbx_mapping[office_name] = pbx_id
            
            logger.info(f"Discovered {len(pbx_mapping)} PBX mappings")
            return pbx_mapping
            
        except Exception as e:
            logger.error(f"Error discovering PBX mapping: {str(e)}")
            return {}
    
    def _find_office_elements(self) -> list:
        """Find office elements on the select-pbx page"""
        try:
            # Try different selectors for office elements
            selectors = [
                'div.css-1ci7f0p p.sc-jXbUNg.cfMlZx',
                '[data-testid*="office"]',
                'div[role="button"] p',
                '.office-item p'
            ]
            
            for selector in selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    logger.info(f"Found {len(elements)} office elements using selector: {selector}")
                    return elements
            
            logger.warning("No office elements found with any selector")
            return []
            
        except Exception as e:
            logger.error(f"Error finding office elements: {str(e)}")
            return []
    
    def _extract_pbx_id_for_office(self, element, office_name: str) -> Optional[str]:
        """
        Extract PBX ID for a specific office by clicking and examining URL/content
        
        Args:
            element: Selenium element for the office
            office_name: Name of the office
            
        Returns:
            PBX ID string or None if not found
        """
        try:
            logger.info(f"Getting PBX ID for {office_name}...")
            
            # Click the office element
            element.click()
            time.sleep(2)
            
            # Try to extract PBX ID from URL
            pbx_id = self._extract_pbx_from_url()
            
            if pbx_id:
                logger.info(f"Found PBX ID {pbx_id} for {office_name}")
            else:
                # Try alternative extraction methods
                pbx_id = self._extract_pbx_from_page_content()
                if pbx_id:
                    logger.info(f"Found PBX ID {pbx_id} for {office_name} from page content")
            
            # Navigate back to select-pbx page for next iteration
            self._navigate_to_select_pbx()
            time.sleep(2)
            
            return pbx_id
            
        except Exception as e:
            logger.error(f"Error getting PBX ID for {office_name}: {str(e)}")
            return None
    
    def _extract_pbx_from_url(self) -> Optional[str]:
        """Extract PBX ID from current URL"""
        try:
            current_url = self.driver.current_url
            logger.info(f"Checking URL for PBX ID: {current_url}")
            
            # Look for PBX ID patterns in URL
            patterns = [
                r'pbx[/_-](\d+)',
                r'id[=/_-](\d+)',
                r'/(\d+)/?$',
                r'pbx_id[=](\d+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, current_url)
                if match:
                    return match.group(1)
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting PBX from URL: {str(e)}")
            return None
    
    def _extract_pbx_from_page_content(self) -> Optional[str]:
        """Extract PBX ID from page content/metadata"""
        try:
            # Try to find PBX ID in page source
            page_source = self.driver.page_source
            
            # Look for PBX ID patterns in page content
            patterns = [
                r'"pbx[_-]?id"[:\s]*"?(\d+)"?',
                r'"pbx"[:\s]*"?(\d+)"?',
                r'pbx[_-]?id[:\s=]*(\d+)',
                r'data-pbx[_-]?id[="](\d+)'
            ]
            
            for pattern in patterns:
                match = re.search(pattern, page_source, re.IGNORECASE)
                if match:
                    return match.group(1)
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting PBX from page content: {str(e)}")
            return None
    
    def get_pbx_mapping(self) -> Dict[str, str]:
        """
        Get PBX mapping, preferring configured over discovery
        
        Returns:
            Dictionary mapping office names to PBX IDs
        """
        if self.configured_mapping:
            logger.info("Using configured PBX mapping")
            return self.configured_mapping
        else:
            logger.info("No configured mapping, attempting discovery")
            return self.get_all_pbx_ids()
    
    def validate_pbx_mapping(self, mapping: Dict[str, str]) -> bool:
        """
        Validate that PBX mapping contains required offices
        
        Args:
            mapping: PBX mapping to validate
            
        Returns:
            True if mapping is valid, False otherwise
        """
        if not mapping:
            logger.error("PBX mapping is empty")
            return False
        
        # Check that all values are numeric strings (valid PBX IDs)
        for office, pbx_id in mapping.items():
            if not pbx_id or not pbx_id.isdigit():
                logger.error(f"Invalid PBX ID '{pbx_id}' for office '{office}'")
                return False
        
        logger.info(f"PBX mapping validation passed for {len(mapping)} offices")
        return True
    
    def get_office_pbx_id(self, office_name: str) -> Optional[str]:
        """
        Get PBX ID for a specific office
        
        Args:
            office_name: Name of the office
            
        Returns:
            PBX ID string or None if not found
        """
        mapping = self.get_pbx_mapping()
        return mapping.get(office_name)
