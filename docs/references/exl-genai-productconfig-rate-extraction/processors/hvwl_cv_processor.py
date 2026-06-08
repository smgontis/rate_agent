"""
HVWL CV Data Processor for AWS Lambda
=====================================

Safe 2-step processor for HVWL CV rates data using original processing logic.
Implements true 2-step separation to prevent loops while maintaining Lambda compatibility.
"""

import pandas as pd
import numpy as np
import re
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
import traceback
from processors.base_processor import BaseProcessor

class HVWLCVProcessor(BaseProcessor):
    """
    HVWL CV Processor using safe 2-step approach with in-memory processing
    (Maintains original 2-step logic while being Lambda compatible)
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.intermediate_data = {}  # Store intermediate sections in memory
        
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process HVWL CV DataFrame using safe 2-step approach - LAMBDA OPTIMIZED
        
        Args:
            df: Input DataFrame containing HVWL CV data
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            start_time = pd.Timestamp.now()
            
            # FAST validation - check only first 50 rows for performance
            first_col_sample = df.iloc[:50, 0].astype(str).str.strip()
            has_class_base = (first_col_sample == 'CLASS-BASE-SUB').any()
            has_durations = (first_col_sample == 'DURATIONS').any()
            
            if not (has_class_base and has_durations):
                return None
                
            # Step 1: Extract sections (OPTIMIZED)
            if not self._extract_sections_to_memory(df):
                return None
                
            # Step 2: Process to final (OPTIMIZED)
            final_df = self._process_intermediate_to_final()
            
            if final_df is not None:
                return final_df
            else:
                return None
                
        except Exception as e:
            return None
    
    def _extract_sections_to_memory(self, df: pd.DataFrame) -> bool:
        """
        Step 1: Extract sections and store in memory (original step1 logic) - OPTIMIZED
        
        Args:
            df: Input DataFrame
            
        Returns:
            True if successful, False otherwise
        """
        try:
            current_issue_age = None
            section_data = []
            extracted_sections = []
            in_data_section = False
            class_base_sub_row = None
            product_age_row = None
            
            # Pre-compile regex for better performance
            product_pattern = re.compile(r'\d+-\d+-\d+')
            
            # Convert first column to string array for faster lookups
            first_col_str = df.iloc[:, 0].astype(str).str.strip()
            class_base_indices = first_col_str[first_col_str == 'CLASS-BASE-SUB'].index.tolist()
            durations_indices = first_col_str[first_col_str == 'DURATIONS'].index.tolist()
            
            for class_idx in class_base_indices:
                try:
                    # Save previous section if exists
                    if current_issue_age is not None and section_data:
                        self._save_section_to_memory(current_issue_age, section_data, class_base_sub_row, product_age_row)
                        extracted_sections.append(current_issue_age)
                    
                    # Get CLASS-BASE-SUB row
                    class_base_sub_row = df.iloc[class_idx].values.tolist()
                    
                    # Check next row for product code
                    if class_idx + 1 < len(df):
                        age_info_row = df.iloc[class_idx + 1]
                        product_code = str(age_info_row.iloc[0]).strip() if pd.notna(age_info_row.iloc[0]) else ""
                        
                        # Use pre-compiled regex for faster matching
                        if product_pattern.match(product_code):
                            current_issue_age = int(age_info_row.iloc[1])  # AGE column
                            
                            product_age_row = age_info_row.values.tolist()
                            section_data = []
                            in_data_section = False
                            
                            # Find next DURATIONS header after this CLASS-BASE-SUB
                            durations_idx = None
                            for dur_idx in durations_indices:
                                if dur_idx > class_idx:
                                    durations_idx = dur_idx
                                    break
                            
                            if durations_idx is not None:
                                # Add DURATIONS header
                                section_data.append(df.iloc[durations_idx].values.tolist())
                                
                                # Add up to 10 data rows after DURATIONS
                                for data_idx in range(durations_idx + 1, min(durations_idx + 11, len(df))):
                                    data_row = df.iloc[data_idx]
                                    
                                    # Skip empty rows
                                    if data_row.isna().all():
                                        continue
                                    
                                    # Quick check for rate data (any numeric value in columns 1-10)
                                    has_data = data_row.iloc[1:11].notna().any()
                                    if has_data:
                                        section_data.append(data_row.values.tolist())
                                    
                                    # Stop after 10 data rows
                                    if len(section_data) >= 11:  # 1 DURATIONS + 10 data
                                        break
                        else:
                            current_issue_age = None
                            
                except Exception:
                    continue
            
            # Save the last section
            if current_issue_age is not None and section_data:
                self._save_section_to_memory(current_issue_age, section_data, class_base_sub_row, product_age_row)
                extracted_sections.append(current_issue_age)
            
            return len(extracted_sections) > 0
            
        except Exception:
            return False
    
    def _save_section_to_memory(self, issue_age: int, section_data: list, class_base_sub_row: list, product_age_row: list):
        """Save a section to memory instead of file"""
        try:
            # Store section data in memory with proper structure
            self.intermediate_data[issue_age] = {
                'class_base_sub_row': class_base_sub_row,
                'product_age_row': product_age_row,
                'section_data': section_data
            }
            
        except Exception:
            pass
    
    def _process_intermediate_to_final(self) -> Optional[pd.DataFrame]:
        """
        Step 2: Process intermediate data to final output (original step2 logic) - OPTIMIZED
        
        Returns:
            Final processed DataFrame or None if failed
        """
        try:
            all_data = []
            
            # Process each section (sorted by issue age)
            for issue_age in sorted(self.intermediate_data.keys()):
                section_info = self.intermediate_data[issue_age]
                
                try:
                    section_data = self._process_issue_age_section_from_memory(issue_age, section_info)
                    all_data.extend(section_data)
                        
                except Exception:
                    continue
            
            # Create final DataFrame
            if all_data:
                final_df = pd.DataFrame(all_data)
                
                # Ensure proper column order
                column_order = ['Issue_Age', 'Attained_Age', 'Duration', 'Rate', 'Gender', 'Segment', 'Product_Code', 'CLASS-BASE-SUB', 'NFO DUR', 'NFO AMT']
                final_df = final_df[column_order]
                
                return final_df
            else:
                return None
                
        except Exception:
            return None
    
    def _process_issue_age_section_from_memory(self, issue_age: int, section_info: Dict) -> List[Dict]:
        """
        Process a single issue age section from memory (original step2 logic) - OPTIMIZED
        
        Args:
            issue_age: The issue age for this section
            section_info: Dictionary containing section data
            
        Returns:
            List of rate records
        """
        try:
            class_base_sub_row = section_info['class_base_sub_row']
            product_age_row = section_info['product_age_row']
            section_data = section_info['section_data']
            
            if not section_data:
                return []
            
            # Extract section metadata
            class_base_sub = str(class_base_sub_row[0]).strip() if class_base_sub_row and pd.notna(class_base_sub_row[0]) else ""
            product_code = str(product_age_row[0]).strip() if product_age_row and pd.notna(product_age_row[0]) else ""
            
            # Find NFO DUR and NFO AMT from the first data row (after DURATIONS header)
            nfo_dur = ""
            nfo_amt = ""
            if len(section_data) > 1:  # At least DURATIONS header + 1 data row
                first_data_row = section_data[1]  # First data row after DURATIONS
                nfo_dur = str(first_data_row[11]).strip() if len(first_data_row) > 11 and pd.notna(first_data_row[11]) else ""
                nfo_amt = str(first_data_row[12]).strip() if len(first_data_row) > 12 and pd.notna(first_data_row[12]) else ""
            
            # Parse duration column headers from DURATIONS row
            duration_ranges = []
            if section_data:
                durations_row = section_data[0]  # DURATIONS header row
                
                # Parse duration column headers (skip first column which is "DURATIONS")
                for col_idx in range(1, len(durations_row)):
                    cell_value = durations_row[col_idx]
                    if pd.notna(cell_value):
                        duration_str = str(cell_value).strip()
                        if duration_str and duration_str not in ['NFO DUR', 'NFO AMT']:
                            duration_ranges.append(duration_str)
            
            # Process data rows (starting from index 1, after DURATIONS header) - OPTIMIZED
            result_data = []
            
            # Pre-calculate duration range starts for performance
            duration_starts = [self._parse_duration_range(dr) for dr in duration_ranges]
            
            for row_idx in range(1, min(11, len(section_data))):  # Process 10 data rows max
                data_row = section_data[row_idx]
                row_number = row_idx  # Row 1 = duration offset 1, Row 2 = duration offset 2, etc.
                
                # Process each duration range column - vectorized approach
                for col_idx, (duration_range, duration_range_start) in enumerate(zip(duration_ranges, duration_starts)):
                    rate_col = col_idx + 1  # Skip first column (age label)
                    
                    if rate_col < len(data_row):
                        rate_value = data_row[rate_col]
                        
                        if pd.notna(rate_value):
                            try:
                                # Clean and convert rate value
                                rate_str = str(rate_value).replace(',', '').strip()
                                if rate_str and rate_str != '':
                                    rate_float = float(rate_str)
                                    
                                    # Calculate duration (pre-calculated for performance)
                                    duration = duration_range_start + (row_number - 1)
                                    attained_age = issue_age + duration
                                    
                                    # Create record with pre-defined structure
                                    result_data.append({
                                        'Issue_Age': issue_age,
                                        'Attained_Age': attained_age,
                                        'Duration': duration,
                                        'Rate': rate_float,
                                        'Gender': 'M',
                                        'Segment': 'S',
                                        'Product_Code': product_code,
                                        'CLASS-BASE-SUB': class_base_sub,
                                        'NFO DUR': nfo_dur,
                                        'NFO AMT': nfo_amt
                                    })
                                    
                            except (ValueError, TypeError):
                                continue
            
            return result_data
            
        except Exception:
            return []
    
    def _parse_duration_range(self, duration_str: str) -> int:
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
            parts = re.split(r'\s*-\s*', duration_str)
            return int(parts[0])
        
        # Fallback: try to extract first number
        numbers = re.findall(r'\d+', duration_str)
        if numbers:
            return int(numbers[0])
        
        return 1
