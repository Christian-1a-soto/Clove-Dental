#!/usr/bin/env python3
"""
DEMONSTRATION: CORRECT Formula
Total Production = Production - Adjustments - Write-offs
"""

import pandas as pd
from pathlib import Path

def correct_formula(production, adjustments, write_offs):
    """
    CORRECT FORMULA:
    Total Production = Production - Adjustments - Write-offs
    """
    return production - adjustments - write_offs

# Example data based on your input
EXAMPLE_DATA = {
    "Clove Dental Oxnard - Puri Dentistry": {
        "monthly": {
            "production": 131228.50,
            "adjustments": 3225.80,
            "write_offs": 70897.32
        }
    },
    "Clove Dental - Camarillo": {
        "daily": {
            "production": 104944.65,
            "adjustments": 2022.00,
            "write_offs": 51928.55
        }
    }
}

def main():
    print("CORRECT FORMULA DEMONSTRATION")
    print("Formula: Total Production = Production - Adjustments - Write-offs")
    print("=" * 80)
    
    # Example 1: Your specific example
    print("\nEXAMPLE 1: Clove Dental Oxnard - Puri Dentistry (Monthly)")
    print("-" * 60)
    oxnard = EXAMPLE_DATA["Clove Dental Oxnard - Puri Dentistry"]["monthly"]
    
    print(f"  Production:     ${oxnard['production']:>12,.2f}")
    print(f"  - Adjustments:  ${oxnard['adjustments']:>12,.2f}")
    print(f"  - Write-offs:   ${oxnard['write_offs']:>12,.2f}")
    print(f"  " + "=" * 40)
    
    total = correct_formula(oxnard['production'], oxnard['adjustments'], oxnard['write_offs'])
    print(f"  TOTAL:          ${total:>12,.2f}")
    
    print(f"\n  Calculation: {oxnard['production']:.2f} - {oxnard['adjustments']:.2f} - {oxnard['write_offs']:.2f}")
    print(f"             = {total:.2f}")
    
    # Example 2: Daily calculation
    print("\n\nEXAMPLE 2: Clove Dental - Camarillo (Daily)")
    print("-" * 60)
    camarillo = EXAMPLE_DATA["Clove Dental - Camarillo"]["daily"]
    
    print(f"  Production:     ${camarillo['production']:>12,.2f}")
    print(f"  - Adjustments:  ${camarillo['adjustments']:>12,.2f}")
    print(f"  - Write-offs:   ${camarillo['write_offs']:>12,.2f}")
    print(f"  " + "=" * 40)
    
    daily_total = correct_formula(camarillo['production'], camarillo['adjustments'], camarillo['write_offs'])
    print(f"  TOTAL:          ${daily_total:>12,.2f}")
    
    print(f"\n  Calculation: {camarillo['production']:.2f} - {camarillo['adjustments']:.2f} - {camarillo['write_offs']:.2f}")
    print(f"             = {daily_total:.2f}")
    
    # Show how it applies to all periods
    print("\n\nAPPLYING TO ALL PERIODS:")
    print("-" * 60)
    
    # If this was daily data
    print(f"  Daily Production:   ${daily_total:>12,.2f}")
    
    # Weekly = sum of 5 days (each with formula applied)
    weekly_total = daily_total * 5
    print(f"  Weekly Production:  ${weekly_total:>12,.2f} (5 days)")
    
    # Monthly = sum of 22 days (each with formula applied)
    monthly_total = daily_total * 22
    print(f"  Monthly Production: ${monthly_total:>12,.2f} (22 days)")
    
    print("\n" + "=" * 80)
    print("KEY POINTS:")
    print("1. The formula is: Production MINUS Adjustments MINUS Write-offs")
    print("2. Apply formula to EACH DAY first")
    print("3. Sum the corrected daily values for weekly/monthly totals")
    print("4. Do NOT sum raw values and then apply formula")
    
    # Create sample Excel
    excel_data = [
        {
            'Office': 'Clove Dental Oxnard - Puri Dentistry',
            'Daily Production': total / 22,  # Monthly divided by 22 days
            'Weekly Production': (total / 22) * 5,
            'Monthly Production': total,
            'Monthly Target': 225000
        },
        {
            'Office': 'Clove Dental - Camarillo',
            'Daily Production': daily_total,
            'Weekly Production': weekly_total,
            'Monthly Production': monthly_total,
            'Monthly Target': 130000
        }
    ]
    
    df = pd.DataFrame(excel_data)
    
    print("\nSAMPLE EXCEL OUTPUT:")
    print("=" * 80)
    print(df.to_string(index=False))
    print("=" * 80)
    
    print("\n✓ This is the CORRECT way to calculate production!")

if __name__ == "__main__":
    main()
