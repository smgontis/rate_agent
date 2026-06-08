import json
import pandas as pd
from pathlib import Path
import re

# Configuration
GENDER = "M"
BAND = 1
UW_CLASS = "X"
RATE_TYPE = "CM"

def parse_percentage(value_str):
    """Convert percentage string to decimal"""
    if isinstance(value_str, str):
        return float(value_str.replace("%", "")) / 100
    return float(value_str) / 100

def extract_age_range(field_name):
    """Extract age range from field name like 'age_0_70' or 'age_71_75'"""
    match = re.search(r'age_(\d+)_(\d+)(?!_durations)', field_name)
    if match:
        start = int(match.group(1))
        end = int(match.group(2))
        return list(range(start, end + 1))
    return []

def has_nonzero_issue_age_rates(fyp_data):
    """Check if FYP data has any non-zero rates"""
    for field_name, rate_value in fyp_data.items():
        if field_name.startswith("age_") and not "duration" in field_name:
            rate = parse_percentage(rate_value)
            if rate != 0:
                return True
    return False

def has_nonzero_duration_rates(ty2p_data):
    """Check if TY2P data has any non-zero rates"""
    for field_name, rate_value in ty2p_data.items():
        if "age_" in field_name and "duration" in field_name:
            rate = parse_percentage(rate_value)
            if rate != 0:
                return True
    return False

def process_issue_age_rates(json_data, base_path):
    """Process FYP records to create Issue Age rates"""
    count = 0

    for product_code, plans in json_data.items():
        for plan_code, categories in plans.items():
            for category, types in categories.items():
                if "FYP" in types:
                    fyp_data = types["FYP"]
                    rate_id = fyp_data.get("Ratefile")

                    # Skip if ZERO or all rates are 0%
                    if not rate_id or rate_id == "ZERO" or not has_nonzero_issue_age_rates(fyp_data):
                        print(f"  SKIP Issue Age: {product_code}/{plan_code}/{category} (Ratefile: {rate_id})")
                        continue

                    # Collect all age fields and their rates
                    age_rates = {}
                    for field_name, rate_value in fyp_data.items():
                        if field_name.startswith("age_") and "duration" not in field_name:
                            ages = extract_age_range(field_name)
                            rate = parse_percentage(rate_value)
                            for age in ages:
                                age_rates[age] = rate

                    # Create records for each age
                    records = []
                    for age in sorted(age_rates.keys()):
                        records.append({
                            "Rate ID": rate_id,
                            "Rate Type": RATE_TYPE,
                            "Gender": GENDER,
                            "Band": BAND,
                            "UW Class": UW_CLASS,
                            "Age": age,
                            "Rate": age_rates[age]
                        })

                    if records:
                        # Create folder structure
                        folder_path = base_path / product_code / plan_code
                        folder_path.mkdir(parents=True, exist_ok=True)

                        # Save CSV
                        df = pd.DataFrame(records)
                        file_path = folder_path / f"{rate_id}.csv"
                        df.to_csv(file_path, index=False)
                        print(f"✓ CREATE Issue Age: {file_path} ({len(records)} records)")
                        count += 1

    return count

def process_age_duration_rates(json_data, base_path):
    """Process TY2P records to create Age & Duration rates"""
    count = 0

    for product_code, plans in json_data.items():
        for plan_code, categories in plans.items():
            for category, types in categories.items():
                if "TY2P" in types:
                    ty2p_data = types["TY2P"]
                    rate_id = ty2p_data.get("Ratefile")

                    # Skip if ZERO or all rates are 0%
                    if not rate_id or rate_id == "ZERO" or not has_nonzero_duration_rates(ty2p_data):
                        print(f"  SKIP Age & Duration: {product_code}/{plan_code}/{category} (Ratefile: {rate_id})")
                        continue

                    # Collect all age/duration fields and their rates
                    age_duration_rates = {}

                    for field_name, rate_value in ty2p_data.items():
                        if "age_" in field_name and "duration" in field_name:
                            # Extract age range: age_X_Y_durations_Z_to_W
                            match = re.search(r'age_(\d+)_(\d+)_durations_(\d+)_to_(\d+)', field_name)
                            if match:
                                age_start = int(match.group(1))
                                age_end = int(match.group(2))
                                dur_start = int(match.group(3))
                                dur_end = int(match.group(4))

                                rate = parse_percentage(rate_value)

                                # Create entry for each age and duration combination
                                for age in range(age_start, age_end + 1):
                                    for duration in range(dur_start, dur_end + 1):
                                        age_duration_rates[(age, duration)] = rate

                    # Create records for each age/duration combination
                    records = []

                    # Get all unique ages
                    all_ages = set(age for age, _ in age_duration_rates.keys())

                    for age in sorted(all_ages):
                        # Duration 1 always has rate 0
                        records.append({
                            "Rate ID": rate_id,
                            "Rate Type": RATE_TYPE,
                            "Age": age,
                            "Gender": GENDER,
                            "Band": BAND,
                            "UW Class": UW_CLASS,
                            "Duration": 1,
                            "Rate": 0
                        })

                        # Add duration 2-99 with rates from JSON
                        for duration in range(2, 100):
                            rate = age_duration_rates.get((age, duration), 0)
                            records.append({
                                "Rate ID": rate_id,
                                "Rate Type": RATE_TYPE,
                                "Age": age,
                                "Gender": GENDER,
                                "Band": BAND,
                                "UW Class": UW_CLASS,
                                "Duration": duration,
                                "Rate": rate
                            })

                    if records:
                        # Create folder structure
                        folder_path = base_path / product_code / plan_code
                        folder_path.mkdir(parents=True, exist_ok=True)

                        # Save CSV
                        df = pd.DataFrame(records)
                        file_path = folder_path / f"{rate_id}.csv"
                        df.to_csv(file_path, index=False)
                        print(f"✓ CREATE Age & Duration: {file_path} ({len(records)} records)")
                        count += 1

    return count

def main():
    # Load test JSON
    script_dir = Path(__file__).parent
    json_file = script_dir / "test_pathway_rates.json"

    if not json_file.exists():
        print(f"Error: {json_file} not found!")
        return

    with open(json_file, 'r') as f:
        data = json.load(f)

    print(f"Processing {json_file}...\n")

    # Create base paths for test
    issue_age_base = script_dir / "TEST_Issue_Age"
    age_duration_base = script_dir / "TEST_Age_Duration"

    # Process Issue Age rates
    print("=" * 60)
    print("Generating Issue Age rates (TEST)...")
    print("=" * 60)
    issue_age_count = process_issue_age_rates(data, issue_age_base)

    print("\n" + "=" * 60)
    print("Generating Age & Duration rates (TEST)...")
    print("=" * 60)
    age_duration_count = process_age_duration_rates(data, age_duration_base)

    print("\n" + "=" * 60)
    print("✓ TEST Conversion Complete!")
    print("=" * 60)
    print(f"Issue Age files created: {issue_age_count}")
    print(f"Age & Duration files created: {age_duration_count}")
    print(f"\nTest folders created:")
    print(f"  - {issue_age_base}")
    print(f"  - {age_duration_base}")

if __name__ == "__main__":
    main()
