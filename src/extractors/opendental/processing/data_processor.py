"""
Open Dental Production Data Processor

Processes raw Open Dental API data into the 3 production KPIs:
1. Daily Doctor Production (breakdown by doctor)
2. Hygienist Production
3. Total Daily Production
"""

from datetime import datetime, date
from typing import Dict, List, Optional, Union, Any
from collections import defaultdict
from dataclasses import dataclass

from src.extractors.opendental.models import (
    ProductionRecord,
    DoctorProduction,
    HygienistProduction, 
    ProductionSummary
)
from config.settings import OPEN_DENTAL_OFFICE_MAPPING

from src.utils.logger import setup_logger

@dataclass
class ClinicFinancialSummary:
    """Financial summary for a clinic (matching reference image structure)"""
    clinic_name: str
    date: str
    production: float
    adjustments: float
    write_offs: float
    patient_income: float
    insurance_income: float

logger = setup_logger(__name__)


class ProductionDataProcessor:
    """Process Open Dental raw data into production KPIs"""
    
    def __init__(self):
        """Initialize processor"""
        self.office_mapping = OPEN_DENTAL_OFFICE_MAPPING
        logger.info("Initialized Open Dental production data processor")
    
    def _extract_provider_type(self, provider_data: Dict) -> str:
        """
        Determine if provider is Doctor or Hygienist based on API data
        
        Args:
            provider_data: Provider record from Open Dental API
            
        Returns:
            "Doctor" or "Hygienist"
        """
        try:
            # According to API spec, IsSecondary="True" indicates hygienist
            is_secondary = provider_data.get("IsSecondary", "False")
            if is_secondary == "True":
                return "Hygienist"
            
            # Check name indicators as backup
            fname = provider_data.get("FName", "").lower()
            lname = provider_data.get("LName", "").lower()
            name_combined = f"{fname} {lname}"
            
            hygienist_indicators = ["hygienist", "rdh", "dental hygienist", "hyg"]
            if any(indicator in name_combined for indicator in hygienist_indicators):
                return "Hygienist"
            
            # Default to Doctor
            return "Doctor"
            
        except Exception as e:
            logger.warning(f"Could not determine provider type: {e}")
            return "Doctor"  # Default assumption
    
    def _extract_office_name(self, record: Dict) -> str:
        """
        Extract and map office name from record
        
        Args:
            record: API record with office information
            
        Returns:
            Standardized office name
        """
        try:
            # Try different fields that might contain office info in Open Dental
            office_fields = ["ClinicNum", "Op", "office", "location", "site", "clinic", "facility"]
            
            for field in office_fields:
                if field in record and record[field]:
                    raw_office = str(record[field])
                    
                    # For ClinicNum or Op, these might be numeric IDs
                    # Map common clinic numbers to office names
                    if field in ["ClinicNum", "Op"]:
                        clinic_mapping = {
                            "1": "Beverly Hills",
                            "2": "Camarillo", 
                            "3": "Encino",
                            "4": "Hillview",
                            "5": "Marin",
                            "6": "Riverpark",
                            "7": "Santa Monica",
                            "8": "Sherman Oaks"
                        }
                        
                        clinic_name = clinic_mapping.get(raw_office)
                        if clinic_name and clinic_name in self.office_mapping:
                            return self.office_mapping[clinic_name]
                    
                    # Map to standardized name
                    for od_name, display_name in self.office_mapping.items():
                        if od_name.lower() in raw_office.lower():
                            return display_name
                    
                    return f"Office {raw_office}"
            
            # Default if no office found
            return "Unknown Office"
            
        except Exception as e:
            logger.warning(f"Could not extract office name: {e}")
            return "Unknown Office"
    
    def _extract_production_amount(self, procedure_record: Dict) -> float:
        """
        Extract production amount from procedure log record
        
        Args:
            procedure_record: Procedure log record from Open Dental API
            
        Returns:
            Production amount as float
        """
        try:
            # According to API spec, ProcFee contains the production amount
            proc_fee = procedure_record.get("ProcFee", "0.00")
            
            if proc_fee:
                try:
                    amount = float(proc_fee)
                    if amount > 0:  # Only positive amounts are valid production
                        return amount
                except (ValueError, TypeError):
                    pass
            
            return 0.0
            
        except Exception as e:
            logger.warning(f"Could not extract production amount: {e}")
            return 0.0
    
    def _create_production_records(self, raw_data: Dict[str, List[Dict]], target_date: str) -> List[ProductionRecord]:
        """
        Convert raw API data into structured ProductionRecord objects using corrected financial structure
        
        Args:
            raw_data: Raw data from Open Dental API (production_procedures, providers, etc.)
            target_date: Target date for processing
            
        Returns:
            List of ProductionRecord objects
        """
        try:
            records = []
            
            # Create provider mapping from providers endpoint data
            provider_map = {}
            provider_types = {}
            
            for provider in raw_data.get("providers", []):
                prov_num = provider.get('ProvNum')
                fname = provider.get('FName', '')
                lname = provider.get('LName', '')
                abbr = provider.get('Abbr', '')
                
                if prov_num:
                    full_name = f"Dr. {fname} {lname}".strip() if fname or lname else f"Provider {abbr}"
                    provider_map[str(prov_num)] = full_name
                    provider_types[str(prov_num)] = self._extract_provider_type(provider)
            
            # Process production procedures from corrected SQL query
            for procedure in raw_data.get("production_procedures", []):
                try:
                    # Calculate production amount using BaseUnits and UnitQty
                    proc_fee = float(procedure.get("ProcFee", 0))
                    base_units = float(procedure.get("BaseUnits", 0) or 0)
                    unit_qty = float(procedure.get("UnitQty", 0) or 0)
                    production_amount = proc_fee * (base_units + unit_qty)
                    
                    if production_amount <= 0:
                        continue
                    
                    # Extract provider information using correct mapping
                    prov_num = str(procedure.get("ProvNum", ""))
                    provider_name = provider_map.get(prov_num, f"Provider {prov_num}")
                    provider_type = provider_types.get(prov_num, "Doctor")
                    
                    # Extract clinic/office information from corrected query
                    clinic_name = procedure.get("Clinic", "Unknown Clinic")
                    
                    # Map clinic names to standardized office names
                    office_name = clinic_name
                    for od_name, display_name in self.office_mapping.items():
                        if od_name.lower() in clinic_name.lower():
                            office_name = display_name
                            break
                    
                    record = ProductionRecord(
                        record_id=procedure.get("ProcNum", "unknown"),
                        date=datetime.strptime(target_date, "%Y-%m-%d"),
                        provider_name=provider_name,
                        provider_type=provider_type,
                        office_name=office_name,
                        production_amount=production_amount,
                        patient_count=1,  # Each procedure typically represents one patient visit
                        procedure_codes=[],  # Would need additional query for procedure codes
                        raw_data=procedure
                    )
                    
                    records.append(record)
                    
                except Exception as e:
                    logger.warning(f"Could not process procedure record: {e}")
                    continue
            
            logger.info(f"Created {len(records)} production records for {target_date}")
            
            if len(records) == 0:
                logger.warning("No production records created - showing available data structure")
                logger.info(f"Available data keys: {list(raw_data.keys())}")
                for key, data_list in raw_data.items():
                    if isinstance(data_list, list) and len(data_list) > 0:
                        logger.info(f"{key} sample keys: {list(data_list[0].keys())[:10]}")
                        # Show sample of procedure data structure
                        if key == "production_procedures" and len(data_list) > 0:
                            sample = data_list[0]
                            logger.info(f"Sample procedure: ProcFee={sample.get('ProcFee')}, ProvNum={sample.get('ProvNum')}, Clinic={sample.get('Clinic')}")
            
            return records
            
        except Exception as e:
            logger.error(f"Failed to create production records: {e}")
            return []
    
    def _calculate_doctor_productions(self, records: List[ProductionRecord], target_date: str) -> List[DoctorProduction]:
        """
        Calculate doctor production breakdown
        
        Args:
            records: List of production records
            target_date: Target date string
            
        Returns:
            List of DoctorProduction objects
        """
        try:
            doctor_records = [r for r in records if r.provider_type == "Doctor"]
            doctor_groups = defaultdict(list)
            
            # Group by doctor and office
            for record in doctor_records:
                key = (record.provider_name, record.office_name)
                doctor_groups[key].append(record)
            
            doctor_productions = []
            
            for (doctor_name, office_name), doctor_recs in doctor_groups.items():
                total_production = sum(r.production_amount for r in doctor_recs)
                patient_count = sum(r.patient_count for r in doctor_recs)
                procedure_count = sum(len(r.procedure_codes) for r in doctor_recs)
                
                avg_per_patient = total_production / patient_count if patient_count > 0 else 0.0
                
                doctor_prod = DoctorProduction(
                    doctor_name=doctor_name,
                    office_name=office_name,
                    date=target_date,
                    production_amount=total_production,
                    patient_count=patient_count,
                    procedure_count=procedure_count,
                    avg_production_per_patient=avg_per_patient
                )
                
                doctor_productions.append(doctor_prod)
            
            logger.info(f"Calculated production for {len(doctor_productions)} doctors")
            return doctor_productions
            
        except Exception as e:
            logger.error(f"Failed to calculate doctor productions: {e}")
            return []
    
    def _calculate_hygienist_productions(self, records: List[ProductionRecord], target_date: str) -> List[HygienistProduction]:
        """
        Calculate hygienist production
        
        Args:
            records: List of production records
            target_date: Target date string
            
        Returns:
            List of HygienistProduction objects
        """
        try:
            hygienist_records = [r for r in records if r.provider_type == "Hygienist"]
            hygienist_groups = defaultdict(list)
            
            # Group by hygienist and office
            for record in hygienist_records:
                key = (record.provider_name, record.office_name)
                hygienist_groups[key].append(record)
            
            hygienist_productions = []
            
            for (hygienist_name, office_name), hyg_recs in hygienist_groups.items():
                total_production = sum(r.production_amount for r in hyg_recs)
                patient_count = sum(r.patient_count for r in hyg_recs)
                procedure_count = sum(len(r.procedure_codes) for r in hyg_recs)
                
                avg_per_patient = total_production / patient_count if patient_count > 0 else 0.0
                
                hygienist_prod = HygienistProduction(
                    hygienist_name=hygienist_name,
                    office_name=office_name,
                    date=target_date,
                    production_amount=total_production,
                    patient_count=patient_count,
                    procedure_count=procedure_count,
                    avg_production_per_patient=avg_per_patient
                )
                
                hygienist_productions.append(hygienist_prod)
            
            logger.info(f"Calculated production for {len(hygienist_productions)} hygienists")
            return hygienist_productions
            
        except Exception as e:
            logger.error(f"Failed to calculate hygienist productions: {e}")
            return []
    
    def _create_clinic_financial_summaries(self, raw_data: Dict[str, Any], target_date: str) -> List[ClinicFinancialSummary]:
        """
        Create clinic-level financial summaries (matching reference image structure)
        
        Args:
            raw_data: Raw data with production_procedures, patient_payments, insurance_payments, adjustments
            target_date: Target date string
            
        Returns:
            List of ClinicFinancialSummary objects
        """
        try:
            clinic_data = {}
            
            # Aggregate production by clinic (data is already aggregated from SQL query)
            for proc in raw_data.get("production_procedures", []):
                clinic_name = proc.get('Clinic', 'Unknown Clinic')
                if clinic_name not in clinic_data:
                    clinic_data[clinic_name] = {
                        'production': 0,
                        'adjustments': 0,
                        'write_offs': 0,
                        'patient_income': 0,
                        'insurance_income': 0
                    }
                
                # Production is already aggregated in SQL query
                production = float(proc.get("Production", 0) or 0)
                clinic_data[clinic_name]['production'] += production
            
            # Aggregate write-offs by clinic (from separate batched data)
            for writeoff in raw_data.get("writeoffs", []):
                clinic_name = writeoff.get('Clinic', 'Unknown Clinic')
                if clinic_name not in clinic_data:
                    clinic_data[clinic_name] = {
                        'production': 0,
                        'adjustments': 0,
                        'write_offs': 0,
                        'patient_income': 0,
                        'insurance_income': 0
                    }
                
                # Aggregate individual write-off amounts
                writeoff_amount = float(writeoff.get("WriteOff", 0) or 0)
                clinic_data[clinic_name]['write_offs'] += writeoff_amount
            
            # Aggregate patient payments by clinic (data already aggregated from SQL query)
            for payment in raw_data.get("patient_payments", []):
                clinic_name = payment.get('Clinic', 'Unknown Clinic')
                if clinic_name not in clinic_data:
                    clinic_data[clinic_name] = {
                        'production': 0,
                        'adjustments': 0,
                        'write_offs': 0,
                        'patient_income': 0,
                        'insurance_income': 0
                    }
                clinic_data[clinic_name]['patient_income'] += float(payment.get('PatientIncome', 0) or 0)
            
            # Aggregate insurance payments by clinic (data already aggregated from SQL query)
            for payment in raw_data.get("insurance_payments", []):
                clinic_name = payment.get('Clinic', 'Unknown Clinic')
                if clinic_name not in clinic_data:
                    clinic_data[clinic_name] = {
                        'production': 0,
                        'adjustments': 0,
                        'write_offs': 0,
                        'patient_income': 0,
                        'insurance_income': 0
                    }
                clinic_data[clinic_name]['insurance_income'] += float(payment.get('InsuranceIncome', 0) or 0)
            
            # Aggregate adjustments by clinic (data already aggregated from SQL query)
            for adj in raw_data.get("adjustments", []):
                clinic_name = adj.get('Clinic', 'Unknown Clinic')
                if clinic_name not in clinic_data:
                    clinic_data[clinic_name] = {
                        'production': 0,
                        'adjustments': 0,
                        'write_offs': 0,
                        'patient_income': 0,
                        'insurance_income': 0
                    }
                clinic_data[clinic_name]['adjustments'] += float(adj.get('Adjustments', 0) or 0)
            
            # Create ClinicFinancialSummary objects
            summaries = []
            for clinic_name, data in clinic_data.items():
                summary = ClinicFinancialSummary(
                    clinic_name=clinic_name,
                    date=target_date,
                    production=data['production'],
                    adjustments=data['adjustments'],
                    write_offs=data['write_offs'],
                    patient_income=data['patient_income'],
                    insurance_income=data['insurance_income']
                )
                summaries.append(summary)
            
            logger.info(f"Created financial summaries for {len(summaries)} clinics")
            return summaries
            
        except Exception as e:
            logger.error(f"Failed to create clinic financial summaries: {e}")
            return []

    def _create_production_records_from_financial(self, raw_data: Dict[str, Any], clinic_summaries: List[ClinicFinancialSummary], target_date: str) -> List[ProductionRecord]:
        """
        Create simplified production records from financial summaries for KPI breakdown
        """
        try:
            records = []
            
            # Create basic production records from clinic financial data
            for clinic_summary in clinic_summaries:
                if clinic_summary.production > 0:
                    record = ProductionRecord(
                        record_id=f"clinic_{clinic_summary.clinic_name}",
                        date=datetime.strptime(target_date, "%Y-%m-%d"),
                        provider_name="Multiple Providers",  # We'll get specific providers from raw data if needed
                        provider_type="Doctor",  # Default for aggregated data
                        office_name=clinic_summary.clinic_name,
                        production_amount=clinic_summary.production,
                        patient_count=1,  # Simplified for aggregated data
                        procedure_codes=[],
                        raw_data={"clinic_summary": clinic_summary}
                    )
                    records.append(record)
            
            logger.info(f"Created {len(records)} simplified production records from financial data")
            return records
            
        except Exception as e:
            logger.error(f"Failed to create production records from financial data: {e}")
            return []

    def _calculate_doctor_productions_from_financial(self, clinic_summaries: List[ClinicFinancialSummary], target_date: str) -> List[DoctorProduction]:
        """
        Calculate doctor productions from provider-level production data
        """
        try:
            doctor_productions = []
            
            # Get provider-level production data from raw_data
            if hasattr(self, '_temp_raw_data'):
                raw_data = self._temp_raw_data
                
                for proc in raw_data.get("production_procedures", []):
                    is_secondary = proc.get("IsSecondary", "False")
                    if is_secondary != "True":  # Doctor (not hygienist)
                        fname = proc.get("FName", "")
                        lname = proc.get("LName", "")
                        abbr = proc.get("Abbr", "")
                        clinic = proc.get("Clinic", "Unknown")
                        production = float(proc.get("Production", 0) or 0)
                        
                        if production > 0:
                            # Create doctor name
                            if fname or lname:
                                doctor_name = f"{fname} {lname}".strip()
                            else:
                                doctor_name = abbr or "Unknown Doctor"
                            
                            doctor_prod = DoctorProduction(
                                doctor_name=doctor_name,
                                office_name=clinic,
                                date=target_date,
                                production_amount=production,
                                patient_count=1,  # Simplified - could be enhanced with actual patient count
                                procedure_count=1,  # Simplified - could be enhanced with actual procedure count
                                avg_production_per_patient=production
                            )
                            doctor_productions.append(doctor_prod)
            
            logger.info(f"Calculated production for {len(doctor_productions)} individual doctors from provider data")
            return doctor_productions
            
        except Exception as e:
            logger.error(f"Failed to calculate doctor productions from provider data: {e}")
            return []

    def _calculate_hygienist_productions_from_financial(self, clinic_summaries: List[ClinicFinancialSummary], target_date: str) -> List[HygienistProduction]:
        """
        Calculate hygienist productions from provider-level production data
        """
        try:
            hygienist_productions = []
            
            # Get provider-level production data from raw_data
            if hasattr(self, '_temp_raw_data'):
                raw_data = self._temp_raw_data
                
                for proc in raw_data.get("production_procedures", []):
                    is_secondary = proc.get("IsSecondary", "False")
                    if is_secondary == "True":  # Hygienist
                        fname = proc.get("FName", "")
                        lname = proc.get("LName", "")
                        abbr = proc.get("Abbr", "")
                        clinic = proc.get("Clinic", "Unknown")
                        production = float(proc.get("Production", 0) or 0)
                        
                        if production > 0:
                            # Create hygienist name
                            if fname or lname:
                                hygienist_name = f"{fname} {lname}".strip()
                            else:
                                hygienist_name = abbr or "Unknown Hygienist"
                            
                            hygienist_prod = HygienistProduction(
                                hygienist_name=hygienist_name,
                                office_name=clinic,
                                date=target_date,
                                production_amount=production,
                                patient_count=1,  # Simplified - could be enhanced with actual patient count
                                procedure_count=1,  # Simplified - could be enhanced with actual procedure count
                                avg_production_per_patient=production
                            )
                            hygienist_productions.append(hygienist_prod)
            
            logger.info(f"Calculated production for {len(hygienist_productions)} individual hygienists from provider data")
            return hygienist_productions
            
        except Exception as e:
            logger.error(f"Failed to calculate hygienist productions from provider data: {e}")
            return []

    def process_production_data(self, raw_data: Dict[str, Any], target_date: Union[str, date]) -> Dict[str, Any]:
        """
        Process raw Open Dental data into production KPIs
        
        Args:
            raw_data: Raw data from Open Dental API
            target_date: Target date for processing
            
        Returns:
            Processed data with the 3 production KPIs
        """
        try:
            # Convert date to string
            if isinstance(target_date, date):
                date_str = target_date.strftime("%Y-%m-%d")
            else:
                date_str = str(target_date)
            
            logger.info(f"Processing Open Dental production data for {date_str}")
            
            # Store raw_data temporarily for provider-level calculations
            self._temp_raw_data = raw_data
            
            # Create clinic financial summaries (matching reference image) - PRIMARY DATA SOURCE
            clinic_financial_summaries = self._create_clinic_financial_summaries(raw_data, date_str)
            
            if not clinic_financial_summaries:
                logger.warning("No financial data found to process")
                return self._create_empty_summary(date_str)
            
            # Create production records for KPI breakdown (secondary)
            production_records = self._create_production_records_from_financial(raw_data, clinic_financial_summaries, date_str)
            
            # Calculate the 3 KPIs from financial data
            doctor_productions = self._calculate_doctor_productions_from_financial(clinic_financial_summaries, date_str)
            hygienist_productions = self._calculate_hygienist_productions_from_financial(clinic_financial_summaries, date_str)
            
            # Calculate totals for each office
            office_summaries = defaultdict(lambda: {
                "doctor_productions": [],
                "hygienist_productions": [],
                "total_doctor_production": 0.0,
                "total_hygienist_production": 0.0,
                "total_daily_production": 0.0,
                "raw_records": []
            })
            
            # Group by office
            for doc_prod in doctor_productions:
                office_summaries[doc_prod.office_name]["doctor_productions"].append(doc_prod)
                office_summaries[doc_prod.office_name]["total_doctor_production"] += doc_prod.production_amount
            
            for hyg_prod in hygienist_productions:
                office_summaries[hyg_prod.office_name]["hygienist_productions"].append(hyg_prod)
                office_summaries[hyg_prod.office_name]["total_hygienist_production"] += hyg_prod.production_amount
            
            # Add raw records to office summaries
            for record in production_records:
                office_summaries[record.office_name]["raw_records"].append(record)
            
            # Create ProductionSummary objects
            summaries = []
            for office_name, office_data in office_summaries.items():
                total_daily = office_data["total_doctor_production"] + office_data["total_hygienist_production"]
                office_data["total_daily_production"] = total_daily
                
                summary = ProductionSummary(
                    office_name=office_name,
                    date=date_str,
                    doctor_productions=office_data["doctor_productions"],
                    total_doctor_production=office_data["total_doctor_production"],
                    doctor_count=len(office_data["doctor_productions"]),
                    hygienist_productions=office_data["hygienist_productions"],
                    total_hygienist_production=office_data["total_hygienist_production"],
                    hygienist_count=len(office_data["hygienist_productions"]),
                    total_daily_production=total_daily,
                    total_patient_count=sum(r.patient_count for r in office_data["raw_records"]),
                    total_procedure_count=sum(len(r.procedure_codes) for r in office_data["raw_records"]),
                    raw_records=office_data["raw_records"]
                )
                summaries.append(summary)
            
            # Calculate company totals
            company_totals = {
                "total_doctor_production": sum(s.total_doctor_production for s in summaries),
                "total_hygienist_production": sum(s.total_hygienist_production for s in summaries),
                "total_daily_production": sum(s.total_daily_production for s in summaries),
                "total_offices": len(summaries),
                "total_doctors": sum(s.doctor_count for s in summaries),
                "total_hygienists": sum(s.hygienist_count for s in summaries),
                "total_patients": sum(s.total_patient_count for s in summaries),
                "total_procedures": sum(s.total_procedure_count for s in summaries)
            }
            
            processed_data = {
                "extraction_date": date_str,
                "extraction_timestamp": datetime.now().isoformat(),
                "office_summaries": summaries,
                "company_totals": company_totals,
                "clinic_financial_summaries": clinic_financial_summaries,
                "raw_data_summary": {
                    "production_procedures_count": len(raw_data.get("production_procedures", [])),
                    "patient_payments_count": len(raw_data.get("patient_payments", [])),
                    "insurance_payments_count": len(raw_data.get("insurance_payments", [])),
                    "adjustments_count": len(raw_data.get("adjustments", [])),
                    "providers_count": len(raw_data.get("providers", []))
                }
            }
            
            logger.info(f"Successfully processed Open Dental production data: ${company_totals['total_daily_production']:,.2f} total production")
            return processed_data
            
        except Exception as e:
            logger.error(f"Failed to process production data: {e}")
            raise
    
    def _create_empty_summary(self, date_str: str) -> Dict[str, Any]:
        """Create empty summary when no data available"""
        return {
            "extraction_date": date_str,
            "extraction_timestamp": datetime.now().isoformat(),
            "office_summaries": [],
            "company_totals": {
                "total_doctor_production": 0.0,
                "total_hygienist_production": 0.0,
                "total_daily_production": 0.0,
                "total_offices": 0,
                "total_doctors": 0,
                "total_hygienists": 0,
                "total_patients": 0,
                "total_procedures": 0
            },
            "raw_data_summary": {
                "appointments_count": 0,
                "procedures_count": 0,
                "payments_count": 0,
                "providers_count": 0
            }
        }
