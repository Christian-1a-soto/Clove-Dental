"""
Deputy Data Extractor - Main Orchestrator

Professional data extraction system for Deputy workforce data.
Follows the same architecture as MangoVoice with clean separation of concerns.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from .auth.authenticator import DeputyAPIAuth
from .api.client import DeputyAPIClient  
from .processing.data_processor import DeputyDataProcessor

# Set up logger
logger = logging.getLogger(__name__)


class DeputyExtractor:
    """
    Main orchestrator for Deputy workforce data extraction.
    
    Coordinates authentication, API calls, data processing, and output generation
    following the same professional architecture as MangoVoice.
    """
    
    def __init__(self):
        """Initialize the Deputy data extractor"""
        self.auth = None
        self.api_client = None
        self.data_processor = None
        
        logger.info("Deputy extractor initialized")
    
    def __enter__(self):
        """Context manager entry - initialize all components"""
        try:
            # Initialize authentication
            self.auth = DeputyAPIAuth()
            
            # Test authentication
            if not self.auth.test_authentication():
                raise Exception("Deputy API authentication failed")
            
            # Initialize API client
            self.api_client = DeputyAPIClient(self.auth)
            
            # Initialize data processor
            self.data_processor = DeputyDataProcessor()
            
            logger.info("✅ Deputy extractor components initialized successfully")
            return self
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Deputy extractor: {e}")
            self.cleanup()
            raise
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - cleanup resources"""
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        if self.api_client:
            self.api_client.close()
        logger.info("Deputy extractor cleanup completed")
    
    def extract_yesterday_workforce_data(self) -> Optional[Dict[str, Any]]:
        """
        Extract workforce data for yesterday (7AM to 7AM period).
        Matches MangoVoice time period for consistency.
        
        Returns:
            Complete processed workforce data or None if error
        """
        try:
            yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            logger.info(f"🚀 Starting Deputy workforce data extraction for {yesterday}")
            
            # Step 1: Fetch raw timesheet data
            logger.info("📡 Fetching timesheet data from Deputy API...")
            raw_timesheets = self.api_client.get_yesterday_timesheets()
            
            if not raw_timesheets:
                logger.error("❌ No timesheet data retrieved from Deputy API")
                return None
            
            logger.info(f"✅ Retrieved {len(raw_timesheets)} timesheet records")
            
            # Step 2: Process data into executive insights
            logger.info("⚙️ Processing timesheet data into executive insights...")
            processed_data = self.data_processor.process_complete_dataset(raw_timesheets, yesterday)
            
            # Step 3: Add metadata
            processed_data.update({
                'extraction_timestamp': datetime.now().isoformat(),
                'extraction_period': f"{yesterday} (7AM-7AM)",
                'data_source': 'Deputy API',
                'extractor_version': '1.0.0'
            })
            
            logger.info(f"✅ Deputy workforce data extraction completed successfully")
            logger.info(f"📊 Summary: {processed_data['valid_records']} valid records, "
                       f"{len(processed_data['office_summaries'])} offices processed")
            
            return processed_data
            
        except Exception as e:
            logger.error(f"❌ Error during Deputy workforce data extraction: {e}")
            return None
    
    def extract_date_range_data(self, start_date: datetime, end_date: datetime) -> Optional[Dict[str, Any]]:
        """
        Extract workforce data for a specific date range.
        
        Args:
            start_date: Start of the date range
            end_date: End of the date range
            
        Returns:
            Complete processed workforce data or None if error
        """
        try:
            date_str = f"{start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}"
            logger.info(f"🚀 Starting Deputy workforce data extraction for {date_str}")
            
            # Fetch raw timesheet data for date range
            raw_timesheets = self.api_client.get_timesheets_for_date_range(start_date, end_date)
            
            if not raw_timesheets:
                logger.error("❌ No timesheet data retrieved for the specified date range")
                return None
            
            logger.info(f"✅ Retrieved {len(raw_timesheets)} timesheet records")
            
            # Process data
            processed_data = self.data_processor.process_complete_dataset(
                raw_timesheets, 
                start_date.strftime('%Y-%m-%d')
            )
            
            # Add metadata
            processed_data.update({
                'extraction_timestamp': datetime.now().isoformat(),
                'extraction_period': date_str,
                'data_source': 'Deputy API',
                'extractor_version': '1.0.0'
            })
            
            logger.info(f"✅ Deputy date range extraction completed successfully")
            return processed_data
            
        except Exception as e:
            logger.error(f"❌ Error during Deputy date range extraction: {e}")
            return None
    
    def extract_office_data(self, office_name: str, start_date: datetime, end_date: datetime) -> Optional[Dict[str, Any]]:
        """
        Extract workforce data for a specific office.
        
        Args:
            office_name: Name of the office
            start_date: Start of the date range
            end_date: End of the date range
            
        Returns:
            Office-specific processed workforce data or None if error
        """
        try:
            date_str = start_date.strftime('%Y-%m-%d')
            logger.info(f"🚀 Starting Deputy extraction for office: {office_name}")
            
            # Fetch office-specific timesheet data
            raw_timesheets = self.api_client.get_timesheets_for_office(office_name, start_date, end_date)
            
            if not raw_timesheets:
                logger.warning(f"⚠️ No timesheet data found for office: {office_name}")
                return None
            
            logger.info(f"✅ Retrieved {len(raw_timesheets)} timesheet records for {office_name}")
            
            # Process data
            processed_data = self.data_processor.process_complete_dataset(raw_timesheets, date_str)
            
            # Add metadata
            processed_data.update({
                'extraction_timestamp': datetime.now().isoformat(),
                'extraction_period': f"{date_str} ({office_name})",
                'data_source': 'Deputy API',
                'extractor_version': '1.0.0',
                'target_office': office_name
            })
            
            logger.info(f"✅ Deputy office extraction completed for {office_name}")
            return processed_data
            
        except Exception as e:
            logger.error(f"❌ Error during Deputy office extraction for {office_name}: {e}")
            return None
    
    def get_available_offices(self) -> List[str]:
        """
        Get list of available offices from the API.
        
        Returns:
            List of office names
        """
        try:
            # Get recent data to identify available offices
            yesterday = datetime.now() - timedelta(days=1)
            today = datetime.now()
            
            raw_timesheets = self.api_client.get_timesheets_for_date_range(yesterday, today)
            
            if not raw_timesheets:
                return []
            
            offices = set()
            for record in raw_timesheets:
                try:
                    office = record['_DPMetaData']['OperationalUnitInfo']['CompanyName']
                    offices.add(office)
                except KeyError:
                    continue
            
            office_list = sorted(list(offices))
            logger.info(f"Found {len(office_list)} available offices: {office_list}")
            return office_list
            
        except Exception as e:
            logger.error(f"❌ Error getting available offices: {e}")
            return []
    
    def test_connection(self) -> bool:
        """
        Test the connection to Deputy API.
        
        Returns:
            bool: True if connection is successful
        """
        try:
            if not self.auth:
                self.auth = DeputyAPIAuth()
            
            return self.auth.test_authentication()
            
        except Exception as e:
            logger.error(f"❌ Error testing Deputy connection: {e}")
            return False


# Backward compatibility alias (like MangoVoice)
def extract_deputy_workforce_data() -> Optional[Dict[str, Any]]:
    """
    Standalone function for Deputy workforce data extraction.
    Provides backward compatibility and simple usage.
    
    Returns:
        Complete processed workforce data or None if error
    """
    try:
        with DeputyExtractor() as extractor:
            return extractor.extract_yesterday_workforce_data()
    except Exception as e:
        logger.error(f"❌ Standalone Deputy extraction failed: {e}")
        return None
