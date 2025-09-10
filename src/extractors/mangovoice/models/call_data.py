"""
Data models for call data structures

Provides type definitions and data classes for call metrics and audit records
"""
from dataclasses import dataclass
from typing import List, Optional, Dict, Any


@dataclass
class AuditRecord:
    """Single call audit record"""
    call_id: str
    timestamp: str
    direction: str
    is_missed: bool
    within_office_hours: bool
    is_pc_team: bool
    duration: int
    from_number: str
    to_number: str
    status: str


@dataclass 
class CallMetrics:
    """Call metrics for an office"""
    # Basic counts
    total_calls: int = 0
    inbound_calls: int = 0
    outbound_calls: int = 0
    inbound_answered: int = 0
    missed_calls: int = 0
    
    # Office hours breakdown
    missed_calls_within_hours: int = 0
    missed_calls_outside_hours: int = 0
    inbound_calls_within_hours: int = 0
    inbound_answered_within_hours: int = 0
    
    # Patient Care Team specific
    pc_team_total_calls: int = 0
    pc_team_inbound_calls: int = 0
    pc_team_outbound_calls: int = 0
    pc_team_answered_inbound: int = 0
    pc_team_missed_calls: int = 0
    
    # Answer rates
    inbound_answer_rate: float = 0.0
    inbound_answer_rate_within_hours: float = 0.0
    pc_team_inbound_answer_rate: float = 0.0
    
    # Audit data
    calls_for_audit: List[AuditRecord] = None
    
    def __post_init__(self):
        if self.calls_for_audit is None:
            self.calls_for_audit = []


@dataclass
class OfficeData:
    """Complete office data including raw calls and processed metrics"""
    office_name: str
    pbx_id: str
    raw_calls: List[Dict[str, Any]]
    metrics: CallMetrics
    call_count: int
    
    @classmethod
    def create(cls, office_name: str, pbx_id: str, raw_calls: List[Dict], 
               metrics: Dict[str, Any]) -> 'OfficeData':
        """
        Create OfficeData from raw data
        
        Args:
            office_name: Name of the office
            pbx_id: PBX identifier
            raw_calls: Raw call data from API
            metrics: Processed metrics dictionary
            
        Returns:
            OfficeData instance
        """
        # Convert audit records to AuditRecord objects
        audit_records = []
        for record in metrics.get('calls_for_audit', []):
            if isinstance(record, dict):
                audit_records.append(AuditRecord(**record))
            else:
                audit_records.append(record)
        
        # Create CallMetrics object
        call_metrics = CallMetrics(
            total_calls=metrics.get('total_calls', 0),
            inbound_calls=metrics.get('inbound_calls', 0),
            outbound_calls=metrics.get('outbound_calls', 0),
            inbound_answered=metrics.get('inbound_answered', 0),
            missed_calls=metrics.get('missed_calls', 0),
            missed_calls_within_hours=metrics.get('missed_calls_within_hours', 0),
            missed_calls_outside_hours=metrics.get('missed_calls_outside_hours', 0),
            inbound_calls_within_hours=metrics.get('inbound_calls_within_hours', 0),
            inbound_answered_within_hours=metrics.get('inbound_answered_within_hours', 0),
            pc_team_total_calls=metrics.get('pc_team_total_calls', 0),
            pc_team_inbound_calls=metrics.get('pc_team_inbound_calls', 0),
            pc_team_outbound_calls=metrics.get('pc_team_outbound_calls', 0),
            pc_team_answered_inbound=metrics.get('pc_team_answered_inbound', 0),
            pc_team_missed_calls=metrics.get('pc_team_missed_calls', 0),
            inbound_answer_rate=metrics.get('inbound_answer_rate', 0.0),
            inbound_answer_rate_within_hours=metrics.get('inbound_answer_rate_within_hours', 0.0),
            pc_team_inbound_answer_rate=metrics.get('pc_team_inbound_answer_rate', 0.0),
            calls_for_audit=audit_records
        )
        
        return cls(
            office_name=office_name,
            pbx_id=pbx_id,
            raw_calls=raw_calls,
            metrics=call_metrics,
            call_count=len(raw_calls)
        )
