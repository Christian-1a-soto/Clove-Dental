"""
Data processor for Mango Voice call data

Handles business logic, calculations, and data transformations
"""
from datetime import datetime
from typing import Dict, List
import pytz

from config.settings import OFFICE_HOURS
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class CallDataProcessor:
    """
    Processes raw call data into business metrics
    
    Responsibilities:
    - Apply business rules (office hours, PC team detection)
    - Calculate KPIs and answer rates
    - Prepare audit data
    - Transform raw API data into structured metrics
    """
    
    def __init__(self, timezone_name: str = 'America/Los_Angeles'):
        """
        Initialize data processor
        
        Args:
            timezone_name: Timezone for office hours calculations
        """
        self.timezone = pytz.timezone(timezone_name)
        self.office_start_hour = OFFICE_HOURS.get('start', 8)
        self.office_end_hour = OFFICE_HOURS.get('end', 18)
    
    def process_call_data(self, calls: List[Dict], office_name: str) -> Dict[str, any]:
        """
        Process raw call data into comprehensive KPIs for Mango Voice requirements
        
        Args:
            calls: List of call objects from API
            office_name: Name of the office for context
            
        Returns:
            Dictionary with all required Mango Voice metrics
        """
        try:
            logger.info(f"Processing {len(calls)} calls for {office_name}")
            
            # Initialize metrics structure
            metrics = self._initialize_metrics()
            metrics['total_calls'] = len(calls)
            
            # Process each call
            for call in calls:
                self._process_single_call(call, metrics)
            
            # Calculate derived metrics
            self._calculate_answer_rates(metrics)
            
            logger.info(f"Processed {office_name}: {metrics['total_calls']} calls, "
                       f"{metrics['missed_calls_within_hours']} missed during hours, "
                       f"{metrics['missed_calls_outside_hours']} missed outside hours")
                
            return metrics
            
        except Exception as e:
            logger.error(f"Error processing call data for {office_name}: {str(e)}")
            return {}
    
    def _initialize_metrics(self) -> Dict[str, any]:
        """Initialize metrics dictionary with default values"""
        return {
            # Basic counts
            'total_calls': 0,
            'inbound_calls': 0,
            'outbound_calls': 0,
            'inbound_answered': 0,
            'missed_calls': 0,
            
            # Office hours breakdown
            'missed_calls_within_hours': 0,
            'missed_calls_outside_hours': 0,
            'inbound_calls_within_hours': 0,
            'inbound_answered_within_hours': 0,
            
            # Patient Care Team specific
            'pc_team_total_calls': 0,
            'pc_team_inbound_calls': 0,
            'pc_team_outbound_calls': 0,
            'pc_team_answered_inbound': 0,
            'pc_team_missed_calls': 0,
            
            # Answer rates (calculated later)
            'inbound_answer_rate': 0.0,
            'inbound_answer_rate_within_hours': 0.0,
            'pc_team_inbound_answer_rate': 0.0,
            
            # Audit data
            'calls_for_audit': []
        }
    
    def _process_single_call(self, call: Dict, metrics: Dict) -> None:
        """Process a single call and update metrics"""
        direction = call.get('direction', '')
        is_missed = call.get('is_missed', False)
        started_at = call.get('started_at', '')
        
        # Apply business rules
        within_office_hours = self.is_within_office_hours(started_at)
        is_pc_call = self.is_patient_care_team_call(call)
        
        # Update basic counts
        self._update_basic_counts(direction, is_missed, within_office_hours, metrics)
        
        # Update PC Team metrics
        if is_pc_call:
            self._update_pc_team_metrics(direction, is_missed, metrics)
        
        # Collect audit data
        audit_data = self._create_audit_record(call, within_office_hours, is_pc_call)
        metrics['calls_for_audit'].append(audit_data)
    
    def _update_basic_counts(self, direction: str, is_missed: bool, 
                           within_office_hours: bool, metrics: Dict) -> None:
        """Update basic call counts and missed call breakdown"""
        if direction == 'inbound':
            metrics['inbound_calls'] += 1
            if within_office_hours:
                metrics['inbound_calls_within_hours'] += 1
            
            if not is_missed:
                metrics['inbound_answered'] += 1
                if within_office_hours:
                    metrics['inbound_answered_within_hours'] += 1
                    
        elif direction == 'outbound':
            metrics['outbound_calls'] += 1
        
        # Missed calls breakdown
        if is_missed:
            metrics['missed_calls'] += 1
            if within_office_hours:
                metrics['missed_calls_within_hours'] += 1
            else:
                metrics['missed_calls_outside_hours'] += 1
    
    def _update_pc_team_metrics(self, direction: str, is_missed: bool, metrics: Dict) -> None:
        """Update Patient Care Team specific metrics"""
        metrics['pc_team_total_calls'] += 1
        
        if direction == 'inbound':
            metrics['pc_team_inbound_calls'] += 1
            if not is_missed:
                metrics['pc_team_answered_inbound'] += 1
        elif direction == 'outbound':
            metrics['pc_team_outbound_calls'] += 1
        
        if is_missed:
            metrics['pc_team_missed_calls'] += 1
    
    def _create_audit_record(self, call: Dict, within_office_hours: bool, 
                           is_pc_call: bool) -> Dict:
        """Create audit record for a single call"""
        return {
            'call_id': call.get('id', ''),
            'timestamp': call.get('started_at', ''),
            'direction': call.get('direction', ''),
            'is_missed': call.get('is_missed', False),
            'within_office_hours': within_office_hours,
            'is_pc_team': is_pc_call,
            'duration': call.get('duration_in_seconds', 0),
            'from_number': call.get('from', {}).get('formatted', ''),
            'to_number': call.get('to', {}).get('formatted', ''),
            'status': call.get('status', '')
        }
    
    def _calculate_answer_rates(self, metrics: Dict) -> None:
        """Calculate answer rate percentages"""
        # Overall inbound answer rate
        if metrics['inbound_calls'] > 0:
            metrics['inbound_answer_rate'] = round(
                (metrics['inbound_answered'] / metrics['inbound_calls']) * 100, 2
            )
        
        # Within hours answer rate
        if metrics['inbound_calls_within_hours'] > 0:
            metrics['inbound_answer_rate_within_hours'] = round(
                (metrics['inbound_answered_within_hours'] / metrics['inbound_calls_within_hours']) * 100, 2
            )
        
        # PC Team answer rate
        if metrics['pc_team_inbound_calls'] > 0:
            metrics['pc_team_inbound_answer_rate'] = round(
                (metrics['pc_team_answered_inbound'] / metrics['pc_team_inbound_calls']) * 100, 2
            )
    
    def is_within_office_hours(self, call_timestamp: str) -> bool:
        """
        Check if a call occurred during office hours
        
        Args:
            call_timestamp: ISO timestamp string from API
            
        Returns:
            True if within office hours, False otherwise
        """
        try:
            # Parse the timestamp (assumed to be in UTC)
            dt = datetime.fromisoformat(call_timestamp.replace('Z', '+00:00'))
            
            # Convert to local timezone
            local_time = dt.astimezone(self.timezone)
            
            # Check if it's within office hours
            hour = local_time.hour
            return self.office_start_hour <= hour < self.office_end_hour
            
        except Exception as e:
            logger.error(f"Error checking office hours for {call_timestamp}: {str(e)}")
            return True  # Default to office hours if parsing fails
    
    def is_patient_care_team_call(self, call: Dict) -> bool:
        """
        Determine if a call is related to Patient Care Team
        
        Args:
            call: Call object from API
            
        Returns:
            True if it's a PC Team call, False otherwise
        """
        try:
            # Check PBX name
            pbx_info = call.get('pbx', {})
            pbx_name = pbx_info.get('name', '').lower()
            
            if 'patient care' in pbx_name:
                return True
            
            # Additional logic could be added here:
            # - Check phone numbers or extensions
            # - Check call routing patterns
            # - Check user assignments
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking PC team call: {str(e)}")
            return False
    
    def calculate_company_totals(self, office_metrics: Dict[str, Dict]) -> Dict[str, any]:
        """
        Calculate company-wide totals from individual office metrics
        
        Args:
            office_metrics: Dictionary mapping office names to their metrics
            
        Returns:
            Dictionary with company-wide aggregated metrics
        """
        try:
            totals = self._initialize_metrics()
            totals['total_calls'] = 0  # Will be calculated
            
            # Aggregate all metrics
            for office_name, metrics in office_metrics.items():
                for key in totals.keys():
                    if key == 'calls_for_audit':
                        # Combine audit records
                        totals[key].extend(metrics.get(key, []))
                    elif isinstance(totals[key], (int, float)) and key.endswith('_rate'):
                        # Skip rates - will be recalculated
                        continue
                    elif isinstance(totals[key], (int, float)):
                        # Sum numerical values
                        totals[key] += metrics.get(key, 0)
            
            # Recalculate company-wide answer rates
            self._calculate_answer_rates(totals)
            
            logger.info(f"Calculated company totals: {totals['total_calls']} total calls, "
                       f"{totals['inbound_answer_rate']}% overall answer rate")
            
            return totals
            
        except Exception as e:
            logger.error(f"Error calculating company totals: {str(e)}")
            return self._initialize_metrics()
