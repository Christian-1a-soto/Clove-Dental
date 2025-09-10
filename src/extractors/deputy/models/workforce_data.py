"""
Deputy Workforce Data Models

Data structures for representing workforce metrics and summaries
focused on the 5 essential fields for executive dashboards.
"""

from typing import Dict, List, Optional, NamedTuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class WorkforceMetrics:
    """
    Core workforce metrics for a single employee timesheet record.
    Enhanced with salary data for complete financial analysis.
    """
    date: str
    office: str
    employee_name: str
    role: str
    hours_worked: float
    is_approved: bool
    
    # 💰 SALARY DATA FIELDS
    labor_cost: float        # Base cost from Deputy 'Cost' field
    additional_costs: float  # Benefits/taxes from Deputy 'OnCost' field
    hourly_rate: float       # Calculated rate per hour
    
    def efficiency_score(self) -> float:
        """Calculate efficiency percentage (hours worked vs 8-hour standard)"""
        standard_hours = 8.0
        return min((self.hours_worked / standard_hours) * 100, 150.0)  # Cap at 150%
    
    def efficiency_category(self) -> str:
        """Categorize efficiency for dashboard display"""
        score = self.efficiency_score()
        if score >= 95:
            return "High"
        elif score >= 85:
            return "Medium"
        else:
            return "Low"
    
    def total_cost(self) -> float:
        """Calculate total labor cost (base + additional)"""
        return self.labor_cost + self.additional_costs
    
    def cost_per_hour(self) -> float:
        """Calculate cost per hour worked"""
        if self.hours_worked > 0:
            return self.total_cost() / self.hours_worked
        return 0.0
    
    def cost_efficiency_ratio(self) -> float:
        """Calculate cost efficiency (productivity per dollar spent)"""
        total_cost = self.total_cost()
        if total_cost > 0:
            return self.efficiency_score() / total_cost
        return 0.0


@dataclass 
class WorkforceSummary:
    """
    Office-level workforce summary for executive dashboard.
    Enhanced with financial metrics for complete business intelligence.
    """
    date: str
    office: str
    
    # Workforce Composition
    total_employees: int
    doctors_count: int
    hygienists_count: int
    support_staff_count: int
    
    # Performance Metrics (percentages, not raw numbers)
    efficiency_score: float  # Average efficiency percentage
    compliance_rate: float   # Percentage of approved timesheets
    
    # 💰 FINANCIAL METRICS
    total_labor_cost: float      # Total cost for this office/date
    avg_hourly_rate: float       # Average hourly rate across staff
    cost_per_employee: float     # Average cost per employee
    budget_utilization: float    # Percentage of budget used
    cost_efficiency_score: float # Productivity per dollar spent
    
    # Executive Indicators
    performance_level: str   # "Excellent", "Good", "Needs Attention"
    alert_status: str       # "Green", "Yellow", "Red"
    
    # Trends (compared to previous period)
    trend_direction: str    # "Improving", "Stable", "Declining"
    trend_percentage: float # +/- percentage change
    
    def needs_attention(self) -> bool:
        """Determine if this office needs management attention"""
        return (self.efficiency_score < 90 or 
                self.compliance_rate < 95 or
                self.budget_utilization > 110 or  # Over budget
                self.alert_status == "Red")
    
    def roi_indicator(self) -> str:
        """Return ROI status for financial dashboard"""
        if self.cost_efficiency_score >= 1.0 and self.budget_utilization <= 100:
            return "💰 High ROI"
        elif self.cost_efficiency_score >= 0.8 and self.budget_utilization <= 105:
            return "📈 Good ROI"
        else:
            return "⚠️ Low ROI"
    
    def performance_indicator(self) -> str:
        """Get performance indicator for dashboard"""
        if (self.efficiency_score >= 95 and 
            self.compliance_rate >= 97 and 
            self.budget_utilization <= 100):
            return "🟢 Excellent"
        elif (self.efficiency_score >= 90 and 
              self.compliance_rate >= 95 and 
              self.budget_utilization <= 105):
            return "🟡 Good"
        else:
            return "🔴 Needs Attention"


