"""
API client for Mango Voice platform

Handles HTTP requests to the Mango Voice API
"""
import requests
from datetime import datetime, timedelta
from typing import Dict, Optional

from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class MangoVoiceAPIClient:
    """
    HTTP client for Mango Voice API
    
    Responsibilities:
    - Make authenticated API calls
    - Handle date range calculations
    - Manage request/response formatting
    """
    
    def __init__(self):
        """Initialize API client"""
        self.base_url = "https://api.mangovoice.com"
        self.app_version = "3.1756477360.495"
    
    def make_api_call(self, access_token: str, pbx_id: str, start_date: str, end_date: str, 
                     limit: int = 1000, offset: int = 0) -> Dict[str, any]:
        """
        Make API call to Mango Voice calls endpoint
        
        Args:
            access_token: Bearer token for authentication
            pbx_id: PBX ID to get calls for
            start_date: Start date in ISO format (e.g., "2025-08-31T07:00:00.000Z")
            end_date: End date in ISO format (e.g., "2025-09-01T06:59:59.999Z")
            limit: Maximum number of calls to retrieve
            offset: Offset for pagination
            
        Returns:
            API response data
        """
        try:
            url = f"{self.base_url}/calls/"
            
            headers = self._build_headers(access_token)
            params = self._build_params(pbx_id, start_date, end_date, limit, offset)
            
            logger.info(f"Making API call for PBX {pbx_id} from {start_date} to {end_date}")
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"API call successful. Retrieved {len(data.get('results', []))} calls")
            
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request error: {str(e)}")
            return {}
        except Exception as e:
            logger.error(f"Error making API call: {str(e)}")
            return {}
    
    def _build_headers(self, access_token: str) -> Dict[str, str]:
        """Build HTTP headers for API requests"""
        return {
            "accept": "application/json; indent=4",
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
            "authorization": f"Bearer {access_token}",
            "origin": "https://app.mangovoice.com",
            "referer": "https://app.mangovoice.com/",
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors", 
            "sec-fetch-site": "same-site",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36",
            "x-mango-app": "web",
            "x-mango-app-version": self.app_version
        }
    
    def _build_params(self, pbx_id: str, start_date: str, end_date: str, 
                     limit: int, offset: int) -> Dict[str, any]:
        """Build query parameters for API requests"""
        return {
            "ordering": "-started_at",
            "types": "standard", 
            "started_after": start_date,
            "started_before": end_date,
            "pbx_ids": pbx_id,
            "limit": limit,
            "offset": offset
        }
    
    def get_yesterday_calls(self, access_token: str, pbx_id: str) -> Dict[str, any]:
        """
        Get calls for the previous 24-hour period (7 AM yesterday to 7 AM today)
        
        Args:
            access_token: Bearer token for authentication
            pbx_id: PBX ID to get calls for
            
        Returns:
            API response with calls from 7 AM yesterday to 7 AM today
        """
        try:
            start_date, end_date = self._calculate_yesterday_period()
            
            logger.info(f"Getting 24-hour calls from {start_date} to {end_date}")
            
            return self.make_api_call(access_token, pbx_id, start_date, end_date)
            
        except Exception as e:
            logger.error(f"Error getting 24-hour calls: {str(e)}")
            return {}
    
    def _calculate_yesterday_period(self) -> tuple[str, str]:
        """
        Calculate 24-hour period: 7 AM yesterday to 6:59:59.999 AM today
        
        Returns:
            Tuple of (start_date_iso, end_date_iso)
        """
        now = datetime.now()
        yesterday = now - timedelta(days=1)
        
        # Start: Yesterday at 7:00 AM
        start_date = yesterday.replace(hour=7, minute=0, second=0, microsecond=0)
        
        # End: Today at 6:59:59.999 AM  
        end_date = now.replace(hour=6, minute=59, second=59, microsecond=999000)
        
        # Format as ISO strings
        start_iso = start_date.strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-3] + "Z"
        end_iso = end_date.strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-3] + "Z"
        
        return start_iso, end_iso
    
    def get_calls_for_date_range(self, access_token: str, pbx_id: str, 
                                start_date: datetime, end_date: datetime) -> Dict[str, any]:
        """
        Get calls for a custom date range
        
        Args:
            access_token: Bearer token for authentication
            pbx_id: PBX ID to get calls for
            start_date: Start datetime
            end_date: End datetime
            
        Returns:
            API response with calls for the specified period
        """
        try:
            start_iso = start_date.strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-3] + "Z"
            end_iso = end_date.strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-3] + "Z"
            
            return self.make_api_call(access_token, pbx_id, start_iso, end_iso)
            
        except Exception as e:
            logger.error(f"Error getting calls for date range: {str(e)}")
            return {}
    
    def get_calls_with_pagination(self, access_token: str, pbx_id: str, 
                                 start_date: str, end_date: str, 
                                 max_calls: Optional[int] = None) -> Dict[str, any]:
        """
        Get all calls with automatic pagination
        
        Args:
            access_token: Bearer token for authentication
            pbx_id: PBX ID to get calls for  
            start_date: Start date in ISO format
            end_date: End date in ISO format
            max_calls: Maximum number of calls to retrieve (None for all)
            
        Returns:
            Combined API response with all calls
        """
        try:
            all_calls = []
            offset = 0
            limit = 1000
            
            while True:
                response = self.make_api_call(
                    access_token, pbx_id, start_date, end_date, limit, offset
                )
                
                if not response or 'results' not in response:
                    break
                
                calls = response['results']
                if not calls:
                    break
                
                all_calls.extend(calls)
                
                # Check if we've reached max_calls limit
                if max_calls and len(all_calls) >= max_calls:
                    all_calls = all_calls[:max_calls]
                    break
                
                # Check if there are more pages
                if len(calls) < limit:
                    break
                
                offset += limit
            
            # Return in same format as single API call
            return {
                'results': all_calls,
                'count': len(all_calls)
            }
            
        except Exception as e:
            logger.error(f"Error getting calls with pagination: {str(e)}")
            return {}
