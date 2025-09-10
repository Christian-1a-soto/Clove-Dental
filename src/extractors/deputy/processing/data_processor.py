"""
Deputy Data Processor Module

Processes raw Deputy API data into executive insights and KPIs.
Transforms detailed timesheets into actionable dashboard intelligence.
"""

import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from collections import defaultdict
from ..models.workforce_data import WorkforceMetrics, WorkforceSummary, DeputyDataTransformer
from config.settings import DEPUTY_OFFICE_MAPPING

# Set up logger
logger = logging.getLogger(__name__)


class DeputyDataProcessor:
    """
    Processes raw Deputy timesheet data into executive dashboard insights.
    Enhanced with salary data and financial analytics for complete business intelligence.
    """
    
    def __init__(self):
        """Initialize the data processor"""
        self.office_mapping = DEPUTY_OFFICE_MAPPING
        logger.info("Deputy data processor initialized")
    
    def process_raw_timesheets(self, raw_data: List[Dict]) -> Tuple[List[WorkforceMetrics], Dict[str, List[WorkforceMetrics]]]:
        """
        Process raw timesheet data into structured workforce metrics.
        
        Args:
            raw_data: Raw timesheet data from Deputy API
            
        Returns:
            Tuple of (all_metrics, metrics_by_office)
        """
        all_metrics = []
        metrics_by_office = defaultdict(list)
        
        logger.info(f"Processing {len(raw_data)} raw timesheet records")
        
        valid_count = 0
        invalid_count = 0
        
        for raw_record in raw_data:
            # Extract only the 5 essential fields
            metrics = DeputyDataTransformer.extract_essential_fields(raw_record)
            
            if metrics:
                # Map office name to standard format
                mapped_office = self.office_mapping.get(metrics.office, metrics.office)
                metrics.office = mapped_office
                
                all_metrics.append(metrics)
                metrics_by_office[mapped_office].append(metrics)
                valid_count += 1
            else:
                invalid_count += 1
        
        # Calculate salary statistics
        total_labor_cost = sum(m.total_cost() for m in all_metrics)
        avg_hourly_rate = sum(m.hourly_rate for m in all_metrics) / len(all_metrics) if all_metrics else 0.0
        
        logger.info(f"✅ Processed {valid_count} valid records, {invalid_count} invalid records")
        logger.info(f"💰 Total labor cost: ${total_labor_cost:.2f}, Avg hourly rate: ${avg_hourly_rate:.2f}")
        return all_metrics, dict(metrics_by_office)
    
    def calculate_office_summaries(self, metrics_by_office: Dict[str, List[WorkforceMetrics]], date: str) -> List[WorkforceSummary]:
        """
        Calculate office-level summaries for executive dashboard.
        
        Args:
            metrics_by_office: Workforce metrics grouped by office
            date: Date string for the summary
            
        Returns:
            List of office summaries with executive insights
        """
        summaries = []
        
        logger.info(f"Calculating summaries for {len(metrics_by_office)} offices")
        
        for office_name, office_metrics in metrics_by_office.items():
            summary = DeputyDataTransformer.create_office_summary(
                office_metrics, office_name, date
            )
            summaries.append(summary)
            
            logger.info(f"✅ {office_name}: {summary.total_employees} employees, "
                       f"{summary.efficiency_score}% efficiency, ${summary.total_labor_cost:.0f} cost, {summary.performance_level}")
        
        return summaries
    
    def calculate_company_totals(self, office_summaries: List[WorkforceSummary], date: str) -> WorkforceSummary:
        """
        Calculate company-wide totals for executive overview.
        
        Args:
            office_summaries: List of office summaries
            date: Date string for the summary
            
        Returns:
            Company-wide summary
        """
        if not office_summaries:
            logger.warning("No office summaries available for company totals")
            return WorkforceSummary(
                date=date,
                office="COMPANY TOTAL",
                total_employees=0,
                doctors_count=0,
                hygienists_count=0,
                support_staff_count=0,
                efficiency_score=0.0,
                compliance_rate=0.0,
                total_labor_cost=0.0,
                avg_hourly_rate=0.0,
                cost_per_employee=0.0,
                budget_utilization=0.0,
                cost_efficiency_score=0.0,
                performance_level="No Data",
                alert_status="Red",
                trend_direction="Unknown",
                trend_percentage=0.0
            )
        
        # Calculate company totals
        total_employees = sum(s.total_employees for s in office_summaries)
        total_doctors = sum(s.doctors_count for s in office_summaries)
        total_hygienists = sum(s.hygienists_count for s in office_summaries)
        total_support = sum(s.support_staff_count for s in office_summaries)
        
        # Calculate weighted averages for performance metrics
        total_records = sum(s.total_employees for s in office_summaries)
        if total_records > 0:
            avg_efficiency = sum(s.efficiency_score * s.total_employees for s in office_summaries) / total_records
            avg_compliance = sum(s.compliance_rate * s.total_employees for s in office_summaries) / total_records
        else:
            avg_efficiency = 0.0
            avg_compliance = 0.0
        
        # 💰 Calculate financial aggregates
        total_labor_cost = sum(s.total_labor_cost for s in office_summaries)
        total_hourly_cost = sum(s.avg_hourly_rate * s.total_employees for s in office_summaries)
        company_avg_hourly_rate = total_hourly_cost / total_employees if total_employees > 0 else 0.0
        company_cost_per_employee = total_labor_cost / total_employees if total_employees > 0 else 0.0
        
        # Company budget utilization (weighted average)
        if total_employees > 0:
            company_budget_utilization = sum(s.budget_utilization * s.total_employees for s in office_summaries) / total_employees
        else:
            company_budget_utilization = 0.0
        
        # Company cost efficiency (productivity per dollar)
        company_cost_efficiency = avg_efficiency / total_labor_cost if total_labor_cost > 0 else 0.0
        
        # Determine company performance level (enhanced with financial criteria)
        offices_needing_attention = sum(1 for s in office_summaries if s.needs_attention())
        offices_over_budget = sum(1 for s in office_summaries if s.budget_utilization > 110)
        
        if (offices_needing_attention == 0 and offices_over_budget == 0 and company_budget_utilization <= 100):
            performance_level = "Excellent"
            alert_status = "Green"
        elif (offices_needing_attention <= len(office_summaries) * 0.2 and 
              offices_over_budget <= len(office_summaries) * 0.1 and 
              company_budget_utilization <= 105):
            performance_level = "Good"
            alert_status = "Yellow"
        else:
            performance_level = "Needs Attention"
            alert_status = "Red"
        
        # Override for severe budget issues
        if company_budget_utilization > 120 or offices_over_budget > len(office_summaries) * 0.3:
            performance_level = "Over Budget"
            alert_status = "Red"
        
        company_summary = WorkforceSummary(
            date=date,
            office="COMPANY TOTAL",
            total_employees=total_employees,
            doctors_count=total_doctors,
            hygienists_count=total_hygienists,
            support_staff_count=total_support,
            efficiency_score=round(avg_efficiency, 1),
            compliance_rate=round(avg_compliance, 1),
            total_labor_cost=round(total_labor_cost, 2),
            avg_hourly_rate=round(company_avg_hourly_rate, 2),
            cost_per_employee=round(company_cost_per_employee, 2),
            budget_utilization=round(company_budget_utilization, 1),
            cost_efficiency_score=round(company_cost_efficiency, 4),
            performance_level=performance_level,
            alert_status=alert_status,
            trend_direction="Stable",  # TODO: Calculate from historical data
            trend_percentage=0.0       # TODO: Calculate from historical data
        )
        
        logger.info(f"✅ Company totals: {total_employees} employees, "
                   f"{avg_efficiency:.1f}% efficiency, ${total_labor_cost:.0f} total cost, "
                   f"{company_budget_utilization:.1f}% budget utilization, {performance_level}")
        
        return company_summary
    
    def generate_executive_insights(self, office_summaries: List[WorkforceSummary]) -> Dict[str, any]:
        """
        Generate executive insights and alerts from office summaries.
        
        Args:
            office_summaries: List of office summaries
            
        Returns:
            Dict containing executive insights and alerts
        """
        insights = {
            'top_performers': [],
            'needs_attention': [],
            'key_metrics': {},
            'financial_metrics': {},
            'alerts': [],
            'recommendations': []
        }
        
        if not office_summaries:
            return insights
        
        # Identify top performers (by cost efficiency)
        top_performers = sorted(office_summaries, 
                              key=lambda x: x.cost_efficiency_score, 
                              reverse=True)[:3]
        insights['top_performers'] = [
            {'office': p.office, 'efficiency': p.efficiency_score, 
             'cost_efficiency': p.cost_efficiency_score, 'roi': p.roi_indicator()}
            for p in top_performers
        ]
        
        # Identify offices needing attention (including budget issues)
        needs_attention = [s for s in office_summaries if s.needs_attention()]
        insights['needs_attention'] = [
            {'office': s.office, 'efficiency': s.efficiency_score, 
             'compliance': s.compliance_rate, 'budget_utilization': s.budget_utilization,
             'alert_reason': 'Budget' if s.budget_utilization > 110 else 'Performance'}
            for s in needs_attention
        ]
        
        # Calculate key metrics
        total_offices = len(office_summaries)
        avg_efficiency = sum(s.efficiency_score for s in office_summaries) / total_offices
        avg_compliance = sum(s.compliance_rate for s in office_summaries) / total_offices
        
        insights['key_metrics'] = {
            'total_offices': total_offices,
            'avg_efficiency': round(avg_efficiency, 1),
            'avg_compliance': round(avg_compliance, 1),
            'offices_on_track': total_offices - len(needs_attention),
            'offices_needing_help': len(needs_attention)
        }
        
        # 💰 Calculate financial metrics
        total_cost = sum(s.total_labor_cost for s in office_summaries)
        avg_cost_per_employee = sum(s.cost_per_employee for s in office_summaries) / total_offices
        avg_budget_utilization = sum(s.budget_utilization for s in office_summaries) / total_offices
        offices_over_budget = sum(1 for s in office_summaries if s.budget_utilization > 100)
        
        insights['financial_metrics'] = {
            'total_labor_cost': round(total_cost, 2),
            'avg_cost_per_employee': round(avg_cost_per_employee, 2),
            'avg_budget_utilization': round(avg_budget_utilization, 1),
            'offices_over_budget': offices_over_budget,
            'offices_under_budget': total_offices - offices_over_budget,
            'estimated_monthly_cost': round(total_cost * 30, 2)  # Daily * 30 days
        }
        
        # Generate alerts (enhanced with financial alerts)
        if len(needs_attention) > 0:
            insights['alerts'].append(f"🟡 {len(needs_attention)} offices need management attention")
        
        offices_without_hygienists = [s for s in office_summaries if s.hygienists_count == 0]
        if len(offices_without_hygienists) > 0:
            insights['alerts'].append(f"🔴 {len(offices_without_hygienists)} offices missing hygienist coverage")
        
        low_compliance = [s for s in office_summaries if s.compliance_rate < 95]
        if len(low_compliance) > 0:
            insights['alerts'].append(f"🟡 {len(low_compliance)} offices below compliance threshold")
        
        # 💰 Financial alerts
        if offices_over_budget > 0:
            insights['alerts'].append(f"💰 {offices_over_budget} offices over budget")
        
        high_cost_offices = [s for s in office_summaries if s.cost_per_employee > 500]
        if len(high_cost_offices) > 0:
            insights['alerts'].append(f"💸 {len(high_cost_offices)} offices with high cost per employee (>$500)")
        
        if avg_budget_utilization > 110:
            insights['alerts'].append(f"⚠️ Company-wide budget utilization at {avg_budget_utilization:.1f}%")
        
        # Generate recommendations (enhanced with financial recommendations)
        if avg_efficiency < 90:
            insights['recommendations'].append("Consider workforce optimization training")
        
        if len(offices_without_hygienists) > 0:
            insights['recommendations'].append("Evaluate hygienist staffing needs")
        
        # 💰 Financial recommendations
        if avg_budget_utilization > 105:
            insights['recommendations'].append("Review budget allocations - running over target")
        
        if offices_over_budget > total_offices * 0.3:  # 30% of offices over budget
            insights['recommendations'].append("Conduct company-wide cost optimization review")
        
        low_roi_offices = [s for s in office_summaries if s.cost_efficiency_score < 0.2]
        if len(low_roi_offices) > 0:
            insights['recommendations'].append(f"Focus on improving ROI in {len(low_roi_offices)} underperforming offices")
        
        logger.info(f"Generated insights: {len(insights['alerts'])} alerts, "
                   f"{len(insights['recommendations'])} recommendations, "
                   f"${insights['financial_metrics']['total_labor_cost']:.0f} total labor cost")
        
        return insights
    
    def process_complete_dataset(self, raw_data: List[Dict], date: str) -> Dict[str, any]:
        """
        Process complete dataset from raw timesheets to executive insights.
        
        Args:
            raw_data: Raw timesheet data from Deputy API
            date: Date string for processing
            
        Returns:
            Complete processed dataset with metrics, summaries, and insights
        """
        logger.info(f"Processing complete Deputy dataset for {date}")
        
        # Step 1: Process raw data into structured metrics
        all_metrics, metrics_by_office = self.process_raw_timesheets(raw_data)
        
        # Step 2: Calculate office-level summaries
        office_summaries = self.calculate_office_summaries(metrics_by_office, date)
        
        # Step 3: Calculate company totals
        company_totals = self.calculate_company_totals(office_summaries, date)
        
        # Step 4: Generate executive insights
        insights = self.generate_executive_insights(office_summaries)
        
        result = {
            'raw_metrics': all_metrics,
            'metrics_by_office': metrics_by_office,
            'office_summaries': office_summaries,
            'company_totals': company_totals,
            'executive_insights': insights,
            'processing_date': date,
            'total_records_processed': len(raw_data),
            'valid_records': len(all_metrics)
        }
        
        logger.info(f"✅ Complete dataset processed: {len(all_metrics)} metrics, "
                   f"{len(office_summaries)} office summaries")
        
        return result
