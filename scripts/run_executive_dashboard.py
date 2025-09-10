#!/usr/bin/env python3
"""
Executive Dashboard Data Extraction

Extracts production data for executive dashboard:
1. Daily Production (yesterday)
2. Weekly Production (week containing yesterday)  
3. Monthly Production (month containing yesterday)
4. Monthly Targets (fixed values)

Output: powerbi/datasets/Executive.xlsx
"""

import sys
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

# Add project root to path for imports
sys.path.append(str(Path(__file__).resolve().parent.parent))

from src.extractors.opendental.api import OpenDentalAPIClient
from src.extractors.opendental.auth import OpenDentalAuth
from src.extractors.opendental.processing import ProductionDataProcessor
from src.utils.logger import setup_logger
from config.settings import POWERBI_DATASETS_DIR

logger = setup_logger(__name__)

# Monthly targets (fixed values)
MONTHLY_TARGETS = {
    "Camarillo": 130000,
    "PD": 225000,
    "Hillview": 125000,
    "Marin": 130000,
    "Riverpark": 225000,
    "BH": 80000,
    "Encino": 110000,
    "SO": 80000,
    "SM": 70000
}

def calculate_dates() -> Tuple[str, Tuple[str, str], Tuple[str, str]]:
    """
    Calculate the dates for daily, weekly, and monthly extraction
    
    Returns:
        Tuple of (daily_date, (weekly_start, weekly_end), (monthly_start, monthly_end))
    """
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    
    # Daily: yesterday
    daily_date = yesterday.strftime('%Y-%m-%d')
    
    # Weekly: the week that yesterday was in (Monday to Sunday)
    days_since_monday = yesterday.weekday()  # Monday = 0, Sunday = 6
    week_start = yesterday - timedelta(days=days_since_monday)
    week_end = week_start + timedelta(days=6)
    weekly_dates = (week_start.strftime('%Y-%m-%d'), week_end.strftime('%Y-%m-%d'))
    
    # Monthly: the month that yesterday was in
    month_start = yesterday.replace(day=1)
    if yesterday.month == 12:
        next_month = yesterday.replace(year=yesterday.year + 1, month=1, day=1)
    else:
        next_month = yesterday.replace(month=yesterday.month + 1, day=1)
    month_end = next_month - timedelta(days=1)
    monthly_dates = (month_start.strftime('%Y-%m-%d'), month_end.strftime('%Y-%m-%d'))
    
    logger.info(f"Date calculations:")
    logger.info(f"  Today: {today}")
    logger.info(f"  Daily (yesterday): {daily_date}")
    logger.info(f"  Weekly: {weekly_dates[0]} to {weekly_dates[1]}")
    logger.info(f"  Monthly: {monthly_dates[0]} to {monthly_dates[1]}")
    
    return daily_date, weekly_dates, monthly_dates

def extract_daily_production(client: OpenDentalAPIClient, date: str) -> Dict:
    """Extract production data for a specific date"""
    logger.info(f"🔄 Extracting daily production for {date}")
    
    try:
        production_data = client.get_production_data(date)
        if not production_data:
            logger.warning(f"No production data found for {date}")
            return {}
            
        # Process the data
        processor = ProductionDataProcessor()
        processed_data = processor.process_production_data(production_data, date)
        
        # Extract production total from processed data
        clinic_summaries = processed_data.get('clinic_financial_summaries', [])
        total_production = sum(clinic.total_production for clinic in clinic_summaries)
        
        return {
            "date": date,
            "raw_data": production_data,
            "processed_data": processed_data,
            "clinic_summaries": clinic_summaries,
            "total_production": total_production
        }
        
    except Exception as e:
        logger.error(f"Failed to extract daily production for {date}: {e}")
        return {}

def extract_weekly_production(client: OpenDentalAPIClient, start_date: str, end_date: str) -> Dict:
    """Extract production data for a week range"""
    logger.info(f"🔄 Extracting weekly production from {start_date} to {end_date}")
    
    try:
        # Extract each day in the week
        current_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        weekly_data = []
        total_weekly_production = 0
        
        while current_date <= end_date_obj:
            date_str = current_date.strftime('%Y-%m-%d')
            daily_data = extract_daily_production(client, date_str)
            
            if daily_data:
                weekly_data.append(daily_data)
                total_weekly_production += daily_data.get('total_production', 0)
            
            current_date += timedelta(days=1)
        
        return {
            "start_date": start_date,
            "end_date": end_date,
            "daily_data": weekly_data,
            "total_weekly_production": total_weekly_production,
            "days_with_data": len(weekly_data)
        }
        
    except Exception as e:
        logger.error(f"Failed to extract weekly production: {e}")
        return {}

