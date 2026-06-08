"""
GLWB210 Data Processor for AWS Lambda
=====================================

Processor for GLWB210 rates data using original Oxford GLWB210 processing logic.
"""

import pandas as pd
import numpy as np
import os
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from processors.base_processor import BaseProcessor

class GLWB210Processor(BaseProcessor):
    """
    Processor for GLWB210 rates data - based on original Oxford GLWB210 processor
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.all_transformed_data = []
        self.sections_info = []
        
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process GLWB210 DataFrame using original Oxford GLWB210 logic
        
        Args:
            df: Input DataFrame containing GLWB210 data
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            # Find sections using original logic
            sections = self.find_sections(df)
            if not sections:
                return None
            
            # Process each section using original logic
            for i, (section_start, segment) in enumerate(sections):
                # Determine section end
                section_end = sections[i + 1][0] if i + 1 < len(sections) else len(df)
                
                # Extract attained ages
                attained_ages = self.extract_attained_ages(df, section_start)
                if not attained_ages:
                    continue
                
                # Process the section
                section_data = self.process_section(df, section_start, section_end, segment, attained_ages)
                
                if section_data:
                    self.all_transformed_data.extend(section_data)
                    self.sections_info.append({
                        'segment': segment,
                        'records_count': len(section_data),
                        'attained_ages': attained_ages,
                        'effective_dates': list(set([r['Effective_Date'] for r in section_data]))
                    })
            
            if not self.all_transformed_data:
                return None
            
            # Create result DataFrame with required columns (enhanced to match original)
            result_df = pd.DataFrame(self.all_transformed_data)
            
            # For GLWB210, we don't have Issue_Age and Duration in the original output
            # Keep the original 5-column format as per the original GLWB210 processor
            required_columns = ['Attained_Age', 'Rate', 'Gender', 'Segment', 'Effective_Date']
            for col in required_columns:
                if col not in result_df.columns:
                    result_df[col] = None
            
            return result_df[required_columns]
            
        except Exception as e:
            return None
    
    def find_sections(self, df: pd.DataFrame) -> List[tuple]:
        """
        Find all sections in the CSV file that contain "Payout Factors by Attained Age" (original logic)
        
        Args:
            df: Input DataFrame
            
        Returns:
            List of tuples (row_index, segment_type)
        """
        try:
            sections = []
            
            for i, row in df.iterrows():
                # Check if any column contains "Payout Factors by Attained Age"
                row_text = ' '.join([str(cell) for cell in row.values if pd.notna(cell)])
                
                if "Payout Factors by Attained Age" in row_text:
                    # Determine segment type
                    segment = "Unknown Segment"
                    if "Single Life" in row_text:
                        segment = "Single Life"
                    elif "Joint Life" in row_text:
                        segment = "Joint Life"
                    
                    sections.append((i, segment))
            
            return sections
            
        except Exception:
            return []
    
    def extract_attained_ages(self, df: pd.DataFrame, section_start: int) -> List[int]:
        """
        Extract attained ages from the header row (original logic)
        
        Args:
            df: The input dataframe
            section_start: Starting row of the section
            
        Returns:
            List of attained ages
        """
        try:
            # Look for age header row - should be the row after section start
            ages = []
            for row_offset in range(0, min(3, len(df) - section_start)):  # Check up to 3 rows
                current_row = section_start + row_offset
                if current_row >= len(df):
                    break
                    
                header_row = df.iloc[current_row]
                
                # Look for ages starting from column 4 (after metadata columns)
                temp_ages = []
                for col_idx in range(4, len(header_row)):
                    cell_value = header_row.iloc[col_idx]
                    if pd.notna(cell_value):
                        age_str = str(cell_value).strip()
                        
                        # Try different patterns for age detection
                        if age_str.isdigit() and 18 <= int(age_str) <= 100:
                            # Direct age number
                            temp_ages.append(int(age_str))
                        elif age_str.replace('+', '').isdigit() and 18 <= int(age_str.replace('+', '')) <= 100:
                            # Age with + (like "90+")
                            temp_ages.append(int(age_str.replace('+', '')))
                
                # If we found ages in this row, use them
                if len(temp_ages) >= 5:  # Should have multiple ages
                    ages = sorted(list(set(temp_ages)))  # Remove duplicates and sort
                    break
            
            return ages
            
        except Exception:
            return []
    
    def process_section(self, df: pd.DataFrame, section_start: int, section_end: int, segment: str, attained_ages: List[int]) -> List[Dict[str, Any]]:
        """
        Process a single section and extract rate data (original logic)
        
        Args:
            df: The input dataframe
            section_start: Starting row of the section
            section_end: Ending row of the section
            segment: Segment type (Single Life/Joint Life)
            attained_ages: List of attained ages
            
        Returns:
            List of dictionaries containing transformed data
        """
        if not attained_ages:
            return []
        
        section_data = []
        current_effective_date = None  # For forward-fill logic
        previous_rates = {}  # Store previous rates for forward-fill: {attained_age: rate}
        
        try:
            for row_idx in range(section_start, section_end):
                if row_idx >= len(df):
                    break
                    
                row = df.iloc[row_idx]
                
                # Skip header rows but not empty rate rows
                if pd.isna(row.iloc[0]) or "Effective Date" in str(row.iloc[0]):
                    continue
                
                # Check if this row has an effective date (should contain "/" indicating a date)
                effective_date = current_effective_date  # Default to previous date (forward-fill)
                
                if pd.notna(row.iloc[0]) and "/" in str(row.iloc[0]):
                    # Update current effective date
                    current_effective_date = str(row.iloc[0]).strip()
                    effective_date = current_effective_date
                elif current_effective_date:
                    effective_date = current_effective_date
                else:
                    continue
                
                # Process rates for each attained age (starting from column 4)
                rates_processed = 0
                rates_forward_filled = 0
                current_row_rates = {}
                
                for i, attained_age in enumerate(attained_ages):
                    col_idx = 4 + i  # Rates start from column 4
                    rate = None
                    
                    # Try to get rate from current row
                    if col_idx < len(row) and pd.notna(row.iloc[col_idx]):
                        rate_str = str(row.iloc[col_idx]).replace('%', '').strip()
                        if rate_str and rate_str != 'nan' and rate_str != '':
                            try:
                                rate = float(rate_str)
                                current_row_rates[attained_age] = rate
                            except ValueError:
                                rate = None
                    
                    # If no rate found, try forward-fill from previous rates
                    if rate is None and attained_age in previous_rates:
                        rate = previous_rates[attained_age]
                        rates_forward_filled += 1
                    
                    # Create record if we have a rate (either current or forward-filled)
                    if rate is not None:
                        record = {
                            'Attained_Age': attained_age,
                            'Rate': rate,
                            'Gender': 'Unisex',
                            'Segment': segment,
                            'Effective_Date': effective_date
                        }
                        section_data.append(record)
                        rates_processed += 1
                
                # Update previous_rates with any new rates found in current row
                previous_rates.update(current_row_rates)
            
            return section_data
            
        except Exception:
            return []
