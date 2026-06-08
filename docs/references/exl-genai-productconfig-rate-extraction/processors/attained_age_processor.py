"""
Excel Rate Mapper Processor for Lambda Deployment
==================================================

Processor that handles Excel-based rate mapping and extraction for AWS Lambda.
Adapted from the local attained_age processor for S3 integration.
"""

import os
import sys
import io
import logging
from typing import List, Union, Optional, Dict, Any
import pandas as pd
import boto3
from botocore.exceptions import ClientError
from processors.base_processor import BaseProcessor


class AttainedAgeProcessor(BaseProcessor):
    """
    Processor for Excel rate mapping - extracts and maps rate values from different tabs
    based on Lifesys Ratekey column values. Optimized for AWS Lambda execution.
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        
    def find_matching_sheet(self, target: str, available: List[str]) -> Union[str, None]:
        """
        Find the best matching sheet name for a given target name.
        
        Args:
            target: Target sheet name to match
            available: List of available sheet names
            
        Returns:
            Best matching sheet name or None if no match found
        """
        if not target or not available:
            return None
            
        target_lower = target.lower().strip()
        
        # Exact match (case insensitive)
        for sheet in available:
            if sheet.lower().strip() == target_lower:
                return sheet
        
        # Handle cases like "1 AD030" -> "AD030"
        # Remove numeric prefixes and spaces
        target_cleaned = target_lower
        # Remove patterns like "1 " from the beginning
        import re
        target_cleaned = re.sub(r'^\d+\s+', '', target_cleaned)
        
        # Try exact match with cleaned target
        for sheet in available:
            if sheet.lower().strip() == target_cleaned:
                return sheet
        
        # Partial match with cleaned target
        for sheet in available:
            sheet_lower = sheet.lower().strip()
            if target_cleaned in sheet_lower or sheet_lower in target_cleaned:
                return sheet
                
        # Original partial match logic as fallback
        for sheet in available:
            if target_lower in sheet.lower() or sheet.lower() in target_lower:
                return sheet
                
        return None

    def extract_rate_from_sheet(self, excel_data: Dict[str, pd.DataFrame], sheet_name: str, target_value: str) -> Union[float, None]:
        """
        Extract rate from a specific sheet by searching for target value.
        
        Args:
            excel_data: Dictionary of all Excel sheets
            sheet_name: Sheet name to search in
            target_value: Value to search for (e.g., "AD036")
            
        Returns:
            Extracted rate as float or None if not found
        """
        try:
            if sheet_name not in excel_data:
                return None
                
            df_pd = excel_data[sheet_name]
            
            # Strategy 1: Look for any numeric value that could be a rate
            # Focus on values that look like rates (typically < 5.0 for this data)
            found_rates = []
            
            for row_idx in range(len(df_pd)):
                for col_idx in range(len(df_pd.columns)):
                    cell_value = df_pd.iloc[row_idx, col_idx]
                    if pd.notna(cell_value):
                        try:
                            # Try to convert to float
                            rate_str = str(cell_value).replace('%', '').replace(',', '').strip()
                            if rate_str and rate_str.lower() not in ['nan', 'none', '']:
                                rate_float = float(rate_str)
                                # Focus on values that look like rates (< 5.0) vs ages (18-102)
                                # This helps distinguish between rate values and age values
                                if 0 <= rate_float <= 5.0:
                                    found_rates.append(rate_float)
                        except (ValueError, TypeError):
                            continue
            
            # If we found rates, return the first one
            if found_rates:
                return found_rates[0]
                
            # Strategy 2: Look for values in broader range if no small rates found
            broader_rates = []
            for row_idx in range(len(df_pd)):
                for col_idx in range(len(df_pd.columns)):
                    cell_value = df_pd.iloc[row_idx, col_idx]
                    if pd.notna(cell_value):
                        try:
                            rate_str = str(cell_value).replace('%', '').replace(',', '').strip()
                            if rate_str and rate_str.lower() not in ['nan', 'none', '']:
                                rate_float = float(rate_str)
                                if 0 <= rate_float <= 100:
                                    broader_rates.append(rate_float)
                        except (ValueError, TypeError):
                            continue
            
            if broader_rates:
                return broader_rates[0]
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error extracting rate from sheet '{sheet_name}': {e}")
            return None

    def process_excel_rate_mapping(
        self, 
        excel_data: Dict[str, pd.DataFrame],
        main_sheet: str = "master", 
        lifesys_column: str = "Lifesys Ratekey"
    ) -> pd.DataFrame:
        """
        Complete function to process Excel data and extract rate mappings.
        
        Args:
            excel_data: Dictionary of all Excel sheets {sheet_name: DataFrame}
            main_sheet: Name of the main sheet (default: "master")
            lifesys_column: Name of the Lifesys Ratekey column
        
        Returns:
            Pandas DataFrame with first 3 columns plus extracted_rate column
        """
        try:
            self.logger.info(f"Processing attained age Excel data")
            self.logger.info(f"Main sheet: {main_sheet}")
            self.logger.info(f"Lifesys column: {lifesys_column}")
            
            sheet_names = list(excel_data.keys())
            self.logger.info(f"Available sheets: {sheet_names}")
            
            # Find the main sheet
            main_sheet_actual = self.find_matching_sheet(main_sheet, sheet_names)
            if not main_sheet_actual:
                self.logger.error(f"Main sheet '{main_sheet}' not found.")
                return pd.DataFrame()
                
            self.logger.info(f"Using main sheet: '{main_sheet_actual}'")
            
            # Get the main dataframe
            main_df = excel_data[main_sheet_actual]
            self.logger.info(f"Main sheet shape: {main_df.shape}")
            self.logger.info(f"Main sheet columns: {main_df.columns.tolist()}")
            
            # Validate Lifesys column exists
            if lifesys_column not in main_df.columns:
                # Try to find similar column name
                possible_cols = [col for col in main_df.columns if 'lifesys' in col.lower() and 'ratekey' in col.lower()]
                if possible_cols:
                    lifesys_column = possible_cols[0]
                    self.logger.info(f"Using similar column: '{lifesys_column}'")
                else:
                    self.logger.error(f"Column '{lifesys_column}' not found.")
                    return pd.DataFrame()
            
            # Get first 3 columns
            first_3_cols = main_df.iloc[:, :3]  # First 3 columns
            lifesys_values = main_df[lifesys_column].tolist()
            
            self.logger.info(f"Processing {len(lifesys_values)} Lifesys Ratekey values...")
            
            # Extract rates for each Lifesys Ratekey
            extracted_rates = []
            failed_extractions = []
            
            for i, lifesys_value in enumerate(lifesys_values):
                if pd.isna(lifesys_value) or str(lifesys_value).strip() == "":
                    extracted_rates.append(None)
                    continue
                    
                lifesys_str = str(lifesys_value).strip()
                
                # Try to find matching sheet
                matching_sheet = self.find_matching_sheet(lifesys_str, sheet_names)
                rate = None
                
                if matching_sheet:
                    rate = self.extract_rate_from_sheet(excel_data, matching_sheet, lifesys_str)
                    if rate is None:
                        failed_extractions.append(f"{lifesys_str} -> {matching_sheet} (sheet found but rate extraction failed)")
                else:
                    failed_extractions.append(f"{lifesys_str} (no matching sheet found)")
                        
                extracted_rates.append(rate)
                
                if (i + 1) % 25 == 0:
                    self.logger.info(f"Processed {i + 1}/{len(lifesys_values)} values...")
            
            if failed_extractions:
                self.logger.warning(f"Failed extractions ({len(failed_extractions)}):")
                for failure in failed_extractions[:5]:  # Show first 5 failures
                    self.logger.warning(f"  - {failure}")
                if len(failed_extractions) > 5:
                    self.logger.warning(f"  ... and {len(failed_extractions) - 5} more")
            
            # Add extracted_rate column
            result_df = first_3_cols.copy()
            result_df['extracted_rate'] = extracted_rates
            
            successful_extractions = sum(1 for rate in extracted_rates if rate is not None)
            self.logger.info(f"Extraction complete!")
            self.logger.info(f"Successfully extracted rates: {successful_extractions}/{len(extracted_rates)}")
            self.logger.info(f"Success rate: {(successful_extractions/len(extracted_rates)*100):.1f}%")
            
            return result_df
            
        except Exception as e:
            self.logger.error(f"Error in process_excel_rate_mapping: {e}", exc_info=True)
            return pd.DataFrame()

    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process a single DataFrame (not applicable for attained_age which needs multi-sheet Excel).
        This is kept for compatibility with the processor interface.
        
        Args:
            df: Input DataFrame
            
        Returns:
            None - attained_age requires multi-sheet processing
        """
        self.logger.warning("Attained age processing requires multi-sheet Excel data. Use process_excel_data instead.")
        return None

    def process_excel_data(self, excel_data: Dict[str, pd.DataFrame], **kwargs) -> Optional[pd.DataFrame]:
        """
        Process Excel data with multiple sheets for attained age rate mapping.
        
        Args:
            excel_data: Dictionary of all Excel sheets {sheet_name: DataFrame}
            **kwargs: Additional arguments (main_sheet, lifesys_column)
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            # Extract processing parameters
            main_sheet = kwargs.get('main_sheet', 'master')
            lifesys_column = kwargs.get('lifesys_column', 'Lifesys Ratekey')
            
            # Process using the rate mapping logic
            result_df = self.process_excel_rate_mapping(
                excel_data=excel_data,
                main_sheet=main_sheet,
                lifesys_column=lifesys_column
            )
            
            if result_df.empty:
                return None
                
            return result_df
            
        except Exception as e:
            self.logger.error(f"Error processing Excel data: {e}", exc_info=True)
            return None