#!/usr/bin/env python3
"""
STEP 1: Extract RAW data - Using SAMPLE data for demonstration
This shows the structure of what we need to extract
"""

import pandas as pd
import json
from pathlib import Path
from datetime import datetime

# Sample raw data structure (what we would get from API)
SAMPLE_RAW_DATA = {
    "Clove Dental Oxnard - Puri Dentistry": {
        "daily": {
            "production": 113466.00,
            "adjustments": 2371.00,
            "write_offs": 61056.47
        },
        "weekly": {  # Sum of 5 days
            "production": 567330.00,
            "adjustments": 11855.00,
            "write_offs": 305282.35
        },
        "monthly": {  # Your example data
            "production": 131228.50,
            "adjustments": 3225.80,
            "write_offs": 70897.32
        }
    },
    "Clove Dental - Beverly Hills": {
        "daily": {
            "production": 47740.00,
            "adjustments": 1200.00,
            "write_offs": 30505.71
        },
        "weekly": {
            "production": 238700.00,
            "adjustments": 6000.00,
            "write_offs": 152528.55
        },
        "monthly": {
            "production": 1050280.00,
            "adjustments": 26400.00,
            "write_offs": 671125.62
        }
    },
    "Clove Dental - Encino": {
        "daily": {
            "production": 47900.52,
            "adjustments": 4600.00,
            "write_offs": 20233.31
        },
        "weekly": {
            "production": 239502.60,
            "adjustments": 23000.00,
            "write_offs": 101166.55
        },
        "monthly": {
            "production": 1053811.44,
            "adjustments": 101200.00,
            "write_offs": 445333.22
        }
    },
    "Clove Dental - Sherman Oaks": {
        "daily": {
            "production": 39541.00,
            "adjustments": 1500.00,
            "write_offs": 15741.56
        },
        "weekly": {
            "production": 197705.00,
            "adjustments": 7500.00,
            "write_offs": 78707.80
        },
        "monthly": {
            "production": 869902.00,
            "adjustments": 33000.00,
            "write_offs": 346314.32
        }
    },
    "Clove Dental - Santa Monica": {
        "daily": {
            "production": 35296.00,
            "adjustments": 79.50,
            "write_offs": 15909.52
        },
        "weekly": {
            "production": 176480.00,
            "adjustments": 397.50,
            "write_offs": 79547.60
        },
        "monthly": {
            "production": 776512.00,
            "adjustments": 1749.00,
            "write_offs": 350009.44
        }
    },
    "Clove Dental Ventura - Hillview": {
        "daily": {
            "production": 63963.00,
            "adjustments": 1000.00,
            "write_offs": 33118.46
        },
        "weekly": {
            "production": 319815.00,
            "adjustments": 5000.00,
            "write_offs": 165592.30
        },
        "monthly": {
            "production": 1407186.00,
            "adjustments": 22000.00,
            "write_offs": 728606.12
        }
    },
    "Clove Dental - Riverpark": {
        "daily": {
            "production": 67297.50,
            "adjustments": 8112.00,
            "write_offs": 23309.90
        },
        "weekly": {
            "production": 336487.50,
            "adjustments": 40560.00,
            "write_offs": 116549.50
        },
        "monthly": {
            "production": 1480545.00,
            "adjustments": 178464.00,
            "write_offs": 512817.80
        }
    },
    "Clove Dental Thousand Oaks-Marin": {
        "daily": {
            "production": 70329.00,
            "adjustments": 3512.50,
            "write_offs": 30545.32
        },
        "weekly": {
            "production": 351645.00,
            "adjustments": 17562.50,
            "write_offs": 152726.60
        },
        "monthly": {
            "production": 1547238.00,
            "adjustments": 77275.00,
            "write_offs": 671997.04
        }
    },
    "Clove Dental - Camarillo": {
        "daily": {
            "production": 104944.65,
            "adjustments": 2022.00,
            "write_offs": 51928.55
        },
        "weekly": {
            "production": 524723.25,
            "adjustments": 10110.00,
            "write_offs": 259642.75
        },
        "monthly": {
            "production": 2308782.30,
            "adjustments": 44484.00,
            "write_offs": 1142428.10
        }
    }
}

