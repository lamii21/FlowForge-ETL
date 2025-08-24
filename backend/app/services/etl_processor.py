# -*- coding: utf-8 -*-
"""
FlowForge ETL - Complete ETL Processor
Main orchestrator for the complete ETL pipeline
"""

import os
import uuid
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from pathlib import Path
import json
from datetime import datetime, date
import re
from dataclasses import dataclass, asdict
from enum import Enum
import logging
import tempfile

logger = logging.getLogger(__name__)


class FileFormat(Enum):
    """Supported file formats"""
    CSV = "csv"
    EXCEL = "excel"
    JSON = "json"


class ValidationSeverity(Enum):
    """Validation error severity levels"""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationError:
    """Validation error structure"""
    row: Optional[int]
    column: Optional[str]
    severity: ValidationSeverity
    message: str
    value: Optional[Any] = None


@dataclass
class ProcessingMetrics:
    """KPI metrics for processing results"""
    total_rows: int = 0
    processed_rows: int = 0
    duplicates_removed: int = 0
    missing_values_filled: int = 0
    lookup_matches: int = 0
    lookup_unmatched: int = 0
    validation_errors: int = 0
    validation_warnings: int = 0
    processing_time_seconds: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ColumnInfo:
    """Column metadata information"""
    name: str
    dtype: str
    null_count: int
    unique_count: int
    sample_values: List[Any]
    is_numeric: bool = False
    is_date: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PreviewData:
    """Data preview structure"""
    columns: List[ColumnInfo]
    sample_rows: List[Dict[str, Any]]
    total_rows: int
    sheets: Optional[List[str]] = None  # For Excel files
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'columns': [col.to_dict() for col in self.columns],
            'sample_rows': self.sample_rows,
            'total_rows': self.total_rows,
            'sheets': self.sheets
        }


