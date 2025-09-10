"""
Open Dental Production KPI Extraction Script

Automated extraction of Open Dental production data for the 3 specified KPIs:
1. Daily Doctor Production (breakdown by doctor)
2. Hygienist Production  
3. Total Daily Production

OUTPUTS:
- Raw data: data/raw/opendental/YYYY-MM-DD.json
- KPI Summary: data/processed/opendental/summary/YYYY-MM-DD.csv
- Audit data: data/processed/opendental/audit/YYYY-MM-DD.csv

Usage:
    python scripts/run_open_dental_api.py
    python scripts/run_open_dental_api.py --date 2025-09-01
"""

import sys
import json
import pandas as pd
from datetime import datetime, date, timedelta
from pathlib import Path
import argparse

# Add project root to Python path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from config.settings import (
    OPEN_DENTAL_RAW_DIR,
    OPEN_DENTAL_SUMMARY_DIR,
    OPEN_DENTAL_AUDIT_DIR
)
from src.extractors.opendental import OpenDentalExtractor
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description="Extract Open Dental production KPIs")
    parser.add_argument(
        "--date", 
        type=str,
        help="Date to extract data for (YYYY-MM-DD format). Defaults to yesterday.",
        default=None
    )
    return parser.parse_args()


def get_target_date(date_arg: str = None) -> date:
    """Get the target date for extraction"""
    if date_arg:
        try:
            return datetime.strptime(date_arg, "%Y-%m-%d").date()
        except ValueError:
            logger.error(f"Invalid date format: {date_arg}. Use YYYY-MM-DD format.")
            sys.exit(1)
    else:
        # Default to yesterday for daily extraction
        return date.today() - timedelta(days=1)


