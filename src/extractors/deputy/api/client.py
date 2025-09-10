"""
Deputy API Client Module

Handles all HTTP requests to the Deputy API for timesheet data extraction.
Focused on retrieving only the essential data for executive dashboards.
"""

import logging
import requests
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from ..auth.authenticator import DeputyAPIAuth

# Set up logger
logger = logging.getLogger(__name__)


class DeputyAPIClient:
    """
    Client for interacting with Deputy API to extract timesheet data.
    Focuses on clean, efficient data retrieval with proper error handling.
    """
    
    def __init__(self, auth: Optional[DeputyAPIAuth] = None):
        """
        Initialize Deputy API client.
        
        Args:
            auth: DeputyAPIAuth instance. If None, creates a new one.
        """
        self.auth = auth or DeputyAPIAuth()
        self.config = self.auth.get_api_config()
        self.session = requests.Session()
        self.session.headers.update(self.config['headers'])
        
        logger.info("Deputy API client initialized")
    
    def make_api_request(self, payload: Dict[str, Any]) -> Optional[List[Dict]]:
        """
        Make a request to the Deputy API with the given payload.
        
        Args:
            payload: Query payload for the API request
            
        Returns:
            List of timesheet records or None if error
        """
        try:
            logger.info(f"Making Deputy API request with payload: {payload}")
            
            response = self.session.post(
                self.config['base_url'],
                json=payload,
                timeout=self.config['timeout']
            )
            
            # Add rate limiting
            time.sleep(self.config['rate_limit_delay'])
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"✅ API request successful. Retrieved {len(data)} records")
                return data
            else:
                logger.error(f"❌ API request failed: {response.status_code} - {response.text}")
                return None
                
        except requests.RequestException as e:
            logger.error(f"❌ Network error during API request: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Unexpected error during API request: {e}")
            return None
    
    def get_yesterday_timesheets(self) -> Optional[List[Dict]]:
        """
        Get timesheet data for yesterday (7AM to 7AM period).
        Matches the MangoVoice time period for consistency.
        
        Returns:
            List of timesheet records for yesterday
        """
        try:
            # Calculate yesterday's date range (7AM to 7AM)
            today = datetime.now()
            yesterday_start = (today - timedelta(days=1)).replace(hour=7, minute=0, second=0, microsecond=0)
            yesterday_end = today.replace(hour=6, minute=59, second=59, microsecond=999000)
            
            # Convert to Unix timestamps
            start_timestamp = int(yesterday_start.timestamp())
            end_timestamp = int(yesterday_end.timestamp())
            
            logger.info(f"Fetching timesheets from {yesterday_start} to {yesterday_end}")
            
            payload = {
                "search": {
                    "s1": {"field": "StartTime", "data": start_timestamp, "type": "ge"},
                    "s2": {"field": "StartTime", "data": end_timestamp, "type": "le"}
                }
            }
            
            return self.make_api_request(payload)
            
        except Exception as e:
            logger.error(f"❌ Error calculating yesterday's timesheet range: {e}")
            return None
    
    def get_timesheets_for_date_range(self, start_date: datetime, end_date: datetime) -> Optional[List[Dict]]:
        """
        Get timesheet data for a specific date range.
        
        Args:
            start_date: Start of the date range
            end_date: End of the date range
            
        Returns:
            List of timesheet records for the date range
        """
        try:
            start_timestamp = int(start_date.timestamp())
            end_timestamp = int(end_date.timestamp())
            
            logger.info(f"Fetching timesheets from {start_date} to {end_date}")
            
            payload = {
                "search": {
                    "s1": {"field": "StartTime", "data": start_timestamp, "type": "ge"},
                    "s2": {"field": "StartTime", "data": end_timestamp, "type": "le"}
                }
            }
            
            return self.make_api_request(payload)
            
        except Exception as e:
            logger.error(f"❌ Error fetching timesheets for date range: {e}")
            return None
    
    def get_timesheets_for_office(self, office_name: str, start_date: datetime, end_date: datetime) -> Optional[List[Dict]]:
        """
        Get timesheet data for a specific office and date range.
        
        Args:
            office_name: Name of the office to filter by
            start_date: Start of the date range
            end_date: End of the date range
            
        Returns:
            List of timesheet records for the office and date range
        """
        try:
            # Get all timesheets for the date range
            all_timesheets = self.get_timesheets_for_date_range(start_date, end_date)
            
            if not all_timesheets:
                return None
            
            # Filter by office name
            office_timesheets = []
            for record in all_timesheets:
                try:
                    record_office = record['_DPMetaData']['OperationalUnitInfo']['CompanyName']
                    if record_office == office_name:
                        office_timesheets.append(record)
                except KeyError:
                    continue
            
            logger.info(f"Filtered {len(office_timesheets)} timesheets for office: {office_name}")
            return office_timesheets
            
        except Exception as e:
            logger.error(f"❌ Error fetching timesheets for office {office_name}: {e}")
            return None
    
    def test_connection(self) -> bool:
        """
        Test the API connection and authentication.
        
        Returns:
            bool: True if connection is successful
        """
        return self.auth.test_authentication()
    
    def close(self):
        """Close the session and cleanup resources"""
        if hasattr(self, 'session'):
            self.session.close()
            logger.info("Deputy API client session closed")
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
