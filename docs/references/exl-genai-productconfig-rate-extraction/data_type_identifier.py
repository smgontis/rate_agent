"""
Data Type Identifier for AWS Lambda
===================================

Lightweight version of the data type identifier optimized for Lambda execution.
"""

import pandas as pd
import logging

class DataTypeIdentifier:
    """
    Identifies data type based on DataFrame content analysis
    """
    
    def __init__(self):
        """Initialize the identifier"""
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def identify_data_type_from_dataframe(self, df: pd.DataFrame) -> str:
        """
        Identify the data type based on DataFrame content analysis
        
        Args:
            df: Input DataFrame to analyze
            
        Returns:
            str: Data type ('HVWL_CV_Codes', 'glwb210', 'glwb320', 'cfo', or 'invalid')
        """
        try:
            # 1. Check column names first (fastest)
            column_names = [str(col).upper() for col in df.columns]
            
            # CFO A100 pattern
            if 'PLAN' in column_names and 'AGE' in column_names and 'MALE' in column_names and 'FEMALE' in column_names:
                return 'cfo'
            
            # CFO C100 pattern  
            if 'PFD-DISC-1' in column_names or 'NS-DISC-1' in column_names:
                return 'cfo'
            
            # CFO B100 pattern - look for discount columns (more flexible)
            discount_patterns = ['DISCOUNT', 'DISC']
            has_discount = any(pattern in col for col in column_names for pattern in discount_patterns)
            has_baserate = any('BASERATE' in col for col in column_names)
            
            if has_discount and (has_baserate or 'PLAN' in column_names or 'ISSUE AGE' in column_names):
                return 'cfo'
            
            # CFO DB2 pattern
            if 'FULLPLAN' in column_names and 'GP_BASIC_PREM' in column_names and 'GP_PFD_DISC' in column_names:
                return 'cfo'
            
            # CFO DB2 new premium trim format
            if 'GPPLAN' in column_names and 'J' in column_names and 'K' in column_names and 'L' in column_names:
                return 'cfo'
            
            # Mortality Improvement patterns
            mortality_keywords = ['BASE_MORTALITY', 'MORTALITY_RATE', 'IMPROVEMENT_SCALE']
            if any(key in col for col in column_names for key in mortality_keywords):
                return 'mortality_improvement'
            
            # 2. If not CFO/Mortality, check content of the first few rows (memory efficient)
            head_str = df.head(20).astype(str).to_string().upper()
            
            if 'CLASS-BASE-SUB' in head_str:
                return 'HVWL_CV_Codes'
            
            if 'BASE_MORTALITY_RATE' in head_str or 'MORTALITY_IMPROVEMENT_SCALE' in head_str:
                return 'mortality_improvement'
            
            has_single_life_payout = 'SINGLE LIFE PAYOUT FACTORS BY ATTAINED AGE' in head_str
            has_issue_age = 'ISSUE AGE' in head_str
            
            if has_single_life_payout and has_issue_age:
                return 'glwb320'
            elif has_single_life_payout:
                return 'glwb210'
            
            return 'invalid'
            
        except Exception as e:
            self.logger.error(f"Error identifying data type: {e}")
            return 'invalid'