def save_results(processed_data: dict, date_str: str):
    """
    Save processed data to files
    
    Args:
        processed_data: Processed production data
        date_str: Date string for filename
    """
    try:
        logger.info(f"Saving Open Dental results for {date_str}")
        
        # Save raw processed data as JSON
        raw_file = OPEN_DENTAL_RAW_DIR / f"{date_str}.json"
        with open(raw_file, 'w', encoding='utf-8') as f:
            # Convert dataclass objects to dictionaries for JSON serialization
            json_data = {
                "extraction_date": processed_data["extraction_date"],
                "extraction_timestamp": processed_data["extraction_timestamp"],
                "company_totals": processed_data["company_totals"],
                "raw_data_summary": processed_data["raw_data_summary"],
                "office_summaries": [],
                "clinic_financial_summaries": []
            }
            
            for summary in processed_data["office_summaries"]:
                office_data = {
                    "office_name": summary.office_name,
                    "date": summary.date,
                    "total_doctor_production": summary.total_doctor_production,
                    "total_hygienist_production": summary.total_hygienist_production,
                    "total_daily_production": summary.total_daily_production,
                    "doctor_count": summary.doctor_count,
                    "hygienist_count": summary.hygienist_count,
                    "total_patient_count": summary.total_patient_count,
                    "total_procedure_count": summary.total_procedure_count,
                    "doctor_productions": [
                        {
                            "doctor_name": dp.doctor_name,
                            "office_name": dp.office_name,
                            "date": dp.date,
                            "production_amount": dp.production_amount,
                            "patient_count": dp.patient_count,
                            "procedure_count": dp.procedure_count,
                            "avg_production_per_patient": dp.avg_production_per_patient
                        } for dp in summary.doctor_productions
                    ],
                    "hygienist_productions": [
                        {
                            "hygienist_name": hp.hygienist_name,
                            "office_name": hp.office_name,
                            "date": hp.date,
                            "production_amount": hp.production_amount,
                            "patient_count": hp.patient_count,
                            "procedure_count": hp.procedure_count,
                            "avg_production_per_patient": hp.avg_production_per_patient
                        } for hp in summary.hygienist_productions
                    ]
                }
                json_data["office_summaries"].append(office_data)
            
            # Add clinic financial summaries
            for clinic_summary in processed_data.get("clinic_financial_summaries", []):
                clinic_data = {
                    "clinic_name": clinic_summary.clinic_name,
                    "date": clinic_summary.date,
                    "production": clinic_summary.production,
                    "adjustments": clinic_summary.adjustments,
                    "write_offs": clinic_summary.write_offs,
                    "patient_income": clinic_summary.patient_income,
                    "insurance_income": clinic_summary.insurance_income
                }
                json_data["clinic_financial_summaries"].append(clinic_data)
            
            json.dump(json_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved raw data to {raw_file}")
        
        # Create THREE separate files for the 3 KPIs
        
        # FILE 1: Doctor Production (breakdown by doctor)
        doctor_data = []
        for summary in processed_data["office_summaries"]:
            for doctor_prod in summary.doctor_productions:
                doctor_row = {
                    "Date": date_str,
                    "Doctor_Name": doctor_prod.doctor_name,
                    "Office": doctor_prod.office_name,
                    "Production_Amount": doctor_prod.production_amount,
                    "Patient_Count": doctor_prod.patient_count,
                    "Procedure_Count": doctor_prod.procedure_count,
                    "Avg_Production_Per_Patient": doctor_prod.avg_production_per_patient
                }
                doctor_data.append(doctor_row)
        
        # Add doctor totals
        total_doctor_production = sum(row["Production_Amount"] for row in doctor_data)
        doctor_totals_row = {
            "Date": date_str,
            "Doctor_Name": "TOTAL DOCTOR PRODUCTION",
            "Office": "ALL OFFICES",
            "Production_Amount": total_doctor_production,
            "Patient_Count": sum(row["Patient_Count"] for row in doctor_data),
            "Procedure_Count": sum(row["Procedure_Count"] for row in doctor_data),
            "Avg_Production_Per_Patient": total_doctor_production / len(doctor_data) if doctor_data else 0.0
        }
        doctor_data.append(doctor_totals_row)
        
        if doctor_data:
            df_doctor = pd.DataFrame(doctor_data)
            doctor_file = OPEN_DENTAL_SUMMARY_DIR / f"{date_str}_doctor_production.csv"
            df_doctor.to_csv(doctor_file, index=False, encoding='utf-8')
            logger.info(f"Saved Doctor Production to {doctor_file} ({len(doctor_data)} records)")
        
        # FILE 2: Hygienist Production
        hygienist_data = []
        for summary in processed_data["office_summaries"]:
            for hygienist_prod in summary.hygienist_productions:
                hygienist_row = {
                    "Date": date_str,
                    "Hygienist_Name": hygienist_prod.hygienist_name,
                    "Office": hygienist_prod.office_name,
                    "Production_Amount": hygienist_prod.production_amount,
                    "Patient_Count": hygienist_prod.patient_count,
                    "Procedure_Count": hygienist_prod.procedure_count,
                    "Avg_Production_Per_Patient": hygienist_prod.avg_production_per_patient
                }
                hygienist_data.append(hygienist_row)
        
        # Add hygienist totals (even if zero)
        total_hygienist_production = sum(row["Production_Amount"] for row in hygienist_data)
        hygienist_totals_row = {
            "Date": date_str,
            "Hygienist_Name": "TOTAL HYGIENIST PRODUCTION",
            "Office": "ALL OFFICES",
            "Production_Amount": total_hygienist_production,
            "Patient_Count": sum(row["Patient_Count"] for row in hygienist_data),
            "Procedure_Count": sum(row["Procedure_Count"] for row in hygienist_data),
            "Avg_Production_Per_Patient": total_hygienist_production / len(hygienist_data) if hygienist_data else 0.0
        }
        hygienist_data.append(hygienist_totals_row)
        
        df_hygienist = pd.DataFrame(hygienist_data)
        hygienist_file = OPEN_DENTAL_SUMMARY_DIR / f"{date_str}_hygienist_production.csv"
        df_hygienist.to_csv(hygienist_file, index=False, encoding='utf-8')
        logger.info(f"Saved Hygienist Production to {hygienist_file} ({len(hygienist_data)} records)")
        
        # FILE 3: Total Daily Production (using formulas from image)
        clinic_summaries = processed_data.get("clinic_financial_summaries", [])
        total_data = []
        
        for clinic_summary in clinic_summaries:
            # Calculate using formula: Production + Adjustments - Write-offs
            total_production = clinic_summary.production + clinic_summary.adjustments - clinic_summary.write_offs
            total_income = clinic_summary.patient_income + clinic_summary.insurance_income
            
            total_row = {
                "Date": date_str,
                "Clinic": clinic_summary.clinic_name,
                "Raw_Production": clinic_summary.production,
                "Adjustments": clinic_summary.adjustments,
                "Write_Offs": clinic_summary.write_offs,
                "Total_Production_Formula": total_production,  # Production + Adjustments - Write-offs
                "Patient_Income": clinic_summary.patient_income,
                "Insurance_Income": clinic_summary.insurance_income,
                "Total_Income_Formula": total_income  # Patient + Insurance Income
            }
            total_data.append(total_row)
        
        # Add company totals using formulas
        if clinic_summaries:
            company_raw_production = sum(c.production for c in clinic_summaries)
            company_adjustments = sum(c.adjustments for c in clinic_summaries)
            company_writeoffs = sum(c.write_offs for c in clinic_summaries)
            company_patient_income = sum(c.patient_income for c in clinic_summaries)
            company_insurance_income = sum(c.insurance_income for c in clinic_summaries)
            
            company_total_production = company_raw_production + company_adjustments - company_writeoffs
            company_total_income = company_patient_income + company_insurance_income
            
            company_totals_row = {
                "Date": date_str,
                "Clinic": "COMPANY TOTALS",
                "Raw_Production": company_raw_production,
                "Adjustments": company_adjustments,
                "Write_Offs": company_writeoffs,
                "Total_Production_Formula": company_total_production,
                "Patient_Income": company_patient_income,
                "Insurance_Income": company_insurance_income,
                "Total_Income_Formula": company_total_income
            }
            total_data.append(company_totals_row)
        
        if total_data:
            df_total = pd.DataFrame(total_data)
            total_file = OPEN_DENTAL_SUMMARY_DIR / f"{date_str}_total_daily_production.csv"
            df_total.to_csv(total_file, index=False, encoding='utf-8')
            logger.info(f"Saved Total Daily Production to {total_file} ({len(total_data)} records)")
        
        # Save audit data (detailed records for verification)
        audit_data = []
        
        for summary in processed_data["office_summaries"]:
            for record in summary.raw_records:
                audit_row = {
                    "Date_Period": f"{date_str} (Daily)",
                    "Office": record.office_name,
                    "Record_ID": record.record_id,
                    "Provider_Name": record.provider_name,
                    "Provider_Type": record.provider_type,
                    "Production_Amount": record.production_amount,
                    "Patient_Count": record.patient_count,
                    "Procedure_Codes": ",".join(record.procedure_codes) if record.procedure_codes else "",
                    "Record_Date": record.date.isoformat() if record.date else "",
                    "Raw_Data_Keys": ",".join(record.raw_data.keys()) if record.raw_data else ""
                }
                audit_data.append(audit_row)
        
        # Save audit CSV  
        if audit_data:
            df_audit = pd.DataFrame(audit_data)
            audit_file = OPEN_DENTAL_AUDIT_DIR / f"{date_str}.csv"
            df_audit.to_csv(audit_file, index=False, encoding='utf-8')
            logger.info(f"Saved audit data to {audit_file} ({len(audit_data)} records)")
        
        logger.info("All Open Dental files saved successfully")
        
    except Exception as e:
        logger.error(f"Failed to save results: {e}")
        raise


def print_production_summary(processed_data: dict, date_str: str):
    """Print production summary to console"""
    try:
        print(f"\n🏥 OPEN DENTAL FINANCIAL SUMMARY - {date_str}")
        print("=" * 80)
        
        # Display clinic financial data (matching reference image)
        clinic_summaries = processed_data.get("clinic_financial_summaries", [])
        if clinic_summaries:
            print(f"\n💰 CLINIC FINANCIAL TOTALS (Reference Image Format):")
            print(f"{'Clinic':<30} {'Production':<12} {'Adjust':<10} {'Write-off':<10} {'Pt Income':<12} {'Ins Income':<12}")
            print("=" * 100)
            
            total_production = 0
            total_adjustments = 0
            total_writeoffs = 0
            total_patient_income = 0
            total_insurance_income = 0
            
            for clinic in sorted(clinic_summaries, key=lambda x: x.production, reverse=True):
                total_production += clinic.production
                total_adjustments += clinic.adjustments
                total_writeoffs += clinic.write_offs
                total_patient_income += clinic.patient_income
                total_insurance_income += clinic.insurance_income
                
                print(f'{clinic.clinic_name[:29]:<30} ${clinic.production:<11.2f} ${clinic.adjustments:<9.2f} ${clinic.write_offs:<9.2f} ${clinic.patient_income:<11.2f} ${clinic.insurance_income:<11.2f}')
            
            print("=" * 100)
            print(f'{"COMPANY TOTALS":<30} ${total_production:<11.2f} ${total_adjustments:<9.2f} ${total_writeoffs:<9.2f} ${total_patient_income:<11.2f} ${total_insurance_income:<11.2f}')
            print("=" * 100)
            
            # Summary calculations
            total_collections = total_patient_income + total_insurance_income
            net_production = total_production + total_adjustments - total_writeoffs
            
            print(f"\n📊 FINANCIAL SUMMARY:")
            print(f"   Total Production: ${total_production:,.2f}")
            print(f"   Total Adjustments: ${total_adjustments:,.2f}")
            print(f"   Total Write-offs: ${total_writeoffs:,.2f}")
            print(f"   Net Production: ${net_production:,.2f}")
            print(f"   Patient Collections: ${total_patient_income:,.2f}")
            print(f"   Insurance Collections: ${total_insurance_income:,.2f}")
            print(f"   Total Collections: ${total_collections:,.2f}")
            
            if total_production > 0:
                collection_rate = (total_collections / total_production) * 100
                print(f"   Collection Rate: {collection_rate:.1f}%")
        
        # Display individual doctor and hygienist production breakdowns
        print(f"\n📈 PRODUCTION KPIs BREAKDOWN:")
        
        # 1. Doctor Production (breakdown by doctor)
        print(f"\n🩺 DOCTOR PRODUCTION (breakdown by doctor):")
        doctor_found = False
        total_doctor_production = 0
        
        for summary in processed_data.get("office_summaries", []):
            for doctor_prod in summary.doctor_productions:
                doctor_found = True
                total_doctor_production += doctor_prod.production_amount
                print(f"   Dr. {doctor_prod.doctor_name} ({doctor_prod.office_name}): ${doctor_prod.production_amount:,.2f}")
        
        if not doctor_found:
            print(f"   No doctor production found")
        else:
            print(f"   └─ Total Doctor Production: ${total_doctor_production:,.2f}")
        
        # 2. Hygienist Production  
        print(f"\n🦷 HYGIENIST PRODUCTION:")
        hygienist_found = False
        total_hygienist_production = 0
        
        for summary in processed_data.get("office_summaries", []):
            for hygienist_prod in summary.hygienist_productions:
                hygienist_found = True
                total_hygienist_production += hygienist_prod.production_amount
                print(f"   {hygienist_prod.hygienist_name} ({hygienist_prod.office_name}): ${hygienist_prod.production_amount:,.2f}")
        
        if not hygienist_found:
            print(f"   No hygienist production found")
        else:
            print(f"   └─ Total Hygienist Production: ${total_hygienist_production:,.2f}")
        
        # 3. Total Daily Production (using formula from image)
        print(f"\n💰 TOTAL DAILY PRODUCTION:")
        clinic_summaries = processed_data.get("clinic_financial_summaries", [])
        if clinic_summaries:
            total_production_raw = sum(c.production for c in clinic_summaries)
            total_adjustments = sum(c.adjustments for c in clinic_summaries)
            total_writeoffs = sum(c.write_offs for c in clinic_summaries)
            total_patient_income = sum(c.patient_income for c in clinic_summaries)
            total_insurance_income = sum(c.insurance_income for c in clinic_summaries)
            
            # Using formula from image: Production + Adjustments - Write-offs
            total_daily_production = total_production_raw + total_adjustments - total_writeoffs
            total_income = total_patient_income + total_insurance_income
            
            print(f"   Total Production (Production + Adjustments - Write-offs): ${total_daily_production:,.2f}")
            print(f"   Total Income (Pt Income + Ins Income): ${total_income:,.2f}")
        else:
            print(f"   No production data found")
        
        company_totals = processed_data.get("company_totals", {})
        print(f"\n📊 SUMMARY:")
        print(f"   Total Patients: {company_totals.get('total_patients', 0):,}")
        print(f"   Total Procedures: {company_totals.get('total_procedures', 0):,}")
        print(f"   Total Offices: {company_totals.get('total_offices', 0)}")
        
        print(f"\n✅ THE 3 PRODUCTION KPIs EXTRACTED:")
        print(f"   1. Daily Doctor Production (breakdown by doctor)")
        print(f"   2. Hygienist Production")
        print(f"   3. Total Daily Production")
        
        print(f"\n📁 FILES SAVED:")
        print(f"   📄 Raw Data: data/raw/opendental/{date_str}.json")
        print(f"   🩺 Doctor Production: data/processed/opendental/summary/{date_str}_doctor_production.csv")
        print(f"   🦷 Hygienist Production: data/processed/opendental/summary/{date_str}_hygienist_production.csv")
        print(f"   💰 Total Daily Production: data/processed/opendental/summary/{date_str}_total_daily_production.csv")
        print(f"   🔍 Audit: data/processed/opendental/audit/{date_str}.csv")
        
    except Exception as e:
        logger.error(f"Failed to print summary: {e}")


def main():
    """Main execution function"""
    try:
        print("🚀 Starting Open Dental Production KPI Extraction")
        print("=" * 60)
        
        # Parse arguments
        args = parse_arguments()
        target_date = get_target_date(args.date)
        date_str = target_date.strftime("%Y-%m-%d")
        
        print(f"📅 Target Date: {date_str}")
        print(f"🎯 KPIs to Extract:")
        print(f"   1. Daily Doctor Production (breakdown by doctor)")
        print(f"   2. Hygienist Production")
        print(f"   3. Total Daily Production")
        print()
        
        # Initialize extractor
        logger.info("Initializing Open Dental extractor")
        extractor = OpenDentalExtractor()
        
        # Validate connection
        print("🔗 Validating Open Dental API connection...")
        if not extractor.validate_connection():
            print("❌ Open Dental API connection failed")
            logger.error("API connection validation failed")
            sys.exit(1)
        
        print("✅ Open Dental API connection validated")
        
        # Extract production data
        print(f"\n📊 Extracting production data for {date_str}...")
        processed_data = extractor.extract_production_data(target_date)
        
        # Check if we have any financial data (production, payments, or other data)
        has_financial_data = (
            processed_data.get("clinic_financial_summaries") or
            processed_data.get("company_totals", {}).get("total_daily_production", 0) > 0 or
            any(s.total_patient_count > 0 for s in processed_data.get("office_summaries", [])) or
            len(processed_data.get("raw_data_summary", {}).get("patient_payments_count", 0)) > 0 or
            len(processed_data.get("raw_data_summary", {}).get("insurance_payments_count", 0)) > 0
        )
        
        if not has_financial_data:
            print(f"⚠️  No financial data found for {date_str}")
            logger.warning(f"No data extracted for {date_str}")
        else:
            total_production = processed_data.get("company_totals", {}).get("total_daily_production", 0)
            if total_production > 0:
                print(f"✅ Production data extracted successfully")
            else:
                print(f"✅ Financial data extracted successfully (no production, but income data found)")
            
            # Save results
            save_results(processed_data, date_str)
            
            # Print summary
            print_production_summary(processed_data, date_str)
        
        print(f"\n🎉 Open Dental extraction completed successfully!")
        logger.info("Open Dental extraction completed successfully")
        
    except KeyboardInterrupt:
        print("\n❌ Extraction cancelled by user")
        logger.info("Extraction cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Extraction failed: {e}")
        logger.error(f"Open Dental extraction failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
