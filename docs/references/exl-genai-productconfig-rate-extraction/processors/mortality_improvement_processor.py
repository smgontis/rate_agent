"""
Mortality Improvement Processor for AWS Lambda
=============================================

Processor that handles mortality rate generation with improvement scales.
Adapted from the generate_2027_correct.py script for modular deployment.
"""

import pandas as pd
import io
import os
from typing import Dict, Any, Optional, List
import logging
from processors.base_processor import BaseProcessor

class MortalityImprovementProcessor(BaseProcessor):
    """
    Processor for generating mortality rates from base tables and improvement scales.
    Uses an issue_year and improvement_base_year to calculate final rates.
    """
    
    def __init__(self):
        """Initialize the processor"""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.improvement_base_year = 2012 # Standard base year for improvement calculations
        
    def process_excel_data(self, excel_data: Dict[str, pd.DataFrame], **kwargs) -> Optional[pd.DataFrame]:
        """
        Process Excel data containing base mortality and improvement scales.
        
        Args:
            excel_data: Dictionary of all Excel sheets {sheet_name: DataFrame}
            **kwargs: Additional arguments (issue_year, rate_id_prefix)
            
        Returns:
            Processed DataFrame or None if processing fails
        """
        try:
            # Extract processing parameters
            issue_year = kwargs.get('issue_year')
            if issue_year is None:
                # Try to extract from first sheet name if it looks like a year
                for sheet_name in excel_data.keys():
                    if sheet_name.isdigit() and len(sheet_name) == 4:
                        issue_year = int(sheet_name)
                        break
            
            if issue_year is None:
                self.logger.error("No issue_year provided or found in sheet names")
                # Default to current year or 2027 if missing? 
                # Let's keep it required for now as it's critical.
                return None
                
            rate_id_prefix = kwargs.get('rate_id_prefix', f"{issue_year}IA")
            
            self.logger.info(f"Processing mortality improvement for issue_year: {issue_year}")
            
            # 1. Extract Base Mortality Rates (Male and Female)
            base_rates = self._extract_base_rates(excel_data)
            if not base_rates['male'] and not base_rates['female']:
                self.logger.error("Could not extract any base mortality rates")
                return None
                
            # 2. Extract Improvement Scales (Male and Female)
            imp_scales = self._extract_improvement_scales(excel_data)
            
            # 3. Calculate rates for both genders
            rows = []
            genders = ['Male', 'Female']
            
            for gender in genders:
                gender_key = gender.lower()
                gender_base = base_rates[gender_key]
                gender_scale = imp_scales[gender_key]
                
                # Ages 40 to 120
                for issue_age in range(40, 121):
                    for duration in range(1, 81):
                        attained_age = issue_age + duration - 1
                        
                        if attained_age in gender_base:
                            base_rate = gender_base[attained_age]
                            # Use gender-specific scale, default to 1%
                            scale = gender_scale.get(attained_age, 0.01) 
                            
                            years_imp = (issue_year + duration - 1) - self.improvement_base_year
                            final_rate = base_rate * ((1 - scale) ** years_imp)
                        else:
                            final_rate = 0.0

                        rows.append({
                            'Rate ID': rate_id_prefix,
                            'Rate Type': 'PM',
                            'Age': issue_age,
                            'Gender': gender,
                            'Band': 1,
                            'UW Class': 'S',
                            'Duration': duration,
                            'Rate': final_rate
                        })

            result_df = pd.DataFrame(rows)
            self.logger.info(f"Generated {len(result_df):,} records (Male & Female) for {issue_year}")
            return result_df
            
        except Exception as e:
            self.logger.error(f"Error in MortalityImprovementProcessor: {str(e)}")
            return None

    def _extract_base_rates(self, excel_data: Dict[str, pd.DataFrame]) -> Dict[str, Dict[int, float]]:
        """Extract base mortality rates for Male and Female"""
        base_rates = {'male': {}, 'female': {}}
        target_sheet = None
        
        for sheet in excel_data.keys():
            if 'base_mortality_rate' in sheet.lower():
                target_sheet = sheet
                break
                
        if not target_sheet:
            return base_rates
            
        df = excel_data[target_sheet]
        
        # Male in cols 0, 1; Female in cols 4, 5
        for idx, row in df.iterrows():
            try:
                # Male
                age_m_val = row.iloc[0]
                if pd.notna(age_m_val):
                    try:
                        age_m = int(float(age_m_val))
                        rate_m = float(row.iloc[1]) if pd.notna(row.iloc[1]) else 0.0
                        base_rates['male'][age_m] = rate_m
                    except (ValueError, TypeError): pass
                
                # Female
                if len(row) >= 6:
                    age_f_val = row.iloc[4]
                    if pd.notna(age_f_val):
                        try:
                            age_f = int(float(age_f_val))
                            rate_f = float(row.iloc[5]) if pd.notna(row.iloc[5]) else 0.0
                            base_rates['female'][age_f] = rate_f
                        except (ValueError, TypeError): pass
            except Exception: continue
                
        return base_rates

    def _extract_improvement_scales(self, excel_data: Dict[str, pd.DataFrame]) -> Dict[str, Dict[int, float]]:
        """Extract improvement scales for Male and Female"""
        imp_scales = {'male': {}, 'female': {}}
        target_sheet = None
        
        for sheet in excel_data.keys():
            if 'mortality_improvement_scale' in sheet.lower() or 'improvement_scale' in sheet.lower():
                target_sheet = sheet
                break
                
        if not target_sheet:
            return imp_scales
            
        df = excel_data[target_sheet]
        
        # Column 0: Age, Column 1: Male, Column 2: Female
        for idx, row in df.iterrows():
            try:
                age_val = row.iloc[0]
                if pd.notna(age_val):
                    try:
                        age = int(float(age_val))
                        # Male scale
                        if len(row) > 1:
                            scale_m = float(row.iloc[1]) if pd.notna(row.iloc[1]) else 0.01
                            imp_scales['male'][age] = scale_m
                        # Female scale
                        if len(row) > 2:
                            scale_f = float(row.iloc[2]) if pd.notna(row.iloc[2]) else 0.01
                            imp_scales['female'][age] = scale_f
                    except (ValueError, TypeError): pass
            except Exception: continue
                
        return imp_scales

    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """Compatibility method - not used for multi-sheet mortality processing"""
        return None
