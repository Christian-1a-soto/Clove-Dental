"""
Open Dental Data Extractor

Main orchestrator for Open Dental production KPI extraction:
1. Daily Doctor Production (breakdown by doctor)
2. Hygienist Production
3. Total Daily Production
"""

from datetime import datetime, date
from typing import Dict, Any, Optional, Union

from src.extractors.opendental.auth import OpenDentalAuth
from src.extractors.opendental.api import OpenDentalAPIClient
from src.extractors.opendental.processing import ProductionDataProcessor
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class OpenDentalExtractor:
    """
    Main extractor for Open Dental production KPIs
    
    Orchestrates authentication, API calls, and data processing
    for the 3 production KPIs specified by the client.
    """
    
    def __init__(self, developer_key: Optional[str] = None, customer_key: Optional[str] = None):
        """
        Initialize Open Dental extractor
        
        Args:
            developer_key: Open Dental developer key (optional, uses env if not provided)
            customer_key: Open Dental customer key (optional, uses env if not provided)
        """
        try:
            self.auth = OpenDentalAuth(developer_key, customer_key)
            self.api_client = OpenDentalAPIClient(self.auth)
            self.processor = ProductionDataProcessor()
            
            logger.info("Open Dental extractor initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Open Dental extractor: {e}")
            raise
    
    def validate_connection(self) -> bool:
        """
        Validate connection to Open Dental API
        
        Returns:
            bool: True if connection is working
        """
        try:
            logger.info("Validating Open Dental API connection")
            
            # Validate credentials
            if not self.auth.validate_credentials():
                logger.error("Credential validation failed")
                return False
            
            # Test API connection with a simple call
            providers = self.api_client.get_providers()
            
            if providers is not None:
                logger.info(f"Connection validated successfully: {len(providers)} providers found")
                return True
            else:
                logger.error("API connection test failed")
                return False
                
        except Exception as e:
            logger.error(f"Connection validation failed: {e}")
            return False
    
    def extract_production_data(self, target_date: Union[str, date]) -> Dict[str, Any]:
        """
        Extract and process production data for the specified date
        
        Args:
            target_date: Date to extract data for (YYYY-MM-DD string or date object)
            
        Returns:
            Dictionary containing processed production KPIs
        """
        try:
            # Convert date to string format
            if isinstance(target_date, date):
                date_str = target_date.strftime("%Y-%m-%d")
            else:
                date_str = str(target_date)
            
            logger.info(f"Starting Open Dental production extraction for {date_str}")
            
            # Extract raw data from API
            raw_data = self.api_client.get_production_data(target_date)
            
            if not raw_data:
                logger.warning("No raw data retrieved from Open Dental API")
                return self.processor._create_empty_summary(date_str)
            
            # Process raw data into KPIs
            processed_data = self.processor.process_production_data(raw_data, target_date)
            
            logger.info(f"Open Dental extraction completed successfully for {date_str}")
            return processed_data
            
        except Exception as e:
            logger.error(f"Open Dental extraction failed: {e}")
            raise
    
    def extract_daily_doctor_production(self, target_date: Union[str, date]) -> Dict[str, Any]:
        """
        Extract Daily Doctor Production (breakdown by doctor)
        
        Args:
            target_date: Date to extract data for
            
        Returns:
            Dictionary with doctor production breakdown
        """
        try:
            logger.info("Extracting Daily Doctor Production (breakdown by doctor)")
            
            processed_data = self.extract_production_data(target_date)
            
            # Extract doctor-specific data
            doctor_data = {
                "extraction_date": processed_data["extraction_date"],
                "kpi_name": "Daily Doctor Production",
                "office_summaries": []
            }
            
            for office_summary in processed_data["office_summaries"]:
                office_data = {
                    "office_name": office_summary.office_name,
                    "doctor_productions": office_summary.doctor_productions,
                    "total_doctor_production": office_summary.total_doctor_production,
                    "doctor_count": office_summary.doctor_count
                }
                doctor_data["office_summaries"].append(office_data)
            
            # Add company totals
            doctor_data["company_totals"] = {
                "total_doctor_production": processed_data["company_totals"]["total_doctor_production"],
                "total_doctors": processed_data["company_totals"]["total_doctors"]
            }
            
            logger.info("Daily Doctor Production extraction completed")
            return doctor_data
            
        except Exception as e:
            logger.error(f"Failed to extract Daily Doctor Production: {e}")
            raise
    
    def extract_hygienist_production(self, target_date: Union[str, date]) -> Dict[str, Any]:
        """
        Extract Hygienist Production
        
        Args:
            target_date: Date to extract data for
            
        Returns:
            Dictionary with hygienist production data
        """
        try:
            logger.info("Extracting Hygienist Production")
            
            processed_data = self.extract_production_data(target_date)
            
            # Extract hygienist-specific data
            hygienist_data = {
                "extraction_date": processed_data["extraction_date"],
                "kpi_name": "Hygienist Production", 
                "office_summaries": []
            }
            
            for office_summary in processed_data["office_summaries"]:
                office_data = {
                    "office_name": office_summary.office_name,
                    "hygienist_productions": office_summary.hygienist_productions,
                    "total_hygienist_production": office_summary.total_hygienist_production,
                    "hygienist_count": office_summary.hygienist_count
                }
                hygienist_data["office_summaries"].append(office_data)
            
            # Add company totals
            hygienist_data["company_totals"] = {
                "total_hygienist_production": processed_data["company_totals"]["total_hygienist_production"],
                "total_hygienists": processed_data["company_totals"]["total_hygienists"]
            }
            
            logger.info("Hygienist Production extraction completed")
            return hygienist_data
            
        except Exception as e:
            logger.error(f"Failed to extract Hygienist Production: {e}")
            raise
    
    def extract_total_daily_production(self, target_date: Union[str, date]) -> Dict[str, Any]:
        """
        Extract Total Daily Production
        
        Args:
            target_date: Date to extract data for
            
        Returns:
            Dictionary with total daily production data
        """
        try:
            logger.info("Extracting Total Daily Production")
            
            processed_data = self.extract_production_data(target_date)
            
            # Extract total production data
            total_data = {
                "extraction_date": processed_data["extraction_date"],
                "kpi_name": "Total Daily Production",
                "office_summaries": []
            }
            
            for office_summary in processed_data["office_summaries"]:
                office_data = {
                    "office_name": office_summary.office_name,
                    "total_daily_production": office_summary.total_daily_production,
                    "total_doctor_production": office_summary.total_doctor_production,
                    "total_hygienist_production": office_summary.total_hygienist_production,
                    "total_patient_count": office_summary.total_patient_count,
                    "total_procedure_count": office_summary.total_procedure_count
                }
                total_data["office_summaries"].append(office_data)
            
            # Add company totals
            total_data["company_totals"] = processed_data["company_totals"]
            
            logger.info("Total Daily Production extraction completed")
            return total_data
            
        except Exception as e:
            logger.error(f"Failed to extract Total Daily Production: {e}")
            raise
