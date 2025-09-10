"""
MangoVoice KPI Data Extraction Script

Automated extraction of MangoVoice call data structured exactly as specified
in the client's KPI spreadsheet with exact field names and calculations.

OUTPUTS:
- Raw data: data/raw/mangovoice/YYYY-MM-DD.json
- KPI Summary: data/processed/mangovoice/summary/YYYY-MM-DD.csv  
- Audit data: data/processed/mangovoice/audit/YYYY-MM-DD.csv

KPI FIELDS (12 MangoVoice metrics):
1. Inbound Answer Rate (using exact client formula)
2. Answered Inbound Calls (PC Team)
3. Outbound Calls (PC Team)
4. Missed Calls (PC Team)
5. Total Calls (PC Team)
6. Inbound Answer Rate (Mango)
7. Answered Inbound Calls
8. Outbound Calls
9. Missed Calls Within Office hours
10. Missed Calls Not office hours
11. Total Calls
12. Ronda Calls Audit
"""

import json
import csv
import logging
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add project root to path for imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.mangovoice import MangoVoiceExtractor
from src.utils.logger import setup_logger
from config.settings import MANGO_VOICE_RAW_DIR, MANGO_VOICE_SUMMARY_DIR, MANGO_VOICE_AUDIT_DIR

# Set up logging
logger = setup_logger(__name__)


