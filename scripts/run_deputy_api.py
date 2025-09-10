"""
Deputy KPI Data Extraction Script

MONTHLY extraction of Deputy workforce data for executive dashboard insights.
Unlike MangoVoice (daily), Deputy runs monthly for payroll and workforce analysis.

OUTPUTS:
- Raw data: data/raw/deputy/YYYY-MM.json
- KPI Summary: data/processed/deputy/summary/YYYY-MM.csv
- Audit data: data/processed/deputy/audit/YYYY-MM.csv

KPI FIELDS (2 Deputy metrics from spreadsheet):
1. Overtime (Daily, Weekly)
2. Total Number of days worked breakdown by Doctors and Hygienists
"""

import json
import csv
import logging
from datetime import datetime
from pathlib import Path
import sys

# Add project root to path for imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.deputy import DeputyExtractor
from src.utils.logger import setup_logger
from config.settings import (
    DEPUTY_RAW_DIR, 
    DEPUTY_SUMMARY_DIR, 
    DEPUTY_AUDIT_DIR,
    DEPUTY_OFFICE_MAPPING
)

# Set up logging
logger = setup_logger(__name__)


def save_results(processed_data, date_str):
    """
    Save processed Deputy data to files with enhanced salary information.
    
    Args:
        processed_data: Processed workforce data from DeputyExtractor (enhanced with salary data)
        date_str: Date string for file naming
    """
    try:
        # File paths
        raw_file = DEPUTY_RAW_DIR / f"{date_str}.json"
        summary_file = DEPUTY_SUMMARY_DIR / f"{date_str}.csv"
        audit_file = DEPUTY_AUDIT_DIR / f"{date_str}.csv"
        
        # Save raw data
        with open(raw_file, 'w', encoding='utf-8') as f:
            json.dump(processed_data, f, indent=2, ensure_ascii=False, default=str)
        logger.info(f"Raw data saved: {raw_file}")
        
        # Prepare summary data (office-level insights)
        summary_data = []
        
        # Add individual office summaries (enhanced with salary data)
        for summary in processed_data['office_summaries']:
            summary_row = {
                'Date_Period': f"{date_str} (Monthly)",
                'Office': summary.office,
                'Total_Employees': summary.total_employees,
                'Doctors_Count': summary.doctors_count,
                'Hygienists_Count': summary.hygienists_count,
                'Support_Staff_Count': summary.support_staff_count,
                'Efficiency_Score': summary.efficiency_score,
                'Compliance_Rate': summary.compliance_rate,
                # 💰 FINANCIAL METRICS
                'Total_Labor_Cost': summary.total_labor_cost,
                'Avg_Hourly_Rate': summary.avg_hourly_rate,
                'Cost_Per_Employee': summary.cost_per_employee,
                'Budget_Utilization': summary.budget_utilization,
                'Cost_Efficiency_Score': summary.cost_efficiency_score,
                'ROI_Status': summary.roi_indicator(),
                # PERFORMANCE INDICATORS
                'Performance_Level': summary.performance_level,
                'Alert_Status': summary.alert_status,
                'Trend_Direction': summary.trend_direction,
                'Trend_Percentage': summary.trend_percentage
            }
            summary_data.append(summary_row)
        
        # Add company totals row (enhanced with salary data)
        company_totals = processed_data['company_totals']
        company_row = {
            'Date_Period': f"{date_str} (Monthly)",
            'Office': 'COMPANY TOTAL',
            'Total_Employees': company_totals.total_employees,
            'Doctors_Count': company_totals.doctors_count,
            'Hygienists_Count': company_totals.hygienists_count,
            'Support_Staff_Count': company_totals.support_staff_count,
            'Efficiency_Score': company_totals.efficiency_score,
            'Compliance_Rate': company_totals.compliance_rate,
            # 💰 FINANCIAL METRICS
            'Total_Labor_Cost': company_totals.total_labor_cost,
            'Avg_Hourly_Rate': company_totals.avg_hourly_rate,
            'Cost_Per_Employee': company_totals.cost_per_employee,
            'Budget_Utilization': company_totals.budget_utilization,
            'Cost_Efficiency_Score': company_totals.cost_efficiency_score,
            'ROI_Status': company_totals.roi_indicator(),
            # PERFORMANCE INDICATORS
            'Performance_Level': company_totals.performance_level,
            'Alert_Status': company_totals.alert_status,
            'Trend_Direction': company_totals.trend_direction,
            'Trend_Percentage': company_totals.trend_percentage
        }
        summary_data.append(company_row)
        
        # Save summary CSV
        if summary_data:
            with open(summary_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=summary_data[0].keys())
                writer.writeheader()
                writer.writerows(summary_data)
            logger.info(f"Summary CSV saved: {summary_file}")
        
        # Prepare audit data (individual employee records)
        audit_data = []
        
        for metrics in processed_data['raw_metrics']:
            audit_row = {
                'Date': metrics.date,
                'Office': metrics.office,
                'Employee_Name': metrics.employee_name,
                'Role': metrics.role,
                'Hours_Worked': metrics.hours_worked,
                'Efficiency_Score': metrics.efficiency_score(),
                'Efficiency_Category': metrics.efficiency_category(),
                'Is_Approved': metrics.is_approved,
                # 💰 SALARY DATA
                'Labor_Cost': metrics.labor_cost,
                'Additional_Costs': metrics.additional_costs,
                'Total_Cost': metrics.total_cost(),
                'Hourly_Rate': metrics.hourly_rate,
                'Cost_Per_Hour': metrics.cost_per_hour(),
                'Cost_Efficiency_Ratio': metrics.cost_efficiency_ratio(),
                # METADATA
                'Processing_Timestamp': processed_data['extraction_timestamp']
            }
            audit_data.append(audit_row)
        
        # Save audit CSV
        if audit_data:
            with open(audit_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=audit_data[0].keys())
                writer.writeheader()
                writer.writerows(audit_data)
            logger.info(f"Audit CSV saved: {audit_file}")
        
        logger.info("✅ All Deputy data files saved successfully")
        
    except Exception as e:
        logger.error(f"❌ Error saving Deputy results: {e}")
        raise