@dataclass
class ProcessingConfig:
    """Configuration for file processing"""
    # File selection
    selected_sheet: Optional[str] = None
    selected_columns: Optional[List[str]] = None
    excluded_columns: Optional[List[str]] = None
    
    # Data cleaning
    standardize_column_names: bool = True
    handle_missing_values: bool = True
    missing_value_strategy: str = "fill_na"  # fill_na, drop_rows, fill_zero, fill_custom
    custom_fill_value: Optional[str] = "N/A"
    normalize_data: bool = True
    remove_duplicates: bool = True
    trim_whitespace: bool = True
    
    # Lookup configuration
    master_dataset_path: Optional[str] = None
    lookup_key_column: Optional[str] = None
    master_key_column: Optional[str] = None
    
    # Validation
    required_columns: Optional[List[str]] = None
    numeric_columns: Optional[List[str]] = None
    date_columns: Optional[List[str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ProcessingResult:
    """Complete processing result"""
    processed_data: pd.DataFrame
    metrics: ProcessingMetrics
    validation_errors: List[ValidationError]
    preview_data: PreviewData
    output_files: Dict[str, str]  # format -> file_path
    processing_log_path: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'metrics': self.metrics.to_dict(),
            'validation_errors': [
                {
                    'row': e.row,
                    'column': e.column,
                    'severity': e.severity.value,
                    'message': e.message,
                    'value': str(e.value) if e.value is not None else None
                }
                for e in self.validation_errors
            ],
            'preview_data': self.preview_data.to_dict(),
            'output_files': self.output_files,
            'processing_log_path': self.processing_log_path
        }


class FlowForgeETLProcessor:
    """Main ETL processor orchestrating the complete pipeline"""
    
    def __init__(self, output_dir: str = "processed_files"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def detect_file_format(self, file_path: str) -> FileFormat:
        """Detect file format from extension"""
        extension = Path(file_path).suffix.lower()
        if extension == '.csv':
            return FileFormat.CSV
        elif extension in ['.xlsx', '.xls']:
            return FileFormat.EXCEL
        elif extension == '.json':
            return FileFormat.JSON
        else:
            raise ValueError(f"Unsupported file format: {extension}")
    
    def load_data(self, file_path: str, sheet_name: Optional[str] = None) -> pd.DataFrame:
        """Load data from file into DataFrame"""
        file_format = self.detect_file_format(file_path)
        
        try:
            if file_format == FileFormat.CSV:
                # Try different encodings
                for encoding in ['utf-8', 'latin-1', 'cp1252']:
                    try:
                        df = pd.read_csv(file_path, encoding=encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    raise ValueError("Could not decode CSV file")
                    
            elif file_format == FileFormat.EXCEL:
                df = pd.read_excel(file_path, sheet_name=sheet_name)
                
            elif file_format == FileFormat.JSON:
                df = pd.read_json(file_path)
                
            logger.info(f"Successfully loaded {len(df)} rows from {file_path}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading file {file_path}: {e}")
            raise ValueError(f"Could not load file: {e}")
    
    def get_file_preview(self, file_path: str, sheet_name: Optional[str] = None,
                        sample_size: int = 10) -> PreviewData:
        """Get file preview without full processing"""
        try:
            # For Excel files, get sheet information
            sheets = None
            if self.detect_file_format(file_path) == FileFormat.EXCEL:
                try:
                    excel_file = pd.ExcelFile(file_path)
                    sheets = excel_file.sheet_names
                    if sheet_name is None and sheets:
                        sheet_name = sheets[0]  # Default to first sheet
                except:
                    pass
            
            # Load data
            df = self.load_data(file_path, sheet_name)
            
            # Generate preview
            columns = []
            for col in df.columns:
                series = df[col]
                is_numeric = pd.api.types.is_numeric_dtype(series)
                is_date = pd.api.types.is_datetime64_any_dtype(series)
                sample_values = series.dropna().head(5).tolist()
                
                column_info = ColumnInfo(
                    name=str(col),
                    dtype=str(series.dtype),
                    null_count=int(series.isnull().sum()),
                    unique_count=int(series.nunique()),
                    sample_values=sample_values,
                    is_numeric=is_numeric,
                    is_date=is_date
                )
                columns.append(column_info)
            
            sample_rows = df.head(sample_size).fillna("").to_dict('records')
            
            preview = PreviewData(
                columns=columns,
                sample_rows=sample_rows,
                total_rows=len(df),
                sheets=sheets
            )
            
            return preview
            
        except Exception as e:
            logger.error(f"Error generating preview for {file_path}: {e}")
            raise
    
    def process_file(self, file_path: str, config: ProcessingConfig) -> ProcessingResult:
        """Execute complete ETL pipeline"""
        start_time = datetime.now()
        metrics = ProcessingMetrics()
        validation_errors = []
        
        try:
            logger.info(f"Starting ETL processing for: {file_path}")
            
            # EXTRACT PHASE
            df = self.load_data(file_path, config.selected_sheet)
            metrics.total_rows = len(df)
            
            # Apply column selection
            if config.selected_columns:
                df = df[config.selected_columns]
            elif config.excluded_columns:
                df = df.drop(columns=config.excluded_columns, errors='ignore')
            
            # Generate preview
            preview_data = self.get_file_preview(file_path)
            
            # TRANSFORM PHASE
            if config.standardize_column_names:
                df = self.standardize_column_names(df)
            
            if config.handle_missing_values:
                df, filled_count = self.handle_missing_values(df, config.missing_value_strategy, config.custom_fill_value)
                metrics.missing_values_filled = filled_count
            
            if config.normalize_data:
                df = self.normalize_data(df)
            
            if config.remove_duplicates:
                df, duplicates_removed = self.remove_duplicates(df)
                metrics.duplicates_removed = duplicates_removed
            
            # Convert data types
            df = self.convert_data_types(df, config.numeric_columns, config.date_columns)
            
            # VALIDATION PHASE
            if config.required_columns:
                validation_errors.extend(self.validate_required_columns(df, config.required_columns))
            
            validation_errors.extend(self.validate_data_types(df, config.numeric_columns, config.date_columns))
            
            # Update metrics
            metrics.processed_rows = len(df)
            metrics.validation_errors = len([e for e in validation_errors if e.severity == ValidationSeverity.ERROR])
            metrics.validation_warnings = len([e for e in validation_errors if e.severity == ValidationSeverity.WARNING])
            
            # LOAD PHASE
            base_name = Path(file_path).stem
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            unique_id = str(uuid.uuid4())[:8]
            
            output_files = {}
            
            # Export to different formats
            csv_path = self.output_dir / f"{base_name}_processed_{timestamp}_{unique_id}.csv"
            excel_path = self.output_dir / f"{base_name}_processed_{timestamp}_{unique_id}.xlsx"
            log_path = self.output_dir / f"{base_name}_processing_log_{timestamp}_{unique_id}.json"
            
            # Export files
            df.to_csv(str(csv_path), index=False)
            output_files['csv'] = str(csv_path)
            
            df.to_excel(str(excel_path), index=False)
            output_files['excel'] = str(excel_path)
            
            # Create processing log
            end_time = datetime.now()
            metrics.processing_time_seconds = (end_time - start_time).total_seconds()
            
            log_data = {
                'timestamp': datetime.now().isoformat(),
                'processing_config': config.to_dict(),
                'metrics': metrics.to_dict(),
                'validation_summary': {
                    'total_errors': len([e for e in validation_errors if e.severity == ValidationSeverity.ERROR]),
                    'total_warnings': len([e for e in validation_errors if e.severity == ValidationSeverity.WARNING]),
                },
                'validation_errors': [
                    {
                        'row': e.row,
                        'column': e.column,
                        'severity': e.severity.value,
                        'message': e.message,
                        'value': str(e.value) if e.value is not None else None
                    }
                    for e in validation_errors
                ]
            }
            
            with open(str(log_path), 'w', encoding='utf-8') as f:
                json.dump(log_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"ETL processing completed successfully in {metrics.processing_time_seconds:.2f} seconds")
            
            return ProcessingResult(
                processed_data=df,
                metrics=metrics,
                validation_errors=validation_errors,
                preview_data=preview_data,
                output_files=output_files,
                processing_log_path=str(log_path)
            )
            
        except Exception as e:
            logger.error(f"ETL processing failed: {e}")
            raise
    
    def create_default_config(self, file_path: str) -> ProcessingConfig:
        """Create a default configuration based on file analysis"""
        try:
            preview = self.get_file_preview(file_path)
            
            # Detect potential key columns
            potential_keys = []
            for col in preview.columns:
                col_name_lower = col.name.lower()
                if any(keyword in col_name_lower for keyword in ['id', 'key', 'part', 'number', 'code']):
                    potential_keys.append(col.name)
            
            # Detect numeric columns
            numeric_columns = [col.name for col in preview.columns if col.is_numeric]
            
            # Detect date columns
            date_columns = [col.name for col in preview.columns if col.is_date]
            
            return ProcessingConfig(
                standardize_column_names=True,
                handle_missing_values=True,
                missing_value_strategy="fill_na",
                normalize_data=True,
                remove_duplicates=True,
                trim_whitespace=True,
                numeric_columns=numeric_columns,
                date_columns=date_columns,
                lookup_key_column=potential_keys[0] if potential_keys else None
            )
            
        except Exception as e:
            logger.warning(f"Could not create default config: {e}")
            return ProcessingConfig()
    
    # Helper methods for data processing
    def standardize_column_names(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize column names"""
        df = df.copy()
        new_columns = {}
        
        for col in df.columns:
            new_name = str(col).lower().strip()
            new_name = re.sub(r'[^\w\s]', '', new_name)
            new_name = re.sub(r'\s+', '_', new_name)
            new_name = re.sub(r'_+', '_', new_name)
            new_name = new_name.strip('_')
            new_columns[col] = new_name
        
        df.rename(columns=new_columns, inplace=True)
        return df
    
    def handle_missing_values(self, df: pd.DataFrame, strategy: str = "fill_na", 
                            custom_value: str = "N/A") -> Tuple[pd.DataFrame, int]:
        """Handle missing values"""
        df = df.copy()
        initial_nulls = df.isnull().sum().sum()
        
        if strategy == "drop_rows":
            df.dropna(inplace=True)
            filled_count = 0
        elif strategy == "fill_zero":
            df.fillna(0, inplace=True)
            filled_count = initial_nulls
        elif strategy == "fill_custom":
            df.fillna(custom_value, inplace=True)
            filled_count = initial_nulls
        else:  # fill_na (default)
            df.fillna("N/A", inplace=True)
            filled_count = initial_nulls
        
        return df, filled_count
    
    def normalize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize data"""
        df = df.copy()
        
        for col in df.columns:
            if df[col].dtype == 'object':
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace({
                    'nan': 'N/A',
                    'null': 'N/A',
                    'none': 'N/A',
                    '': 'N/A'
                })
        
        return df
    
    def remove_duplicates(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, int]:
        """Remove duplicate rows"""
        initial_count = len(df)
        df = df.drop_duplicates()
        duplicates_removed = initial_count - len(df)
        return df, duplicates_removed
    
    def convert_data_types(self, df: pd.DataFrame, numeric_columns: Optional[List[str]] = None,
                          date_columns: Optional[List[str]] = None) -> pd.DataFrame:
        """Convert data types"""
        df = df.copy()
        
        if numeric_columns:
            for col in numeric_columns:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
        
        if date_columns:
            for col in date_columns:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors='coerce')
        
        return df
    
    def validate_required_columns(self, df: pd.DataFrame, required_columns: List[str]) -> List[ValidationError]:
        """Validate required columns"""
        errors = []
        
        for col in required_columns:
            if col not in df.columns:
                errors.append(ValidationError(
                    row=None,
                    column=col,
                    severity=ValidationSeverity.ERROR,
                    message=f"Required column '{col}' is missing"
                ))
            else:
                null_rows = df[df[col].isnull() | (df[col] == '') | (df[col] == 'N/A')].index
                for row_idx in null_rows:
                    errors.append(ValidationError(
                        row=int(row_idx),
                        column=col,
                        severity=ValidationSeverity.ERROR,
                        message=f"Required column '{col}' has missing value",
                        value=df.loc[row_idx, col]
                    ))
        
        return errors
    
    def validate_data_types(self, df: pd.DataFrame, numeric_columns: Optional[List[str]] = None,
                          date_columns: Optional[List[str]] = None) -> List[ValidationError]:
        """Validate data types"""
        errors = []
        
        if numeric_columns:
            for col in numeric_columns:
                if col in df.columns:
                    non_numeric = pd.to_numeric(df[col], errors='coerce').isnull() & df[col].notna()
                    invalid_rows = df[non_numeric].index
                    
                    for row_idx in invalid_rows:
                        errors.append(ValidationError(
                            row=int(row_idx),
                            column=col,
                            severity=ValidationSeverity.ERROR,
                            message=f"Invalid numeric value in column '{col}'",
                            value=df.loc[row_idx, col]
                        ))
        
        if date_columns:
            for col in date_columns:
                if col in df.columns:
                    invalid_dates = pd.to_datetime(df[col], errors='coerce').isnull() & df[col].notna()
                    invalid_rows = df[invalid_dates].index
                    
                    for row_idx in invalid_rows:
                        errors.append(ValidationError(
                            row=int(row_idx),
                            column=col,
                            severity=ValidationSeverity.ERROR,
                            message=f"Invalid date value in column '{col}'",
                            value=df.loc[row_idx, col]
                        ))
        
        return errors


# Utility functions
def create_etl_processor(output_dir: str = "processed_files") -> FlowForgeETLProcessor:
    """Factory function to create ETL processor"""
    return FlowForgeETLProcessor(output_dir)


def quick_process_file(file_path: str, output_dir: str = "processed_files", 
                      config: Optional[ProcessingConfig] = None) -> ProcessingResult:
    """Quick processing function for simple use cases"""
    processor = create_etl_processor(output_dir)
    
    if config is None:
        config = processor.create_default_config(file_path)
    
    return processor.process_file(file_path, config)


def get_file_info(file_path: str) -> Dict[str, Any]:
    """Get basic file information and preview"""
    processor = create_etl_processor()
    preview = processor.get_file_preview(file_path)
    
    return {
        'file_format': processor.detect_file_format(file_path).value,
        'preview': preview.to_dict(),
        'suggested_config': processor.create_default_config(file_path).to_dict()
    }


def enhanced_lookup_merge(df: pd.DataFrame, master_df: pd.DataFrame,
                         lookup_key: str, master_key: str) -> Tuple[pd.DataFrame, int, int]:
    """Enhanced lookup with fuzzy matching and data cleaning for higher match rates"""
    # Clean and standardize keys for better matching
    df_clean = df.copy()
    master_clean = master_df.copy()

    # Standardize lookup keys
    if lookup_key in df_clean.columns:
        df_clean[lookup_key + '_clean'] = df_clean[lookup_key].astype(str).str.strip().str.upper()

    if master_key in master_clean.columns:
        master_clean[master_key + '_clean'] = master_clean[master_key].astype(str).str.strip().str.upper()

    # First pass: exact match on cleaned keys
    merged_df = df_clean.merge(
        master_clean,
        left_on=lookup_key + '_clean',
        right_on=master_key + '_clean',
        how='left',
        suffixes=('', '_master')
    )

    # Calculate match statistics
    exact_matches = merged_df[master_key].notna().sum()

    # Second pass: fuzzy matching for unmatched records
    unmatched_mask = merged_df[master_key].isna()
    fuzzy_matches = 0

    if unmatched_mask.sum() > 0:
        # Simple fuzzy matching: remove common prefixes/suffixes and partial matching
        unmatched_df = merged_df[unmatched_mask].copy()

        for idx, row in unmatched_df.iterrows():
            lookup_val = str(row[lookup_key + '_clean'])

            # Skip very short values
            if len(lookup_val) <= 3:
                continue

            # Try partial matching
            for _, master_row in master_clean.iterrows():
                master_val = str(master_row[master_key + '_clean'])

                # Check if one is contained in the other (partial match)
                if (lookup_val in master_val or master_val in lookup_val):
                    # Update the merged dataframe with fuzzy match
                    for col in master_clean.columns:
                        if col != master_key + '_clean' and not col.endswith('_clean'):
                            merged_df.loc[idx, col] = master_row[col]
                    fuzzy_matches += 1
                    break

    # Clean up temporary columns
    merged_df = merged_df.drop(columns=[lookup_key + '_clean', master_key + '_clean'], errors='ignore')

    total_matches = exact_matches + fuzzy_matches
    unmatched = len(df) - total_matches

    logger.info(f"Enhanced lookup: {exact_matches} exact + {fuzzy_matches} fuzzy = {total_matches} total matches")
    logger.info(f"Match rate improved to: {(total_matches/len(df)*100):.1f}%")

    return merged_df, total_matches, unmatched
