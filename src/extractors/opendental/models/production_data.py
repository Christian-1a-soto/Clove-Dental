"""
Open Dental Production Data Models

Defines data structures for the 3 production KPIs:
1. Daily Doctor Production (breakdown by doctor)
2. Hygienist Production  
3. Total Daily Production
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List, Dict, Optional


@dataclass
class ProductionRecord:
    """Raw production record from Open Dental API"""
    record_id: str
    date: datetime
    provider_name: str
    provider_type: str  # "Doctor" or "Hygienist" 
    office_name: str
    production_amount: float
    patient_count: int
    procedure_codes: List[str]
    raw_data: Dict


@dataclass
class DoctorProduction:
    """Doctor production breakdown"""
    doctor_name: str
    office_name: str
    date: str
    production_amount: float
    patient_count: int
    procedure_count: int
    avg_production_per_patient: float


@dataclass 
class HygienistProduction:
    """Hygienist production summary"""
    hygienist_name: str
    office_name: str
    date: str
    production_amount: float
    patient_count: int
    procedure_count: int
    avg_production_per_patient: float


@dataclass
class ProductionSummary:
    """Daily production summary for office"""
    office_name: str
    date: str
    
    # Doctor Production (breakdown by doctor)
    doctor_productions: List[DoctorProduction]
    total_doctor_production: float
    doctor_count: int
    
    # Hygienist Production
    hygienist_productions: List[HygienistProduction]
    total_hygienist_production: float
    hygienist_count: int
    
    # Total Daily Production
    total_daily_production: float
    total_patient_count: int
    total_procedure_count: int
    
    # Audit data
    raw_records: List[ProductionRecord]