def print_executive_summary(processed_data):
    """
    Print executive summary to console in the same format as MangoVoice.
    
    Args:
        processed_data: Processed workforce data
    """
    print("\n" + "="*70)
    print("🏢 DEPUTY MONTHLY WORKFORCE DATA EXTRACTION SUMMARY")
    print(f"📅 Period: {processed_data['extraction_period']}")
    print("="*70)
    
    # Company overview (enhanced with financial data)
    company_totals = processed_data['company_totals']
    print(f"\n📊 COMPANY OVERVIEW:")
    print(f"👥 Total Employees: {company_totals.total_employees}")
    print(f"👨‍⚕️ Doctors: {company_totals.doctors_count}")
    print(f"🦷 Hygienists: {company_totals.hygienists_count}")
    print(f"🏢 Support Staff: {company_totals.support_staff_count}")
    print(f"📈 Overall Efficiency: {company_totals.efficiency_score}%")
    print(f"✅ Compliance Rate: {company_totals.compliance_rate}%")
    print(f"💰 Total Labor Cost: ${company_totals.total_labor_cost:,.2f}")
    print(f"💵 Avg Hourly Rate: ${company_totals.avg_hourly_rate:.2f}")
    print(f"📊 Budget Utilization: {company_totals.budget_utilization:.1f}%")
    print(f"📈 Cost Efficiency: {company_totals.cost_efficiency_score:.4f}")
    print(f"🎯 Performance Level: {company_totals.performance_level}")
    print(f"🏆 ROI Status: {company_totals.roi_indicator()}")
    
    # Office breakdown (enhanced with financial data)
    print(f"\n🏢 OFFICE BREAKDOWN:")
    for summary in processed_data['office_summaries']:
        print(f"\n📍 {summary.office}:")
        print(f"   👥 Staff: {summary.total_employees} employees")
        print(f"   📊 Efficiency: {summary.efficiency_score}%")
        print(f"   ✅ Compliance: {summary.compliance_rate}%")
        print(f"   💰 Labor Cost: ${summary.total_labor_cost:,.2f}")
        print(f"   💵 Avg Rate: ${summary.avg_hourly_rate:.2f}/hr")
        print(f"   📊 Budget: {summary.budget_utilization:.1f}%")
        print(f"   🎯 Status: {summary.performance_indicator()}")
        print(f"   🏆 ROI: {summary.roi_indicator()}")
        if summary.doctors_count > 0:
            print(f"   👨‍⚕️ Doctors: {summary.doctors_count}")
        if summary.hygienists_count > 0:
            print(f"   🦷 Hygienists: {summary.hygienists_count}")
    
    # Executive insights
    insights = processed_data['executive_insights']
    
    if insights['alerts']:
        print(f"\n🚨 EXECUTIVE ALERTS:")
        for alert in insights['alerts']:
            print(f"   {alert}")
    
    if insights['top_performers']:
        print(f"\n🏆 TOP PERFORMING OFFICES (Cost Efficiency):")
        for performer in insights['top_performers'][:3]:
            print(f"   📍 {performer['office']}: {performer['efficiency']}% efficiency, {performer['roi']}")
    
    if insights['needs_attention']:
        print(f"\n⚠️ OFFICES NEEDING ATTENTION:")
        for office in insights['needs_attention']:
            reason = f" ({office['alert_reason']})"
            print(f"   📍 {office['office']}: {office['efficiency']}% efficiency, {office['compliance']}% compliance, {office['budget_utilization']:.1f}% budget{reason}")
    
    # Financial summary
    if 'financial_metrics' in processed_data['executive_insights']:
        fin_metrics = processed_data['executive_insights']['financial_metrics']
        print(f"\n💰 FINANCIAL SUMMARY:")
        print(f"   💵 Total Daily Cost: ${fin_metrics['total_labor_cost']:,.2f}")
        print(f"   📊 Avg Cost/Employee: ${fin_metrics['avg_cost_per_employee']:,.2f}")
        print(f"   📈 Avg Budget Use: {fin_metrics['avg_budget_utilization']:.1f}%")
        print(f"   🏢 Offices Over Budget: {fin_metrics['offices_over_budget']}")
        print(f"   📅 Est. Monthly Cost: ${fin_metrics['estimated_monthly_cost']:,.2f}")
    
    print(f"\n📊 PROCESSING SUMMARY:")
    print(f"   📋 Total Records: {processed_data['total_records_processed']}")
    print(f"   ✅ Valid Records: {processed_data['valid_records']}")
    print(f"   🏢 Offices Processed: {len(processed_data['office_summaries'])}")
    
    print("="*70)