def extract_monthly_production(client: OpenDentalAPIClient, start_date: str, end_date: str) -> Dict:
    """Extract production data for a month range"""
    logger.info(f"🔄 Extracting monthly production from {start_date} to {end_date}")
    
    try:
        # Extract each day in the month
        current_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        end_date_obj = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        monthly_data = []
        total_monthly_production = 0
        clinic_totals = {}
        
        while current_date <= end_date_obj:
            date_str = current_date.strftime('%Y-%m-%d')
            daily_data = extract_daily_production(client, date_str)
            
            if daily_data:
                monthly_data.append(daily_data)
                total_monthly_production += daily_data.get('total_production', 0)
                
                # Aggregate by clinic
                clinic_summaries = daily_data.get('clinic_summaries', [])
                for clinic in clinic_summaries:
                    clinic_name = clinic.clinic
                    if clinic_name not in clinic_totals:
                        clinic_totals[clinic_name] = 0
                    clinic_totals[clinic_name] += clinic.total_production
            
            current_date += timedelta(days=1)
        
        return {
            "start_date": start_date,
            "end_date": end_date,
            "daily_data": monthly_data,
            "total_monthly_production": total_monthly_production,
            "clinic_totals": clinic_totals,
            "days_with_data": len(monthly_data)
        }
        
    except Exception as e:
        logger.error(f"Failed to extract monthly production: {e}")
        return {}

