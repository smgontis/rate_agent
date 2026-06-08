"""
GLWB320 Data Processor for AWS Lambda
=====================================

Processor for GLWB320 rates data using original Oxford GLWB processing logic.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from processors.base_processor import BaseProcessor

class GLWB320Processor(BaseProcessor):
    """
    Processor for GLWB320 rates data - based on original Oxford GLWB processor
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.all_transformed_data = []
        self.sections_info = []
        
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process GLWB320 DataFrame using original Oxford GLWB logic
        
        Args:
            df: Input DataFrame containing GLWB320 data
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            # Find sections using original logic - look for "Effective Date" headers
            section_starts = self.find_sections(df)
            if not section_starts:
                return None
            
            # Process each section using original logic
            for section_idx, start_row in enumerate(section_starts):
                # Determine end row for this section
                if section_idx < len(section_starts) - 1:
                    end_row = section_starts[section_idx + 1] - 1
                else:
                    end_row = len(df) - 1
                
                # Skip empty rows at the end
                while end_row > start_row and df.iloc[end_row].isna().all():
                    end_row -= 1
                
                section_info = self.process_section_original(df, section_idx, start_row, end_row)
                if section_info:
                    self.sections_info.append(section_info)
            
            if not self.all_transformed_data:
                return None
            
            # Create result DataFrame
            result_df = pd.DataFrame(self.all_transformed_data)
            
            # Ensure required columns exist (match original GLWB320 output format)
            required_columns = ['Issue_Age', 'Attained_Age', 'Duration', 'Rate', 'Gender', 'Segment', 'Effective_Date', 'Rollup_Rate_Years_1_10', 'Rollup_Rate_Years_11_Plus', 'GLWB_Charge']
            for col in required_columns:
                if col not in result_df.columns:
                    if col in ['Rollup_Rate_Years_1_10', 'Rollup_Rate_Years_11_Plus']:
                        result_df[col] = 0.00  # Default values from original output
                    elif col == 'GLWB_Charge':
                        result_df[col] = 0.50  # Default value from original output
                    else:
                        result_df[col] = None
            
            return result_df[required_columns]
            
        except Exception:
            return None
    
    def find_sections(self, df: pd.DataFrame) -> List[int]:
        """
        Find all sections in the CSV by locating "Effective Date" headers (original logic)
        
        Args:
            df: Input DataFrame
            
        Returns:
            List of row indices where sections start
        """
        section_starts = []
        
        try:
            for i, row in df.iterrows():
                if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip() == "Effective Date":
                    section_starts.append(i)
            
            return section_starts
            
        except Exception:
            return []
    
    def identify_segment_type(self, header_row):
        """
        Identify the segment type from the header row (original logic)
        
        Args:
            header_row: The header row data
            
        Returns:
            str: The segment type identifier
        """
        header_text = str(header_row.iloc[5]) if pd.notna(header_row.iloc[5]) else ""
        
        if "Single Life" in header_text:
            return "Single Life"
        elif "Joint Life" in header_text:
            return "Joint Life"
        else:
            # Try to extract from other columns if column 5 doesn't have it
            for col_val in header_row:
                col_text = str(col_val) if pd.notna(col_val) else ""
                if "Single Life" in col_text:
                    return "Single Life"
                elif "Joint Life" in col_text:
                    return "Joint Life"
            
            return "Unknown Segment"
    
    def extract_section_metadata(self, df, start_row):
        """
        Extract section metadata from the header row (original logic)
        
        Args:
            df: The input dataframe
            start_row: Starting row of the section
            
        Returns:
            dict: Section metadata
        """
        # Extract metadata from the first data row (start_row + 2)
        data_row = df.iloc[start_row + 2] if start_row + 2 < len(df) else df.iloc[start_row]
        
        metadata = {
            'effective_date': None,
            'rollup_rate_1_10': None,
            'rollup_rate_11_plus': None,
            'glwb_charge': None
        }
        
        # Extract from the first data row which has the actual values
        if pd.notna(data_row.iloc[0]):
            metadata['effective_date'] = str(data_row.iloc[0]).strip()
        
        if pd.notna(data_row.iloc[1]):
            rollup_1_10 = str(data_row.iloc[1]).strip()
            if rollup_1_10.endswith('%'):
                rollup_1_10 = rollup_1_10[:-1]
            metadata['rollup_rate_1_10'] = rollup_1_10
        
        if pd.notna(data_row.iloc[2]):
            rollup_11_plus = str(data_row.iloc[2]).strip()
            if rollup_11_plus.endswith('%'):
                rollup_11_plus = rollup_11_plus[:-1]
            metadata['rollup_rate_11_plus'] = rollup_11_plus
        
        if pd.notna(data_row.iloc[3]):
            glwb_charge = str(data_row.iloc[3]).strip()
            if glwb_charge.endswith('%'):
                glwb_charge = glwb_charge[:-1]
            metadata['glwb_charge'] = glwb_charge
        
        return metadata
    
    def extract_attained_ages(self, attained_ages_row):
        """
        Extract attained ages from the age header row (original logic)
        
        Args:
            attained_ages_row: Row containing attained ages
            
        Returns:
            list: List of attained ages as integers
        """
        attained_ages = []
        
        # Extract attained ages starting from column 5 (after Issue Age column)
        for col_idx in range(5, len(attained_ages_row)):
            age_val = attained_ages_row.iloc[col_idx]
            if pd.notna(age_val):
                # Clean up the age value (remove +, handle 95+)
                age_str = str(age_val).strip()
                if age_str.endswith('+'):
                    age_str = age_str[:-1]
                try:
                    age = int(float(age_str))  # Handle cases like "60.0"
                    attained_ages.append(age)
                except (ValueError, TypeError):
                    continue
        
        return attained_ages
    
    def process_section_original(self, df, section_idx, start_row, end_row):
        """
        Process a single section using original Oxford GLWB logic
        
        Args:
            df: The input dataframe
            section_idx: Section index
            start_row: Starting row of the section
            end_row: Ending row of the section
            
        Returns:
            dict: Section processing results
        """
        # Get section info
        header_row = df.iloc[start_row]
        segment = self.identify_segment_type(header_row)
        
        # Extract section metadata
        section_metadata = self.extract_section_metadata(df, start_row)
        
        # Get attained ages from the row after header
        attained_ages_row = df.iloc[start_row + 1]
        attained_ages = self.extract_attained_ages(attained_ages_row)
        
        section_data = []
        data_start_row = start_row + 2
        
        # Keep track of last known values for forward-filling
        last_effective_date = section_metadata['effective_date']
        last_rollup_1_10 = section_metadata['rollup_rate_1_10']
        last_rollup_11_plus = section_metadata['rollup_rate_11_plus']
        last_glwb_charge = section_metadata['glwb_charge']
        
        # Process each data row in the section
        for row_idx in range(data_start_row, end_row + 1):
            if row_idx >= len(df):
                break
                
            row_data = df.iloc[row_idx]
            
            # Check for updated metadata values in this row (forward-fill logic)
            if pd.notna(row_data.iloc[0]) and str(row_data.iloc[0]).strip():
                potential_date = str(row_data.iloc[0]).strip()
                # Check if it looks like a date (contains / or -)
                if '/' in potential_date or '-' in potential_date:
                    last_effective_date = potential_date
            
            if pd.notna(row_data.iloc[1]) and str(row_data.iloc[1]).strip():
                rollup_val = str(row_data.iloc[1]).strip()
                if rollup_val.endswith('%'):
                    rollup_val = rollup_val[:-1]
                if rollup_val and rollup_val != 'N/A':
                    last_rollup_1_10 = rollup_val
            
            if pd.notna(row_data.iloc[2]) and str(row_data.iloc[2]).strip():
                rollup_val = str(row_data.iloc[2]).strip()
                if rollup_val.endswith('%'):
                    rollup_val = rollup_val[:-1]
                if rollup_val and rollup_val != 'N/A':
                    last_rollup_11_plus = rollup_val
            
            if pd.notna(row_data.iloc[3]) and str(row_data.iloc[3]).strip():
                glwb_val = str(row_data.iloc[3]).strip()
                if glwb_val.endswith('%'):
                    glwb_val = glwb_val[:-1]
                if glwb_val and glwb_val != 'N/A':
                    last_glwb_charge = glwb_val
            
            # Get issue age from column 4
            issue_age = row_data.iloc[4]
            if pd.isna(issue_age):
                continue
                
            try:
                issue_age = int(float(issue_age))
            except (ValueError, TypeError):
                continue
            
            # Process rates for each attained age
            for col_idx, attained_age in enumerate(attained_ages):
                rate_col_idx = col_idx + 5  # Rates start from column 5
                if rate_col_idx < len(row_data):
                    rate_value = row_data.iloc[rate_col_idx]
                    
                    if pd.notna(rate_value) and str(rate_value).strip().upper() != "N/A":
                        # Clean rate value (remove % sign)
                        rate_str = str(rate_value).strip()
                        if rate_str.endswith('%'):
                            rate_str = rate_str[:-1]
                        
                        try:
                            rate = float(rate_str)
                            
                            # Calculate duration using original logic
                            duration = attained_age - issue_age
                            
                            # Only include valid durations (non-negative)
                            if duration >= 0:
                                record = {
                                    'Issue_Age': issue_age,
                                    'Attained_Age': attained_age,
                                    'Duration': duration,
                                    'Rate': rate,
                                    'Gender': 'Unisex',  # Not specified in source data
                                    'Segment': segment,
                                    'Effective_Date': last_effective_date,
                                    'Rollup_Rate_Years_1_10': last_rollup_1_10,
                                    'Rollup_Rate_Years_11_Plus': last_rollup_11_plus,
                                    'GLWB_Charge': last_glwb_charge
                                }
                                section_data.append(record)
                                self.all_transformed_data.append(record)
                        except (ValueError, TypeError):
                            continue
        
        section_info = {
            'segment': segment,
            'start_row': start_row,
            'end_row': end_row,
            'records_count': len(section_data),
            'effective_date': last_effective_date
        }
        
        return section_info