class DeputyDataTransformer:
    """
    Transforms raw Deputy API data into executive dashboard insights.
    Converts detailed timesheets into actionable intelligence.
    """
    
    @staticmethod
    def extract_essential_fields(raw_record: Dict) -> Optional[WorkforceMetrics]:
        """
        Extract essential fields including salary data from raw Deputy data.
        Returns None if record is invalid or missing critical data.
        """
        try:
            # Extract core fields
            date = raw_record['Date'][:10]  # Just date part
            office = raw_record['_DPMetaData']['OperationalUnitInfo']['CompanyName']
            employee_name = raw_record['_DPMetaData']['EmployeeInfo']['DisplayName']
            role = raw_record['_DPMetaData']['OperationalUnitInfo']['OperationalUnitName']
            hours_worked = raw_record.get('TotalTime', 0) or 0
            is_approved = raw_record.get('TimeApproved', False)
            
            # 💰 Extract salary data
            labor_cost = float(raw_record.get('Cost', 0) or 0)
            additional_costs = float(raw_record.get('OnCost', 0) or 0)
            
            # Calculate hourly rate
            hourly_rate = 0.0
            if hours_worked > 0 and labor_cost > 0:
                hourly_rate = labor_cost / float(hours_worked)
            
            return WorkforceMetrics(
                date=date,
                office=office,
                employee_name=employee_name,
                role=role,
                hours_worked=float(hours_worked),
                is_approved=bool(is_approved),
                labor_cost=labor_cost,
                additional_costs=additional_costs,
                hourly_rate=hourly_rate
            )
            
        except (KeyError, TypeError, ValueError) as e:
            return None
    
    @staticmethod
    def create_office_summary(office_metrics: List[WorkforceMetrics], office_name: str, date: str) -> WorkforceSummary:
        """
        Create executive summary for an office from individual metrics.
        Enhanced with financial analysis and cost intelligence.
        """
        if not office_metrics:
            return WorkforceSummary(
                date=date,
                office=office_name,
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
        
        # Calculate counts
        total_employees = len(set(m.employee_name for m in office_metrics))
        doctors_count = len(set(m.employee_name for m in office_metrics if m.role.lower() in ['dentist', 'doctor']))
        hygienists_count = len(set(m.employee_name for m in office_metrics if m.role.lower() == 'hygienist'))
        support_staff_count = total_employees - doctors_count - hygienists_count
        
        # Calculate performance metrics (percentages, not raw numbers)
        efficiency_scores = [m.efficiency_score() for m in office_metrics]
        avg_efficiency = sum(efficiency_scores) / len(efficiency_scores)
        
        approved_count = sum(1 for m in office_metrics if m.is_approved)
        compliance_rate = (approved_count / len(office_metrics)) * 100
        
        # 💰 Calculate financial metrics
        total_labor_cost = sum(m.total_cost() for m in office_metrics)
        
        # Calculate average hourly rate (weighted by hours)
        total_hours = sum(m.hours_worked for m in office_metrics)
        total_labor_base = sum(m.labor_cost for m in office_metrics)
        avg_hourly_rate = total_labor_base / total_hours if total_hours > 0 else 0.0
        
        cost_per_employee = total_labor_cost / total_employees if total_employees > 0 else 0.0
        
        # Budget utilization (assuming $400/day budget per employee)
        expected_budget = total_employees * 400.0  # $400 per employee per day
        budget_utilization = (total_labor_cost / expected_budget * 100) if expected_budget > 0 else 0.0
        
        # Cost efficiency score (productivity per dollar)
        cost_efficiency_score = avg_efficiency / total_labor_cost if total_labor_cost > 0 else 0.0
        
        # Determine performance level and alert status (enhanced with cost)
        if (avg_efficiency >= 95 and compliance_rate >= 97 and budget_utilization <= 100):
            performance_level = "Excellent"
            alert_status = "Green"
        elif (avg_efficiency >= 90 and compliance_rate >= 95 and budget_utilization <= 105):
            performance_level = "Good" 
            alert_status = "Yellow"
        else:
            performance_level = "Needs Attention"
            alert_status = "Red"
        
        # Override alert if severely over budget
        if budget_utilization > 120:
            alert_status = "Red"
            performance_level = "Over Budget"
        
        return WorkforceSummary(
            date=date,
            office=office_name,
            total_employees=total_employees,
            doctors_count=doctors_count,
            hygienists_count=hygienists_count,
            support_staff_count=support_staff_count,
            efficiency_score=round(avg_efficiency, 1),
            compliance_rate=round(compliance_rate, 1),
            total_labor_cost=round(total_labor_cost, 2),
            avg_hourly_rate=round(avg_hourly_rate, 2),
            cost_per_employee=round(cost_per_employee, 2),
            budget_utilization=round(budget_utilization, 1),
            cost_efficiency_score=round(cost_efficiency_score, 4),
            performance_level=performance_level,
            alert_status=alert_status,
            trend_direction="Stable",  # TODO: Calculate from historical data
            trend_percentage=0.0       # TODO: Calculate from historical data
        )