def save_restructured_results(processed_data: dict, date_str: str):
    """
    Save MangoVoice data with EXACT structure from KPI spreadsheet.
    Uses exact field names and calculations as specified.
    """
    try:
        # Save raw data (unchanged)
        raw_file = MANGO_VOICE_RAW_DIR / f"{date_str}.json"
        with open(raw_file, 'w', encoding='utf-8') as f:
            json.dump(processed_data, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Raw data saved: {raw_file}")
        
        # ORIGINAL OUTPUT STRUCTURE - Each office as row, KPIs as columns
        summary_data = []
        
        for office_data in processed_data['offices']:
            office = office_data['office']
            metrics = office_data['metrics']
            
            # Calculate EXACT formula from KPI spreadsheet:
            # "Inbound Answer Rate = Answered Inbound calls/(Answered inbound + Missed calls within office hours)"
            kpi_answer_rate = 0.0
            denominator = metrics['inbound_answered'] + metrics['missed_calls_within_hours']
            if denominator > 0:
                kpi_answer_rate = round((metrics['inbound_answered'] / denominator) * 100, 2)
            
            # ORIGINAL WIDE FORMAT - Each KPI as separate column
            summary_row = {
                'Date_Period': f"{date_str} (7AM-7AM)",
                'Office': office['office_name'],
                'PBX_ID': office['pbx_id'],
                
                # === 12 MANGOVOICE FIELDS FROM KPI SPREADSHEET ===
                'Inbound Answer Rate': kpi_answer_rate,  # EXACT formula from spreadsheet
                'Answered Inbound Calls (PC Team)': metrics['pc_team_answered_inbound'],
                'Outbound Calls (PC Team)': metrics['pc_team_outbound_calls'], 
                'Missed Calls (PC Team)': metrics['pc_team_missed_calls'],
                'Total Calls (PC Team)': metrics['pc_team_total_calls'],
                'Inbound Answer Rate (Mango)': metrics['inbound_answer_rate'],  # Overall rate
                'Answered Inbound Calls': metrics['inbound_answered'],
                'Outbound Calls': metrics['outbound_calls'],
                'Missed Calls Within Office hours': metrics['missed_calls_within_hours'],
                'Missed Calls Not office hours': metrics['missed_calls_outside_hours'],
                'Total Calls': metrics['total_calls'],
                'Ronda Calls Audit': 'PENDING'  # Manual audit process
            }
            summary_data.append(summary_row)
        
        # Company totals with EXACT KPI calculations
        company_metrics = processed_data['company_totals']
        
        # Calculate company KPI answer rate using EXACT formula
        company_kpi_rate = 0.0
        company_denominator = company_metrics['inbound_answered'] + company_metrics['missed_calls_within_hours']
        if company_denominator > 0:
            company_kpi_rate = round((company_metrics['inbound_answered'] / company_denominator) * 100, 2)
        
        # Add company totals row - ORIGINAL FORMAT
        company_row = {
            'Date_Period': f"{date_str} (7AM-7AM)",
            'Office': 'COMPANY TOTAL',
            'PBX_ID': 'ALL',
            
            # === EXACT FIELDS FROM KPI SPREADSHEET ===
            'Inbound Answer Rate': company_kpi_rate,
            'Answered Inbound Calls (PC Team)': company_metrics['pc_team_answered_inbound'],
            'Outbound Calls (PC Team)': company_metrics['pc_team_outbound_calls'],
            'Missed Calls (PC Team)': company_metrics['pc_team_missed_calls'], 
            'Total Calls (PC Team)': company_metrics['pc_team_total_calls'],
            'Inbound Answer Rate (Mango)': company_metrics['inbound_answer_rate'],
            'Answered Inbound Calls': company_metrics['inbound_answered'],
            'Outbound Calls': company_metrics['outbound_calls'],
            'Missed Calls Within Office hours': company_metrics['missed_calls_within_hours'],
            'Missed Calls Not office hours': company_metrics['missed_calls_outside_hours'],
            'Total Calls': company_metrics['total_calls'],
            'Ronda Calls Audit': 'COMPANY LEVEL'
        }
        summary_data.append(company_row)
        
        # Save summary CSV with EXACT KPI structure
        df_summary = pd.DataFrame(summary_data)
        summary_file = MANGO_VOICE_SUMMARY_DIR / f"{date_str}.csv"
        df_summary.to_csv(summary_file, index=False, encoding='utf-8')
        logger.info(f"KPI-structured summary saved: {summary_file}")
        
        # Save audit data (unchanged structure)
        audit_data = []
        for office_data in processed_data['offices']:
            office = office_data['office']
            metrics = office_data['metrics']
            
            for call in metrics['calls_for_audit']:
                audit_row = {
                    'Date_Period': f"{date_str} (7AM-7AM)",
                    'Office': office['office_name'],
                    'PBX_ID': office['pbx_id'],
                    'Call_ID': call['call_id'],
                    'Timestamp': call['timestamp'],
                    'Direction': call['direction'],
                    'From_Number': call['from_number'],
                    'To_Number': call['to_number'],
                    'Duration_Seconds': call['duration'],
                    'Status': call['status'],
                    'Is_Missed': call['is_missed'],
                    'Within_Office_Hours': call['within_office_hours'],
                    'Is_PC_Team': call['is_pc_team'],
                    'Missed_Call_Audit': 'YES' if call['is_missed'] else 'NO',
                    'Office_Hours_Audit': 'WITHIN HOURS' if call['within_office_hours'] else 'AFTER HOURS',
                    'PC_Team_Audit': 'PC TEAM' if call['is_pc_team'] else 'OFFICE TEAM',
                    'Requires_Review': 'YES' if call['is_missed'] and call['within_office_hours'] else 'NO'
                }
                audit_data.append(audit_row)
        
        df_audit = pd.DataFrame(audit_data)
        audit_file = MANGO_VOICE_AUDIT_DIR / f"{date_str}.csv"
        df_audit.to_csv(audit_file, index=False, encoding='utf-8')
        logger.info(f"Audit data saved: {audit_file}")
        
        logger.info("✅ All MangoVoice files saved with KPI structure")
        
    except Exception as e:
        logger.error(f"❌ Error saving restructured results: {e}")
        raise


def print_kpi_summary(processed_data: dict):
    """Print summary using exact KPI field names and calculations"""
    
    print("\n" + "="*70)
    print("📞 MANGOVOICE KPI DATA EXTRACTION SUMMARY")
    print(f"📅 Period: {processed_data.get('extraction_period', 'Yesterday 7AM-7AM')}")
    print("="*70)
    
    company_metrics = processed_data['company_totals']
    
    # Calculate KPI answer rate using EXACT formula
    kpi_denominator = company_metrics['inbound_answered'] + company_metrics['missed_calls_within_hours']
    kpi_answer_rate = 0.0
    if kpi_denominator > 0:
        kpi_answer_rate = round((company_metrics['inbound_answered'] / kpi_denominator) * 100, 2)
    
    print(f"\n📊 COMPANY KPI METRICS:")
    print(f"📞 Total Calls: {company_metrics['total_calls']}")
    print(f"📞 Answered Inbound Calls: {company_metrics['inbound_answered']}")
    print(f"📞 Outbound Calls: {company_metrics['outbound_calls']}")
    print(f"📞 Missed Calls Within Office hours: {company_metrics['missed_calls_within_hours']}")
    print(f"📞 Missed Calls Not office hours: {company_metrics['missed_calls_outside_hours']}")
    print(f"📊 Inbound Answer Rate: {kpi_answer_rate}% (KPI Formula)")
    print(f"📊 Inbound Answer Rate (Mango): {company_metrics['inbound_answer_rate']}% (Overall)")
    
    print(f"\n👥 PC TEAM METRICS:")
    print(f"📞 Total Calls (PC Team): {company_metrics['pc_team_total_calls']}")
    print(f"📞 Answered Inbound Calls (PC Team): {company_metrics['pc_team_answered_inbound']}")
    print(f"📞 Outbound Calls (PC Team): {company_metrics['pc_team_outbound_calls']}")
    print(f"📞 Missed Calls (PC Team): {company_metrics['pc_team_missed_calls']}")
    
    print(f"\n🏢 OFFICE BREAKDOWN:")
    for office_data in processed_data['offices']:
        office = office_data['office']
        metrics = office_data['metrics']
        
        # Calculate office KPI rate
        office_denominator = metrics['inbound_answered'] + metrics['missed_calls_within_hours']
        office_kpi_rate = 0.0
        if office_denominator > 0:
            office_kpi_rate = round((metrics['inbound_answered'] / office_denominator) * 100, 2)
        
        print(f"\n📍 {office['office_name']}:")
        print(f"   📞 Total Calls: {metrics['total_calls']}")
        print(f"   📊 Inbound Answer Rate: {office_kpi_rate}% (KPI)")
        print(f"   📊 Inbound Answer Rate (Mango): {metrics['inbound_answer_rate']}% (Overall)")
        if metrics['pc_team_total_calls'] > 0:
            print(f"   👥 PC Team Calls: {metrics['pc_team_total_calls']}")
    
    print("="*70)


def main():
    """Main execution function"""
    try:
        logger.info("="*50)
        logger.info("Starting MangoVoice KPI-structured data extraction")
        logger.info("="*50)
        
        # Initialize and run extraction
        logger.info("Initializing MangoVoice extractor...")
        
        with MangoVoiceExtractor() as extractor:
            logger.info("Running call data extraction...")
            processed_data = extractor.extract_all_office_data()
            
            if not processed_data:
                logger.error("❌ MangoVoice data extraction failed")
                return 1
            
            # Save results with KPI structure
            yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
            logger.info("Saving KPI-structured results...")
            save_restructured_results(processed_data, yesterday)
            
            # Print KPI summary
            print_kpi_summary(processed_data)
            
            logger.info("MangoVoice KPI extraction completed successfully")
            
            print(f"\n💾 KPI Data saved to:")
            print(f"  📄 Raw: {MANGO_VOICE_RAW_DIR / f'{yesterday}.json'}")
            print(f"  📊 KPI Summary: {MANGO_VOICE_SUMMARY_DIR / f'{yesterday}.csv'}")
            print(f"  📋 Audit: {MANGO_VOICE_AUDIT_DIR / f'{yesterday}.csv'}")
            
            print(f"\n🎉 KPI EXTRACTION COMPLETED SUCCESSFULLY!")
            return 0
            
    except KeyboardInterrupt:
        logger.info("Extraction interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"❌ Unexpected error during extraction: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
