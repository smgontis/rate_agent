"""
CFO Rate Files Processor for AWS Lambda
=======================================

Processes CFO rate files including A100, C100, B100, and DB2 formats.
Uses discount-based calculations for accurate smoking category rates.
Vectorized for performance optimization.
"""

import pandas as pd
import numpy as np
import os
from typing import Dict, List, Any, Optional
import logging
from processors.base_processor import BaseProcessor

class CFOProcessor(BaseProcessor):
    """
    Processor for CFO rate files with standardized output format
    """
    
    def __init__(self):
        """Initialize CFO processor"""
        self.output_columns = ['Rate ID', 'Rate Type', 'Gender', 'Band', 'UW Class', 'Age', 'Rate']
        self.logger = logging.getLogger(__name__)
        
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process DataFrame for lambda compatibility
        """
        try:
            column_names = [str(col).upper() for col in df.columns]
            
            if 'PLAN' in column_names and 'AGE' in column_names and 'MALE' in column_names:
                result = self._process_cfo_a100(df)
            elif 'PFD-DISC-1' in column_names or 'NS-DISC-1' in column_names:
                result = self._process_cfo_c100(df)
            elif 'FULLPLAN' in column_names and 'GP_BASIC_PREM' in column_names:
                result = self._process_cfo_db2(df)
            else:
                result = self._process_cfo_b100(df)
            
            if result['status'] == 'success':
                return result['data']
            else:
                self.logger.error(f"CFO processing failed: {result.get('error')}")
                return None
                
        except Exception as e:
            self.logger.error(f"Error in process_dataframe: {str(e)}")
            return None
        
    def process_file(self, df: pd.DataFrame, file_name: str) -> Dict[str, Any]:
        """Process CFO file based on detected format"""
        try:
            file_name_upper = file_name.upper()
            
            if 'A100' in file_name_upper:
                return self._process_cfo_a100(df)
            elif 'C100' in file_name_upper:
                return self._process_cfo_c100(df)
            elif 'B100' in file_name_upper:
                return self._process_cfo_b100(df)
            elif 'DB2' in file_name_upper:
                return self._process_cfo_db2(df)
            else:
                return {
                    'status': 'error',
                    'error': f'Unknown CFO file type: {file_name}',
                    'data': pd.DataFrame()
                }
                
        except Exception as e:
            self.logger.error(f"Error processing CFO file {file_name}: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'data': pd.DataFrame()
            }
    
    def _process_cfo_a100(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Process CFO_A100 files - simple plan-based rates (Vectorized)"""
        try:
            df_clean = df.copy()
            df_clean.columns = df_clean.columns.astype(str).str.strip()
            
            melted_df = df_clean.melt(id_vars=['Plan', 'Age'], 
                                value_vars=['Male', 'Female'], 
                                var_name='Gender', 
                                value_name='Rate')
            
            melted_df['Rate'] = pd.to_numeric(melted_df['Rate'], errors='coerce')
            melted_df = melted_df[melted_df['Rate'] > 0].dropna(subset=['Plan', 'Age', 'Rate'])
            
            melted_df['Rate ID'] = melted_df['Plan'].astype(str).str.strip()
            melted_df['Rate Type'] = 'issue_age'
            melted_df['Gender'] = melted_df['Gender'].str[0].str.upper()
            melted_df['Band'] = 0
            melted_df['UW Class'] = 'S'
            melted_df['Age'] = melted_df['Age'].astype(int)
            melted_df['Rate'] = melted_df['Rate'].round(4)
            
            result_df = melted_df[self.output_columns].copy()
            return {
                'status': 'success',
                'records_processed': len(df),
                'records_generated': len(result_df),
                'data': result_df
            }
        except Exception as e:
            return {'status': 'error', 'error': str(e), 'data': pd.DataFrame()}
    
    def _process_cfo_c100(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Process CFO_C100 files - age/band with discount calculations (Vectorized)"""
        try:
            df_clean = df.copy()
            df_clean['Gender'] = df_clean['Gender'].astype(str).str.upper()
            
            df_clean['base_rate'] = np.where(df_clean['Gender'] == 'M', 
                                             df_clean['Male Discount 0'], 
                                             df_clean['Female Discount 0'])
            
            df_clean['S'] = df_clean['base_rate']
            df_clean['N'] = df_clean['base_rate'] - df_clean['NS-DISC-1']
            df_clean['P'] = df_clean['base_rate'] - df_clean['PFD-DISC-1'] - df_clean['NS-DISC-1']
            df_clean['T'] = df_clean['base_rate'] - df_clean['PFD-DISC-1']
            
            for uw in ['S', 'N', 'P', 'T']:
                df_clean[uw] = df_clean[uw].clip(lower=0)
                
            melted_df = df_clean.melt(id_vars=['Age', 'Band', 'Gender'], 
                                value_vars=['S', 'N', 'P', 'T'], 
                                var_name='UW Class', 
                                value_name='Rate')
            
            melted_df = melted_df.dropna(subset=['Age', 'Band', 'Rate'])
            
            melted_df['Rate ID'] = melted_df['Age'].astype(int).astype(str) + '_' + melted_df['Band'].astype(int).astype(str)
            melted_df['Rate Type'] = 'issue_age'
            melted_df['Age'] = melted_df['Age'].astype(int)
            melted_df['Band'] = melted_df['Band'].astype(int)
            melted_df['Rate'] = melted_df['Rate'].round(4)
            
            result_df = melted_df[self.output_columns].copy()
            return {
                'status': 'success',
                'records_processed': len(df),
                'records_generated': len(result_df),
                'data': result_df
            }
        except Exception as e:
            return {'status': 'error', 'error': str(e), 'data': pd.DataFrame()}
    
    def _process_cfo_b100(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Process CFO_B100 files - discount-based calculations (Vectorized)"""
        try:
            data_start_row = None
            for i in range(len(df)):
                val = df.iloc[i, 0]
                if pd.notna(val) and str(val).strip().isdigit():
                    data_start_row = i
                    break
            
            if data_start_row is None:
                return {'status': 'error', 'error': 'Could not find data start row', 'data': pd.DataFrame()}
            
            data_df = df.iloc[data_start_row:].dropna(how='all').copy()
            
            data_df = data_df.rename(columns={
                data_df.columns[0]: 'Plan Code',
                data_df.columns[1]: 'Interest Code',
                data_df.columns[3]: 'Age',
                data_df.columns[4]: 'Base_M',
                data_df.columns[5]: 'Base_F',
                data_df.columns[7]: 'Disc_S',
                data_df.columns[8]: 'Disc_N',
                data_df.columns[9]: 'Disc_P',
                data_df.columns[10]: 'Disc_T'
            })
            
            data_df = data_df.dropna(subset=['Plan Code', 'Age'])
            
            for col in ['Base_M', 'Base_F', 'Disc_S', 'Disc_N', 'Disc_P', 'Disc_T']:
                data_df[col] = pd.to_numeric(data_df[col], errors='coerce').fillna(0)
                
            data_df = data_df[(data_df['Base_M'] > 0) | (data_df['Base_F'] > 0)]
            
            data_df['Rate ID'] = data_df['Plan Code'].astype(str).str.strip() + '_' + data_df['Interest Code'].astype(str).str.strip()
            
            dfs = []
            for gender, base_col in [('M', 'Base_M'), ('F', 'Base_F')]:
                for uw_class, disc_col in [('S', 'Disc_S'), ('N', 'Disc_N'), ('P', 'Disc_P'), ('T', 'Disc_T')]:
                    temp = data_df[['Rate ID', 'Age']].copy()
                    temp['Gender'] = gender
                    temp['UW Class'] = uw_class
                    temp['Rate'] = (data_df[base_col] - data_df[disc_col]).clip(lower=0)
                    temp['Band'] = 0
                    temp['Rate Type'] = 'issue_age'
                    dfs.append(temp)
            
            result_df = pd.concat(dfs, ignore_index=True)
            result_df = result_df[result_df['Rate'] > 0]
            result_df['Age'] = result_df['Age'].astype(int)
            result_df['Rate'] = result_df['Rate'].round(4)
            
            result_df = result_df[self.output_columns]
            
            return {
                'status': 'success',
                'records_processed': len(data_df),
                'records_generated': len(result_df),
                'data': result_df
            }
        except Exception as e:
            return {'status': 'error', 'error': str(e), 'data': pd.DataFrame()}
    
    def _process_cfo_db2(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Process CFO_DB2 files - large files (Vectorized)"""
        try:
            has_new_format = 'J' in df.columns and 'K' in df.columns and 'L' in df.columns
            has_old_format = 'GP_BASIC_PREM' in df.columns and 'GP_PFD_DISC' in df.columns
            
            result_df = pd.DataFrame()
            
            if has_new_format:
                data_df = df.dropna(subset=['GPPlan']).copy()
                data_df['GPPlan'] = data_df['GPPlan'].astype(str).str.strip()
                data_df['Age'] = data_df['Age'].astype(int)
                data_df['Band'] = data_df['Band'].astype(int)
                
                # Extract gender from last digit of GPPlan
                last_digit = data_df['GPPlan'].str[-1]
                data_df['Gender'] = np.where(last_digit == '7', 'M', np.where(last_digit == '8', 'F', 'U'))
                
                for col in ['J', 'K', 'L']:
                    data_df[col] = pd.to_numeric(data_df[col], errors='coerce').fillna(0)
                
                data_df['S'] = data_df['J']
                data_df['N'] = data_df['J'] - data_df['K']
                data_df['P'] = data_df['J'] - data_df['K'] - data_df['L']
                data_df['T'] = data_df['J'] - data_df['L']
                
                for uw in ['S', 'N', 'P', 'T']:
                    data_df[uw] = data_df[uw].clip(lower=0)
                
                melted_df = data_df.melt(id_vars=['GPPlan', 'Gender', 'Band', 'Age'],
                                         value_vars=['S', 'N', 'P', 'T'],
                                         var_name='UW Class',
                                         value_name='Rate')
                
                melted_df['Rate ID'] = melted_df['GPPlan']
                melted_df['Rate Type'] = 'issue_age'
                
                result_df = melted_df[melted_df['Rate'] > 0][self.output_columns].copy()
                result_df['Rate'] = result_df['Rate'].round(4)
                
            elif has_old_format:
                data_df = df.dropna(subset=['FullPlan', 'GP_AGE']).copy()
                data_df['FullPlan'] = data_df['FullPlan'].astype(str).str.strip()
                data_df['Age'] = data_df['GP_AGE'].astype(int)
                data_df['Band'] = data_df['GP_BAND'].astype(int)
                
                for col in ['GP_BASIC_PREM', 'GP_PFD_DISC', 'GP_NS_DISC']:
                    data_df[col] = pd.to_numeric(data_df[col], errors='coerce').fillna(0)
                    
                data_df = data_df[data_df['GP_BASIC_PREM'] > 0]
                
                data_df['S'] = data_df['GP_BASIC_PREM']
                data_df['N'] = data_df['GP_BASIC_PREM'] - data_df['GP_NS_DISC']
                data_df['P'] = data_df['GP_BASIC_PREM'] - data_df['GP_PFD_DISC'] - data_df['GP_NS_DISC']
                data_df['T'] = data_df['GP_BASIC_PREM'] - data_df['GP_PFD_DISC']
                
                for uw in ['S', 'N', 'P', 'T']:
                    data_df[uw] = data_df[uw].clip(lower=0)
                
                dfs = []
                for gender in ['M', 'F']:
                    melted_df = data_df.melt(id_vars=['FullPlan', 'Band', 'Age'],
                                             value_vars=['S', 'N', 'P', 'T'],
                                             var_name='UW Class',
                                             value_name='Rate')
                    melted_df['Gender'] = gender
                    melted_df['Rate ID'] = melted_df['FullPlan']
                    melted_df['Rate Type'] = 'issue_age'
                    dfs.append(melted_df)
                
                result_df = pd.concat(dfs, ignore_index=True)
                result_df = result_df[result_df['Rate'] > 0][self.output_columns].copy()
                result_df['Rate'] = result_df['Rate'].round(4)
                
            return {
                'status': 'success',
                'records_processed': len(df),
                'records_generated': len(result_df),
                'data': result_df
            }
        except Exception as e:
            return {'status': 'error', 'error': str(e), 'data': pd.DataFrame()}