def main():
    """Main execution function - MONTHLY extraction"""
    try:
        logger.info("="*50)
        logger.info("Starting Deputy MONTHLY workforce data extraction")
        logger.info("="*50)
        
        # For monthly extraction, use current month or specify month
        current_date = datetime.now()
        
        # Extract for previous month (typical payroll cycle)
        if current_date.month == 1:
            target_month = 12
            target_year = current_date.year - 1
        else:
            target_month = current_date.month - 1
            target_year = current_date.year
        
        # Create date range for the full month
        from datetime import date
        start_date = datetime(target_year, target_month, 1)
        
        # Last day of month
        if target_month == 12:
            end_date = datetime(target_year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(target_year, target_month + 1, 1) - timedelta(days=1)
        
        month_str = f"{target_year}-{target_month:02d}"
        
        logger.info(f"Extracting Deputy data for: {month_str} ({start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')})")
        
        # Initialize and run extraction
        logger.info("Initializing Deputy extractor...")
        
        with DeputyExtractor() as extractor:
            logger.info("Running MONTHLY workforce data extraction...")
            processed_data = extractor.extract_date_range_data(start_date, end_date)
            
            if not processed_data:
                logger.error("❌ Deputy monthly data extraction failed")
                return 1
            
            # Save results with monthly naming
            logger.info("Saving monthly results...")
            save_results(processed_data, month_str)
            
            # Print summary
            print_executive_summary(processed_data)
            
            logger.info("Deputy MONTHLY workforce extraction completed successfully")
            
            print(f"\n💾 Monthly data saved to:")
            print(f"  📄 Complete: {DEPUTY_RAW_DIR / f'{month_str}.json'}")
            print(f"  📊 Summary: {DEPUTY_SUMMARY_DIR / f'{month_str}.csv'}")
            print(f"  📋 Audit: {DEPUTY_AUDIT_DIR / f'{month_str}.csv'}")
            
            print(f"\n🎉 MONTHLY EXTRACTION COMPLETED SUCCESSFULLY!")
            return 0
            
    except KeyboardInterrupt:
        logger.info("Extraction interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"❌ Unexpected error during extraction: {e}")
        return 1


if __name__ == "__main__":
    from datetime import timedelta
    exit_code = main()
    sys.exit(exit_code)