def main():
    print("=" * 80)
    print("STEP 1: EXTRACTING RAW DATA (Sample Data)")
    print("=" * 80)
    print("Extracting: Production, Adjustments, Write-offs")
    print("For periods: Daily, Weekly, Monthly")
    print()
    
    # Prepare data for Excel
    excel_data = []
    
    for clinic, periods in SAMPLE_RAW_DATA.items():
        row = {
            'Office': clinic,
            # Daily raw values
            'Daily_Production': periods['daily']['production'],
            'Daily_Adjustments': periods['daily']['adjustments'],
            'Daily_WriteOffs': periods['daily']['write_offs'],
            # Weekly raw values
            'Weekly_Production': periods['weekly']['production'],
            'Weekly_Adjustments': periods['weekly']['adjustments'],
            'Weekly_WriteOffs': periods['weekly']['write_offs'],
            # Monthly raw values
            'Monthly_Production': periods['monthly']['production'],
            'Monthly_Adjustments': periods['monthly']['adjustments'],
            'Monthly_WriteOffs': periods['monthly']['write_offs']
        }
        excel_data.append(row)
    
    # Create DataFrame
    df = pd.DataFrame(excel_data)
    
    # Save to Excel
    output_dir = Path('powerbi/datasets')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_excel = output_dir / "raw_production_data.xlsx"
    with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Raw_Data', index=False)
    
    print(f"1. Saved raw data to: {output_excel}")
    
    # Save to JSON
    output_json = output_dir / "raw_production_data.json"
    with open(output_json, 'w') as f:
        json_data = {
            'extraction_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'data': SAMPLE_RAW_DATA
        }
        json.dump(json_data, f, indent=2)
    
    print(f"2. Saved raw data to: {output_json}")
    
    # Display sample
    print("\n" + "=" * 80)
    print("RAW DATA SAMPLE:")
    print("=" * 80)
    
    # Show first clinic as example
    first_clinic = "Clove Dental Oxnard - Puri Dentistry"
    data = SAMPLE_RAW_DATA[first_clinic]
    
    print(f"\nClinic: {first_clinic}")
    print("\nDAILY RAW DATA:")
    print(f"  Production:  ${data['daily']['production']:>12,.2f}")
    print(f"  Adjustments: ${data['daily']['adjustments']:>12,.2f}")
    print(f"  Write-offs:  ${data['daily']['write_offs']:>12,.2f}")
    
    print("\nWEEKLY RAW DATA (5 days aggregated):")
    print(f"  Production:  ${data['weekly']['production']:>12,.2f}")
    print(f"  Adjustments: ${data['weekly']['adjustments']:>12,.2f}")
    print(f"  Write-offs:  ${data['weekly']['write_offs']:>12,.2f}")
    
    print("\nMONTHLY RAW DATA (Your example):")
    print(f"  Production:  ${data['monthly']['production']:>12,.2f}")
    print(f"  Adjustments: ${data['monthly']['adjustments']:>12,.2f}")
    print(f"  Write-offs:  ${data['monthly']['write_offs']:>12,.2f}")
    
    # Show what the formula will do
    print("\n" + "-" * 40)
    print("FORMULA TO APPLY (Next Step):")
    print("Total Production = Production - Adjustments - Write-offs")
    
    monthly_total = (data['monthly']['production'] - 
                    data['monthly']['adjustments'] - 
                    data['monthly']['write_offs'])
    
    print(f"\nMonthly Example: {data['monthly']['production']:.2f} - {data['monthly']['adjustments']:.2f} - {data['monthly']['write_offs']:.2f}")
    print(f"               = {monthly_total:.2f}")
    
    print("\n" + "=" * 80)
    print("STEP 1 COMPLETE!")
    print("Raw data files created:")
    print(f"  - {output_excel}")
    print(f"  - {output_json}")
    print("\nNext: Run apply_formula.py to calculate Total Production")
    print("=" * 80)

if __name__ == "__main__":
    main()
