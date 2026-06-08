import pandas as pd
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod

class BaseProcessor(ABC):
    """
    Abstract base class for all rate processors.
    """
    
    @abstractmethod
    def process_dataframe(self, df: pd.DataFrame) -> Optional[pd.DataFrame]:
        """
        Process a single DataFrame.
        
        Args:
            df: The input DataFrame to process.
            
        Returns:
            The processed DataFrame or None if processing fails.
        """
        pass
        
    def process_excel_sheet(self, df: pd.DataFrame, sheet_name: str) -> Optional[pd.DataFrame]:
        """
        Process an Excel sheet. Default implementation calls process_dataframe.
        
        Args:
            df: The input DataFrame to process.
            sheet_name: The name of the sheet.
            
        Returns:
            The processed DataFrame or None if processing fails.
        """
        return self.process_dataframe(df)

    def process_excel_data(self, excel_data: Dict[str, pd.DataFrame], **kwargs) -> Optional[pd.DataFrame]:
        """
        Process multiple Excel sheets. Not implemented by default.
        """
        raise NotImplementedError("This processor does not support multi-sheet processing natively.")
