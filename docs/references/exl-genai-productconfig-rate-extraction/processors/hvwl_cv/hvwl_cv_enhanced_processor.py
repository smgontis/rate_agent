#!/usr/bin/env python3
"""
Enhanced HVWL CV Data Processor for AWS Lambda
==============================================

Advanced processor for HVWL CV rates data using the complete processing pipeline
from the original scripts. Handles complex section extraction and transformation.
"""

import pandas as pd
import numpy as np
import os
import re
import io
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from processors.base_processor import BaseProcessor

class HVWLCVEnhancedProcessor(BaseProcessor):
    """
    Enhanced processor for HVWL CV rates data with complete section processing
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.all_transformed_data = []
        
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process HVWL CV DataFrame using enhanced section extraction
        
        Args:
            df: Input DataFrame containing HVWL CV data
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            self.logger.info("Starting Enhanced HVWL CV data processing")
            
            # Extract sections using the enhanced method
            sections = self.extract_issue_age_sections(df)
            if not sections:
                self.logger.error("No sections found in the data")
                return None
            
            # Process each section
            all_records = []
            for section_data in sections:
                section_records = self.process_issue_age_section(section_data)
                if section_records:
                    all_records.extend(section_records)
            
            if not all_records:
                self.logger.error("No data was processed")
                return None
            
            # Create result DataFrame
            result_df = pd.DataFrame(all_records)
            
            # Sort by Issue Age, then Duration
            result_df = result_df.sort_values(['Issue_Age', 'Duration']).reset_index(drop=True)
            
            self.logger.info(f"Enhanced processing completed: {len(result_df)} records generated")
            return result_df
            
        except Exception as e:
            self.logger.error(f"Error in enhanced HVWL CV processing: {e}", exc_info=True)
            return None
    
    def extract_issue_age_sections(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        Extract each issue age section from the DataFrame
        Returns list of section data dictionaries
        """
        sections = []
        current_issue_age = None
        section_data = []
        in_data_section = False
        class_base_sub_row = None
        product_age_row = None
        
        self.logger.info("Extracting issue age sections...")
        
        try:
            i = 0
            while i < len(df):
                row = df.iloc[i]
                
                # Convert row to string for pattern matching
                first_cell = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
                
                # Check for CLASS-BASE-SUB header (indicates new issue age section)
                if first_cell == 'CLASS-BASE-SUB':
                    # Save previous section if exists
                    if current_issue_age is not None and section_data:
                        sections.append({
                            'issue_age': current_issue_age,
                            'class_base_sub_row': class_base_sub_row,
                            'product_age_row': product_age_row,
                            'section_data': section_data.copy()
                        })
                    
                    # Store the CLASS-BASE-SUB row
                    class_base_sub_row = row.values.tolist()
                    
                    # Start new section - next row contains the age information
                    if i + 1 < len(df):
                        age_info_row = df.iloc[i + 1]
                        
                        # Check if this is the right product code (1-001-01)
                        product_code = str(age_info_row.iloc[0]).strip() if pd.notna(age_info_row.iloc[0]) else ""
                        if product_code == '1-001-01':
                            current_issue_age = int(age_info_row.iloc[1])  # AGE column
                            self.logger.info(f"Found Issue Age section: {current_issue_age} (Product: {product_code})")
                            
                            # Store the product/age row
                            product_age_row = age_info_row.values.tolist()
                            
                            section_data = []
                            in_data_section = False
                        else:
                            self.logger.info(f"Skipping section with product code: {product_code}")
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
                sections.append({
                    'issue_age': current_issue_age,
                    'class_base_sub_row': class_base_sub_row,
                    'product_age_row': product_age_row,
                    'section_data': section_data.copy()
                })
            
            issue_ages = [s['issue_age'] for s in sections]
            self.logger.info(f"Extracted {len(sections)} issue age sections: {issue_ages}")
            return sections
            
        except Exception as e:
            self.logger.error(f"Error extracting sections: {e}", exc_info=True)
            return []
    
    def parse_duration_range(self, duration_str: str) -> int:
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
    
    def process_issue_age_section(self, section_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Process a single issue age section and return list of rate records
        """
        try:
            issue_age = section_info['issue_age']
            class_base_sub_row = section_info['class_base_sub_row']
            product_age_row = section_info['product_age_row']
            section_data = section_info['section_data']
            
            self.logger.info(f"Processing Issue Age {issue_age}...")
            
            # Extract section metadata
            class_base_sub = str(class_base_sub_row[0]).strip() if class_base_sub_row and pd.notna(class_base_sub_row[0]) else ""
            
            # Extract NFO DUR and NFO AMT from the first data row (after DURATIONS header)
            nfo_dur = ""
            nfo_amt = ""
            if len(section_data) > 1:  # At least DURATIONS header + 1 data row
                first_data_row = section_data[1]  # First data row after DURATIONS
                nfo_dur = str(first_data_row[11]).strip() if len(first_data_row) > 11 and pd.notna(first_data_row[11]) else ""
                nfo_amt = str(first_data_row[12]).strip() if len(first_data_row) > 12 and pd.notna(first_data_row[12]) else ""
            
            self.logger.info(f"  Section metadata: CLASS-BASE-SUB={class_base_sub}, NFO DUR={nfo_dur}, NFO AMT={nfo_amt}")
            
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
            
            self.logger.info(f"  Duration ranges: {duration_ranges}")
            
            # Process data rows (starting from index 1, after DURATIONS header)
            result_data = []
            
            for row_idx in range(1, min(11, len(section_data))):  # Process 10 data rows max
                data_row = section_data[row_idx]
                row_number = row_idx  # Row 1 = duration offset 1, Row 2 = duration offset 2, etc.
                
                # Process each duration range column
                for col_idx, duration_range in enumerate(duration_ranges):
                    rate_col = col_idx + 1  # Skip first column (age label)
                    
                    if rate_col < len(data_row):
                        rate_value = data_row[rate_col]
                        
                        if pd.notna(rate_value):
                            try:
                                # Clean and convert rate value
                                rate_str = str(rate_value).replace(',', '').strip()
                                if rate_str and rate_str != '':
                                    rate_float = float(rate_str)
                                    
                                    # Calculate duration based on:
                                    # Duration = duration_range_start + (row_number - 1)
                                    duration_range_start = self.parse_duration_range(duration_range)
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
                                    
                                    # Debug print for first few records
                                    if len(result_data) <= 5:
                                        self.logger.debug(f"    Row {row_number}, Col '{duration_range}': Duration={duration}, AttainedAge={attained_age}, Rate={rate_float}")
                                        
                            except (ValueError, TypeError):
                                continue
            
            self.logger.info(f"  Extracted {len(result_data)} rate records")
            return result_data
            
        except Exception as e:
            self.logger.error(f"Error processing issue age section: {e}", exc_info=True)
            return []
