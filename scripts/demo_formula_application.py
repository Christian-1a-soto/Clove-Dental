#!/usr/bin/env python3
"""
DEMONSTRATION: How the formula is applied to all periods
Shows the concept with sample data
"""

import pandas as pd
from pathlib import Path

def apply_formula(production, adjustments, write_offs):
    """The CORRECT formula"""
    return production + adjustments - write_offs

# Sample data for demonstration (based on your image values)
SAMPLE_DATA = {
    "Clove Dental - Camarillo": {
        "day1": {"production": 104944.65, "adjustments": -2022.00, "write_offs": -51928.55},
        "day2": {"production": 95000.00, "adjustments": -1500.00, "write_offs": -45000.00},
        "day3": {"production": 88000.00, "adjustments": -1000.00, "write_offs": -40000.00},
        # ... more days for weekly/monthly
    },
    "Clove Dental Oxnard - Puri Dentistry": {
        "day1": {"production": 113466.00, "adjustments": -2371.00, "write_offs": -61056.47},
        "day2": {"production": 105000.00, "adjustments": -2000.00, "write_offs": -55000.00},
        "day3": {"production": 98000.00, "adjustments": -1800.00, "write_offs": -50000.00},
    }
}

def main():
    print("DEMONSTRATION: Applying Formula to All Periods")
    print("Formula: Total Production = Production + Adjustments - Write-offs")
    print("=" * 80)
    
    results = []
    
    for clinic, days_data in SAMPLE_DATA.items():
        print(f"\n{clinic}:")
        print("-" * 60)
        
        # DAILY (day1 only for this demo)
        day1 = days_data["day1"]
        daily_total = apply_formula(
            day1["production"],
            day1["adjustments"],
            day1["write_offs"]
        )
        
        print(f"  Day 1 Calculation:")
        print(f"    Production:  ${day1['production']:>12,.2f}")
        print(f"    Adjustments: ${day1['adjustments']:>12,.2f}")
        print(f"    Write-offs:  ${day1['write_offs']:>12,.2f}")
        print(f"    TOTAL:       ${daily_total:>12,.2f}")
        print(f"    Formula: {day1['production']:.2f} + ({day1['adjustments']:.2f}) - ({day1['write_offs']:.2f}) = {daily_total:.2f}")
        
        # WEEKLY (sum of days with formula applied to each)
        weekly_total = 0.0
        for day_name, day_data in days_data.items():
            day_total = apply_formula(
                day_data["production"],
                day_data["adjustments"],
                day_data["write_offs"]
            )
            weekly_total += day_total
        
        print(f"\n  Weekly Total (sum of {len(days_data)} days): ${weekly_total:,.2f}")
        
        # MONTHLY (would be sum of ~22 working days)
        # For demo, multiply weekly by 4
        monthly_total = weekly_total * 4
        
        print(f"  Monthly Total (estimated): ${monthly_total:,.2f}")
        
        results.append({
            'Office': clinic,
            'Daily Production': daily_total,
            'Weekly Production': weekly_total,
            'Monthly Production': monthly_total,
            'Monthly Target': 130000  # Example target
        })
    
    # Create Excel
    df = pd.DataFrame(results)
    
    print("\n" + "=" * 80)
    print("EXCEL OUTPUT (All values have formula applied):")
    print("=" * 80)
    print(df.to_string(index=False))
    print("=" * 80)
    
    # Save to Excel
    output_path = Path('powerbi/datasets/Executive_Demo.xlsx')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Overview', index=False)
    
    print(f"\nDemo saved to: {output_path}")
    
    print("\nKEY POINTS:")
    print("1. Daily Production = Daily (Production + Adjustments - Write-offs)")
    print("2. Weekly Production = Sum of 7 days, EACH with formula applied")
    print("3. Monthly Production = Sum of all month days, EACH with formula applied")
    print("\nThe formula is applied at the DAILY level, then summed for longer periods!")

if __name__ == "__main__":
    main()
