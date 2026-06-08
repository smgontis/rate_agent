"""
HVWL CV 2-Step Processor for AWS Lambda
=======================================

This processor implements the original 2-step HVWL CV processing approach:
1. Step 1: Extract sections and save intermediate files
2. Step 2: Process intermediate files to final output

Uses subprocess execution to maintain separation and prevent loops.
"""

import pandas as pd
import numpy as np
import os
import tempfile
import subprocess
import sys
import logging
from typing import Optional, List, Dict, Any
import traceback
from processors.base_processor import BaseProcessor

class HVWLCVTwoStepProcessor(BaseProcessor):
    """
    HVWL CV Processor using original 2-step approach with subprocess execution
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.temp_dir = None
        self.intermediate_dir = None
        
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process HVWL CV DataFrame using original 2-step approach
        
        Args:
            df: Input DataFrame containing HVWL CV data
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            self.logger.info("Starting HVWL CV 2-step processing")
            
            # Create temporary directory structure
            self.temp_dir = tempfile.mkdtemp(prefix='hvwl_cv_')
            self.intermediate_dir = os.path.join(self.temp_dir, 'intermediate_data')
            os.makedirs(self.intermediate_dir, exist_ok=True)
            
            # Save input data to temporary CSV
            input_file = os.path.join(self.temp_dir, 'input_data.csv')
            df.to_csv(input_file, index=False, header=False)
            
            # Step 1: Extract sections
            self.logger.info("Executing Step 1: Extract sections")
            if not self._execute_step1(input_file):
                self.logger.error("Step 1 failed")
                return None
                
            # Step 2: Process to final output
            self.logger.info("Executing Step 2: Process to final")
            final_df = self._execute_step2()
            
            if final_df is not None:
                self.logger.info(f"Successfully processed HVWL CV data: {len(final_df)} records")
                return final_df
            else:
                self.logger.error("Step 2 failed")
                return None
                
        except Exception as e:
            self.logger.error(f"Error in HVWL CV processing: {e}", exc_info=True)
            return None
        finally:
            # Cleanup temporary files
            self._cleanup()
    
    def _execute_step1(self, input_file: str) -> bool:
        """
        Execute Step 1: Extract sections using subprocess
        
        Args:
            input_file: Path to input CSV file
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create step1 script content
            step1_script = self._create_step1_script()
            step1_file = os.path.join(self.temp_dir, 'step1_extract_sections.py')
            
            with open(step1_file, 'w') as f:
                f.write(step1_script)
            
            # Execute step1 as subprocess
            cmd = [sys.executable, step1_file, input_file, self.intermediate_dir]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                self.logger.info("Step 1 completed successfully")
                self.logger.debug(f"Step 1 output: {result.stdout}")
                
                # Verify intermediate files were created
                intermediate_files = [f for f in os.listdir(self.intermediate_dir) if f.endswith('_data.csv')]
                self.logger.info(f"Created {len(intermediate_files)} intermediate files")
                return len(intermediate_files) > 0
            else:
                self.logger.error(f"Step 1 failed with return code: {result.returncode}")
                self.logger.error(f"Step 1 stderr: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error("Step 1 timed out")
            return False
        except Exception as e:
            self.logger.error(f"Error executing Step 1: {e}")
            return False
    
    def _execute_step2(self) -> Optional[pd.DataFrame]:
        """
        Execute Step 2: Process intermediate files using subprocess
        
        Returns:
            Final processed DataFrame or None if failed
        """
        try:
            # Create step2 script content
            step2_script = self._create_step2_script()
            step2_file = os.path.join(self.temp_dir, 'step2_process_to_final.py')
            
            with open(step2_file, 'w') as f:
                f.write(step2_script)
            
            # Output file for final results
            final_output_file = os.path.join(self.temp_dir, 'final_transformed_rates.csv')
            
            # Execute step2 as subprocess
            cmd = [sys.executable, step2_file, self.intermediate_dir, final_output_file]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                self.logger.info("Step 2 completed successfully")
                self.logger.debug(f"Step 2 output: {result.stdout}")
                
                # Load and return final results
                if os.path.exists(final_output_file):
                    final_df = pd.read_csv(final_output_file)
                    self.logger.info(f"Final output loaded: {len(final_df)} records")
                    return final_df
                else:
                    self.logger.error("Final output file not found")
                    return None
            else:
                self.logger.error(f"Step 2 failed with return code: {result.returncode}")
                self.logger.error(f"Step 2 stderr: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            self.logger.error("Step 2 timed out")
            return None
        except Exception as e:
            self.logger.error(f"Error executing Step 2: {e}")
            return None
    
    def _create_step1_script(self) -> str:
        """Create the Step 1 script content"""
        return '''import pandas as pd
import numpy as np
import os
import re
import sys

def extract_issue_age_sections(file_path: str, output_folder: str):
    """
    Step 1: Extract each issue age section from the CSV file and save as separate CSV files
    """
    
    # Create output directory
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    # Read CSV file without headers
    df = pd.read_csv(file_path, header=None)
    
    current_issue_age = None
    section_data = []
    extracted_sections = []
    in_data_section = False
    class_base_sub_row = None
    product_age_row = None
    
    i = 0
    while i < len(df):
        row = df.iloc[i]
        
        # Convert row to string for pattern matching
        first_cell = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
        
        # Check for CLASS-BASE-SUB header (indicates new issue age section)
        if first_cell == 'CLASS-BASE-SUB':
            # Save previous section if exists
            if current_issue_age is not None and section_data:
                save_section(current_issue_age, section_data, output_folder, class_base_sub_row, product_age_row)
                extracted_sections.append(current_issue_age)
            
            # Store the CLASS-BASE-SUB row
            class_base_sub_row = row.values.tolist()
            
            # Start new section - next row contains the age information
            if i + 1 < len(df):
                age_info_row = df.iloc[i + 1]
                
                # Check if this is the right product code (1-001-01)
                product_code = str(age_info_row.iloc[0]).strip() if pd.notna(age_info_row.iloc[0]) else ""
                if product_code == '1-001-01':
                    current_issue_age = int(age_info_row.iloc[1])  # AGE column
                    print(f"Found Issue Age section: {current_issue_age} (Product: {product_code})")
                    
                    # Store the product/age row
                    product_age_row = age_info_row.values.tolist()
                    
                    section_data = []
                    in_data_section = False
                else:
                    print(f"Skipping section with product code: {product_code}")
                    current_issue_age = None
                    in_data_section = False
                    class_base_sub_row = None
                    product_age_row = None
            i += 1
            continue
            
        # Check for DURATIONS header (data section starts after this)
        if first_cell == 'DURATIONS':
            # Add the DURATIONS header to section data
            section_data.append(row.values.tolist())
            in_data_section = True
            i += 1
            continue
        
        # Collect data rows only (after DURATIONS header)
        if current_issue_age is not None and in_data_section:
            # Skip completely empty rows (all NaN)
            if row.isna().all():
                i += 1
                continue
            
            # Check if we have rate data in the row (non-empty values in columns 1-10)
            has_rate_data = False
            for j in range(1, min(11, len(row))):  # Check columns 1-10 for rate data
                if pd.notna(row.iloc[j]) and str(row.iloc[j]).strip() != '':
                    has_rate_data = True
                    break
            
            if has_rate_data:
                # Add this data row
                section_data.append(row.values.tolist())
                
                # Stop after collecting 11 total rows (1 DURATIONS header + 10 data rows)
                if len(section_data) >= 11:
                    in_data_section = False
        
        i += 1
    
    # Save the last section
    if current_issue_age is not None and section_data:
        save_section(current_issue_age, section_data, output_folder, class_base_sub_row, product_age_row)
        extracted_sections.append(current_issue_age)
    
    print(f"Extracted {len(extracted_sections)} issue age sections: {extracted_sections}")
    return extracted_sections

def save_section(issue_age: int, section_data: list, output_folder: str, class_base_sub_row: list, product_age_row: list):
    """Save a section as CSV file"""
    try:
        # Create DataFrame with proper structure
        section_df = pd.DataFrame([class_base_sub_row, product_age_row] + section_data)
        
        # Save to CSV
        output_file = os.path.join(output_folder, f'issue_age_{issue_age}_data.csv')
        section_df.to_csv(output_file, index=False, header=False)
        
        print(f"Saved section for Issue Age {issue_age}: {len(section_data)} data rows")
        
    except Exception as e:
        print(f"Error saving section for Issue Age {issue_age}: {e}")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python step1_extract_sections.py <input_file> <output_folder>")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_folder = sys.argv[2]
    
    print(f"Starting Step 1: Extract sections from {input_file}")
    sections = extract_issue_age_sections(input_file, output_folder)
    print(f"Step 1 completed: {len(sections)} sections extracted")
'''
    
    def _create_step2_script(self) -> str:
        """Create the Step 2 script content"""
        return '''import pandas as pd
import numpy as np
import os
import re
import sys
from typing import List, Dict

def parse_duration_range(duration_str: str) -> int:
    """
    Extract the starting duration from a duration range string
    Examples: "1 - 10" -> 1, "11 X 20" -> 11, "21 - 30" -> 21
    """
    duration_str = str(duration_str).strip()
    
    # Handle ranges like "1 - 10", "21 - 30"
    if ' - ' in duration_str:
        return int(duration_str.split(' - ')[0])
    
    # Handle ranges like "11 X 20"
    if ' X ' in duration_str.upper():
        return int(duration_str.split(' X ')[0] if ' X ' in duration_str 
                  else duration_str.split(' x ')[0])
    
    # Handle ranges like "91 -100" (note different spacing)
    if '-' in duration_str:
        parts = re.split(r'\\s*-\\s*', duration_str)
        return int(parts[0])
    
    # Fallback: try to extract first number
    numbers = re.findall(r'\\d+', duration_str)
    if numbers:
        return int(numbers[0])
    
    return 1

def process_issue_age_section(file_path: str) -> List[Dict]:
    """
    Process a single issue age CSV file and return list of rate records
    """
    # Read the CSV file
    df = pd.read_csv(file_path, header=None)
    
    # Extract issue age from filename
    filename = os.path.basename(file_path)
    issue_age = int(filename.split('_')[2])  # issue_age_X_data.csv
    
    print(f"Processing Issue Age {issue_age}...")
    
    # Extract section metadata from row 2 (index 1)
    metadata_row = df.iloc[1]
    class_base_sub = str(metadata_row.iloc[0]).strip() if pd.notna(metadata_row.iloc[0]) else ""
    
    # Find NFO DUR and NFO AMT from the first data row (row 4, index 3)
    nfo_dur = ""
    nfo_amt = ""
    if len(df) > 3:
        first_data_row = df.iloc[3]  # First data row after DURATIONS
        nfo_dur = str(first_data_row.iloc[11]).strip() if len(first_data_row) > 11 and pd.notna(first_data_row.iloc[11]) else ""
        nfo_amt = str(first_data_row.iloc[12]).strip() if len(first_data_row) > 12 and pd.notna(first_data_row.iloc[12]) else ""
    
    print(f"  Section metadata: CLASS-BASE-SUB={class_base_sub}, NFO DUR={nfo_dur}, NFO AMT={nfo_amt}")
    
    # Parse duration column headers from DURATIONS row (row 3, index 2)
    duration_ranges = []
    if len(df) > 2:
        durations_row = df.iloc[2]  # DURATIONS header row
        
        # Parse duration column headers (skip first column which is "DURATIONS")
        for col_idx in range(1, len(durations_row)):
            cell_value = durations_row.iloc[col_idx]
            if pd.notna(cell_value):
                duration_str = str(cell_value).strip()
                if duration_str and duration_str not in ['NFO DUR', 'NFO AMT']:
                    duration_ranges.append(duration_str)
    
    print(f"  Duration ranges: {duration_ranges}")
    
    # Process data rows (starting from index 3, after DURATIONS header)
    result_data = []
    
    for row_idx in range(3, min(13, len(df))):  # Process 10 data rows max (rows 3-12)
        data_row = df.iloc[row_idx]
        row_number = row_idx - 2  # Row 3 = row_number 1, Row 4 = row_number 2, etc.
        
        # Process each duration range column
        for col_idx, duration_range in enumerate(duration_ranges):
            rate_col = col_idx + 1  # Skip first column (age label)
            
            if rate_col < len(data_row):
                rate_value = data_row.iloc[rate_col]
                
                if pd.notna(rate_value):
                    try:
                        # Clean and convert rate value
                        rate_str = str(rate_value).replace(',', '').strip()
                        if rate_str and rate_str != '':
                            rate_float = float(rate_str)
                            
                            # Calculate duration based on:
                            # Duration = duration_range_start + (row_number - 1)
                            duration_range_start = parse_duration_range(duration_range)
                            duration = duration_range_start + (row_number - 1)
                            
                            # Calculate attained age
                            attained_age = issue_age + duration
                            
                            # Create record
                            record = {
                                'Issue_Age': issue_age,
                                'Attained_Age': attained_age,
                                'Duration': duration,
                                'Rate': rate_float,
                                'Gender': 'M',
                                'Segment': 'S',
                                'CLASS-BASE-SUB': class_base_sub,
                                'NFO DUR': nfo_dur,
                                'NFO AMT': nfo_amt
                            }
                            
                            result_data.append(record)
                            
                    except (ValueError, TypeError):
                        continue
    
    print(f"  Extracted {len(result_data)} rate records")
    return result_data

def process_all_sections(intermediate_folder: str, output_file: str):
    """
    Process all intermediate CSV files and combine into final output
    """
    print(f"Processing intermediate files from: {intermediate_folder}")
    
    all_data = []
    
    # Get all intermediate files
    intermediate_files = [f for f in os.listdir(intermediate_folder) if f.endswith('_data.csv')]
    intermediate_files.sort()  # Process in order
    
    print(f"Found {len(intermediate_files)} intermediate files")
    
    for file_name in intermediate_files:
        file_path = os.path.join(intermediate_folder, file_name)
        
        try:
            section_data = process_issue_age_section(file_path)
            all_data.extend(section_data)
        except Exception as e:
            print(f"Error processing {file_name}: {e}")
    
    # Create final DataFrame
    if all_data:
        final_df = pd.DataFrame(all_data)
        
        # Ensure proper column order
        column_order = ['Issue_Age', 'Attained_Age', 'Duration', 'Rate', 'Gender', 'Segment', 'CLASS-BASE-SUB', 'NFO DUR', 'NFO AMT']
        final_df = final_df[column_order]
        
        # Save to output file
        final_df.to_csv(output_file, index=False)
        
        print(f"Final output saved: {len(final_df)} total records")
        print(f"Output columns: {list(final_df.columns)}")
        
    else:
        print("No data processed")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python step2_process_to_final.py <intermediate_folder> <output_file>")
        sys.exit(1)
    
    intermediate_folder = sys.argv[1]
    output_file = sys.argv[2]
    
    print(f"Starting Step 2: Process intermediate files")
    process_all_sections(intermediate_folder, output_file)
    print(f"Step 2 completed: Final output saved to {output_file}")
'''
    
    def _cleanup(self):
        """Clean up temporary files and directories"""
        try:
            if self.temp_dir and os.path.exists(self.temp_dir):
                import shutil
                shutil.rmtree(self.temp_dir)
                self.logger.info("Temporary files cleaned up")
        except Exception as e:
            self.logger.error(f"Error cleaning up temporary files: {e}")