def create_executive_excel(daily_data: Dict, weekly_data: Dict, monthly_data: Dict, output_path: Path):
    """Create Executive.xlsx with all production data and targets"""
    logger.info(f"📊 Creating executive dashboard Excel file: {output_path}")
    
    try:
        # Create workbook with multiple sheets
        wb = openpyxl.Workbook()
        
        # Remove default sheet
        wb.remove(wb.active)
        
        # Create sheets
        daily_sheet = wb.create_sheet("Daily Production")
        weekly_sheet = wb.create_sheet("Weekly Production")
        monthly_sheet = wb.create_sheet("Monthly Production")
        targets_sheet = wb.create_sheet("Monthly Targets")
        summary_sheet = wb.create_sheet("Executive Summary")
        
        # Style definitions
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        # 1. DAILY PRODUCTION SHEET
        if daily_data:
            daily_sheet['A1'] = "Daily Production Report"
            daily_sheet['A1'].font = Font(bold=True, size=16)
            daily_sheet['A2'] = f"Date: {daily_data.get('date', 'N/A')}"
            daily_sheet['A3'] = f"Total Production: ${daily_data.get('total_production', 0):,.2f}"
            
            # Headers
            headers = ['Clinic', 'Production', 'Adjustments', 'Write-offs', 'Patient Income', 'Insurance Income', 'Total Income']
            for col, header in enumerate(headers, 1):
                cell = daily_sheet.cell(row=5, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = border
            
            # Data rows
            row = 6
            clinic_summaries = daily_data.get('clinic_summaries', [])
            for clinic in clinic_summaries:
                daily_sheet.cell(row=row, column=1, value=clinic.clinic).border = border
                daily_sheet.cell(row=row, column=2, value=clinic.total_production).border = border
                daily_sheet.cell(row=row, column=3, value=clinic.total_adjustments).border = border
                daily_sheet.cell(row=row, column=4, value=clinic.total_writeoffs).border = border
                daily_sheet.cell(row=row, column=5, value=clinic.total_patient_income).border = border
                daily_sheet.cell(row=row, column=6, value=clinic.total_insurance_income).border = border
                daily_sheet.cell(row=row, column=7, value=clinic.total_income).border = border
                row += 1
        
        # 2. WEEKLY PRODUCTION SHEET
        if weekly_data:
            weekly_sheet['A1'] = "Weekly Production Report"
            weekly_sheet['A1'].font = Font(bold=True, size=16)
            weekly_sheet['A2'] = f"Week: {weekly_data.get('start_date', 'N/A')} to {weekly_data.get('end_date', 'N/A')}"
            weekly_sheet['A3'] = f"Total Weekly Production: ${weekly_data.get('total_weekly_production', 0):,.2f}"
            weekly_sheet['A4'] = f"Days with Data: {weekly_data.get('days_with_data', 0)}"
        
        # 3. MONTHLY PRODUCTION SHEET  
        if monthly_data:
            monthly_sheet['A1'] = "Monthly Production Report"
            monthly_sheet['A1'].font = Font(bold=True, size=16)
            monthly_sheet['A2'] = f"Month: {monthly_data.get('start_date', 'N/A')} to {monthly_data.get('end_date', 'N/A')}"
            monthly_sheet['A3'] = f"Total Monthly Production: ${monthly_data.get('total_monthly_production', 0):,.2f}"
            monthly_sheet['A4'] = f"Days with Data: {monthly_data.get('days_with_data', 0)}"
            
            # Clinic breakdown
            headers = ['Clinic', 'Monthly Production', 'Monthly Target', 'Achievement %']
            for col, header in enumerate(headers, 1):
                cell = monthly_sheet.cell(row=6, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.border = border
            
            row = 7
            clinic_totals = monthly_data.get('clinic_totals', {})
            for clinic_name, production in clinic_totals.items():
                target = MONTHLY_TARGETS.get(clinic_name, 0)
                achievement = (production / target * 100) if target > 0 else 0
                
                monthly_sheet.cell(row=row, column=1, value=clinic_name).border = border
                monthly_sheet.cell(row=row, column=2, value=production).border = border
                monthly_sheet.cell(row=row, column=3, value=target).border = border
                monthly_sheet.cell(row=row, column=4, value=f"{achievement:.1f}%").border = border
                row += 1
        
        # 4. MONTHLY TARGETS SHEET
        targets_sheet['A1'] = "Monthly Targets"
        targets_sheet['A1'].font = Font(bold=True, size=16)
        
        headers = ['Office', 'Monthly Target']
        for col, header in enumerate(headers, 1):
            cell = targets_sheet.cell(row=3, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = border
        
        row = 4
        for office, target in MONTHLY_TARGETS.items():
            targets_sheet.cell(row=row, column=1, value=office).border = border
            targets_sheet.cell(row=row, column=2, value=target).border = border
            row += 1
        
        # 5. EXECUTIVE SUMMARY SHEET
        summary_sheet['A1'] = "Executive Summary"
        summary_sheet['A1'].font = Font(bold=True, size=16)
        
        summary_row = 3
        if daily_data:
            summary_sheet[f'A{summary_row}'] = "Yesterday's Production:"
            summary_sheet[f'B{summary_row}'] = f"${daily_data.get('total_production', 0):,.2f}"
            summary_row += 1
            
        if weekly_data:
            summary_sheet[f'A{summary_row}'] = "This Week's Production:"
            summary_sheet[f'B{summary_row}'] = f"${weekly_data.get('total_weekly_production', 0):,.2f}"
            summary_row += 1
            
        if monthly_data:
            summary_sheet[f'A{summary_row}'] = "This Month's Production:"
            summary_sheet[f'B{summary_row}'] = f"${monthly_data.get('total_monthly_production', 0):,.2f}"
            summary_row += 1
            
            total_target = sum(MONTHLY_TARGETS.values())
            monthly_production = monthly_data.get('total_monthly_production', 0)
            overall_achievement = (monthly_production / total_target * 100) if total_target > 0 else 0
            
            summary_sheet[f'A{summary_row}'] = "Total Monthly Target:"
            summary_sheet[f'B{summary_row}'] = f"${total_target:,.2f}"
            summary_row += 1
            
            summary_sheet[f'A{summary_row}'] = "Overall Achievement:"
            summary_sheet[f'B{summary_row}'] = f"{overall_achievement:.1f}%"
        
        # Auto-adjust column widths
        for sheet in wb.worksheets:
            for column in sheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 50)
                sheet.column_dimensions[column_letter].width = adjusted_width
        
        # Save the workbook
        wb.save(output_path)
        logger.info(f"✅ Executive dashboard saved to: {output_path}")
        
    except Exception as e:
        logger.error(f"Failed to create executive Excel file: {e}")
        raise

def main():
    """Main execution function"""
    try:
        print("🏢 EXECUTIVE DASHBOARD DATA EXTRACTION")
        print("=" * 60)
        print("📍 Starting extraction process...")
        
        # Calculate dates
        daily_date, weekly_dates, monthly_dates = calculate_dates()
        
        print(f"📅 Daily Production: {daily_date}")
        print(f"📅 Weekly Production: {weekly_dates[0]} to {weekly_dates[1]}")
        print(f"📅 Monthly Production: {monthly_dates[0]} to {monthly_dates[1]}")
        print()
        
        # Initialize API client
        auth = OpenDentalAuth()
        client = OpenDentalAPIClient(auth)
        
        # Extract data
        print("🔄 Extracting production data...")
        daily_data = extract_daily_production(client, daily_date)
        weekly_data = extract_weekly_production(client, weekly_dates[0], weekly_dates[1])
        monthly_data = extract_monthly_production(client, monthly_dates[0], monthly_dates[1])
        
        # Create output directory
        output_path = POWERBI_DATASETS_DIR / "Executive.xlsx"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create Excel file
        create_executive_excel(daily_data, weekly_data, monthly_data, output_path)
        
        # Print summary
        print("\n📊 EXTRACTION SUMMARY:")
        print("=" * 40)
        if daily_data:
            print(f"✅ Daily Production: ${daily_data.get('total_production', 0):,.2f}")
        if weekly_data:
            print(f"✅ Weekly Production: ${weekly_data.get('total_weekly_production', 0):,.2f}")
        if monthly_data:
            print(f"✅ Monthly Production: ${monthly_data.get('total_monthly_production', 0):,.2f}")
            
        print(f"\n💾 Data saved to: {output_path}")
        print("🎉 Executive dashboard extraction completed!")
        
    except Exception as e:
        logger.error(f"Executive dashboard extraction failed: {e}")
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
