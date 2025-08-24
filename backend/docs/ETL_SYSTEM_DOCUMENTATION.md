# FlowForge ETL System Documentation

## Overview

The FlowForge ETL (Extract, Transform, Load) system provides a comprehensive, modular pipeline for processing files with advanced data cleaning, validation, and enrichment capabilities. Inspired by modern ETL tools, it offers both programmatic and node-based interfaces for maximum flexibility.

## Architecture

### Core Components

1. **FileExtractor** - Extract phase for file ingestion
2. **DataTransformer** - Transform phase for data cleaning and normalization
3. **DataMerger** - Lookup and merge operations with master datasets
4. **DataValidator** - Validation phase for data quality checks
5. **DataExporter** - Load phase for exporting processed data
6. **FlowForgeETLProcessor** - Main orchestrator for the complete pipeline

### Node-Based Interface

- **ETLNode** - Base class for all processing nodes
- **FileUploadNode** - File upload and extraction
- **DataCleaningNode** - Data cleaning and transformation
- **LookupNode** - Lookup/merge operations
- **ValidationNode** - Data validation
- **ExportNode** - Data export
- **ETLPipeline** - Pipeline orchestrator

## Features

### 1. File Ingestion (Extract)

**Supported Formats:**
- CSV (with automatic encoding detection)
- Excel (.xlsx, .xls) with multi-sheet support
- JSON

**Capabilities:**
- Automatic file format detection
- Multi-sheet Excel processing
- Encoding detection for CSV files
- Data preview generation
- Column metadata extraction

### 2. Data Cleaning & Normalization (Transform)

**Column Standardization:**
- Convert to lowercase
- Replace spaces with underscores
- Remove special characters
- Handle multiple underscores

**Missing Value Handling:**
- Fill with N/A (default)
- Fill with custom value
- Fill with zero
- Drop rows with missing values

**Data Normalization:**
- Trim whitespace
- Standardize common null representations
- Data type conversion (numeric, dates)
- Duplicate removal

### 3. Lookup / Merge Operations

**Master Dataset Integration:**
- Load master datasets from various formats
- Configurable key column mapping
- Multiple join types (left, right, inner, outer)
- Match statistics tracking
- Unmatched record flagging

### 4. Data Validation

**Validation Types:**
- Required column validation
- Data type validation (numeric, dates)
- Range validation (min/max values)
- Allowed values validation
- Custom validation rules

**Error Reporting:**
- Severity levels (Error, Warning, Info)
- Row-level error tracking
- Detailed error messages
- Validation summary statistics

### 5. Export (Load)

**Export Formats:**
- CSV with configurable options
- Excel with custom sheet names
- JSON with multiple orientations
- Processing logs in JSON format

**Features:**
- Configurable index inclusion
- Custom file naming
- Comprehensive processing logs
- Metadata preservation

## Usage Examples

### Basic File Processing

```python
from app.services.file_processor import quick_process_file

# Quick processing with default configuration
result = quick_process_file("input.csv", "output_directory")

print(f"Processed {result.metrics.processed_rows} rows")
print(f"Output files: {result.output_files}")
```

### Custom Configuration

```python
from app.services.file_processor import FlowForgeETLProcessor, ProcessingConfig

# Create custom configuration
config = ProcessingConfig(
    standardize_column_names=True,
    handle_missing_values=True,
    missing_value_strategy="fill_custom",
    custom_fill_value="UNKNOWN",
    remove_duplicates=True,
    numeric_columns=["price", "quantity"],
    date_columns=["created_date"],
    required_columns=["id", "name"]
)

# Process with custom config
processor = FlowForgeETLProcessor("output")
result = processor.process_file("input.xlsx", config)
```

### Lookup/Merge Operations

```python
config = ProcessingConfig(
    master_dataset_path="master_bom.xlsx",
    lookup_key_column="part_number",
    master_key_column="part_id",
    standardize_column_names=True
)

result = processor.process_file("input_data.csv", config)
print(f"Matches: {result.metrics.lookup_matches}")
print(f"Unmatched: {result.metrics.lookup_unmatched}")
```

### Node-Based Pipeline

```python
from app.services.etl_nodes import create_basic_etl_pipeline

# Create and configure pipeline
pipeline = create_basic_etl_pipeline()

pipeline.nodes["cleaning"].configure({
    "standardize_column_names": True,
    "remove_duplicates": True
})

pipeline.nodes["validation"].configure({
    "required_columns": ["id", "name"],
    "numeric_columns": ["price"]
})

# Execute pipeline
results = pipeline.execute_pipeline({"upload": "input.csv"})
```

## API Endpoints

### File Preview
```
POST /api/etl/upload-preview
```
Upload file and get preview without processing.

### Process File
```
POST /api/etl/process-file
```
Process file with specified configuration.

### Quick Process
```
POST /api/etl/quick-process
```
Process file with default configuration.

### Download Results
```
GET /api/etl/download/{file_type}/{filename}
```
Download processed files.

### Processing History
```
GET /api/etl/processing-history
```
Get list of processed files.

## Configuration Options

### ProcessingConfig Parameters

| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `selected_sheet` | string | Excel sheet name | None |
| `selected_columns` | array | Columns to include | None |
| `excluded_columns` | array | Columns to exclude | None |
| `standardize_column_names` | boolean | Standardize column names | true |
| `handle_missing_values` | boolean | Handle missing values | true |
| `missing_value_strategy` | string | Strategy for missing values | "fill_na" |
| `custom_fill_value` | string | Custom fill value | "N/A" |
| `normalize_data` | boolean | Normalize data | true |
| `remove_duplicates` | boolean | Remove duplicates | true |
| `master_dataset_path` | string | Path to master dataset | None |
| `lookup_key_column` | string | Lookup key column | None |
| `master_key_column` | string | Master key column | None |
| `required_columns` | array | Required columns | None |
| `numeric_columns` | array | Numeric columns | None |
| `date_columns` | array | Date columns | None |

## Error Handling

### Validation Errors

The system provides comprehensive error tracking with three severity levels:

- **ERROR**: Critical issues that prevent processing
- **WARNING**: Issues that should be reviewed but don't stop processing
- **INFO**: Informational messages about data transformations

### Error Structure

```python
@dataclass
class ValidationError:
    row: Optional[int]           # Row number (0-based)
    column: Optional[str]        # Column name
    severity: ValidationSeverity # Error severity
    message: str                 # Error description
    value: Optional[Any]         # Problematic value
```

## Performance Considerations

### Memory Management
- Processes data in chunks for large files
- Efficient pandas operations
- Memory-conscious data transformations

### Processing Speed
- Vectorized operations where possible
- Optimized data type conversions
- Minimal data copying

### Scalability
- Modular architecture for easy extension
- Configurable processing parameters
- Support for different file sizes

## Extension Points

### Custom Validation Rules

```python
def custom_validator(df: pd.DataFrame) -> List[ValidationError]:
    errors = []
    # Custom validation logic
    return errors

# Add to validation node
validation_node.add_custom_validator(custom_validator)
```

### Custom Transformation Functions

```python
def custom_transform(df: pd.DataFrame) -> pd.DataFrame:
    # Custom transformation logic
    return df

# Add to transformation pipeline
transformer.add_custom_transform(custom_transform)
```

### Custom Export Formats

```python
def export_custom_format(df: pd.DataFrame, output_path: str) -> str:
    # Custom export logic
    return output_path

# Register custom exporter
exporter.register_format("custom", export_custom_format)
```

## Best Practices

1. **Always validate input data** before processing
2. **Use appropriate data types** for better performance
3. **Handle missing values** explicitly based on business rules
4. **Test with sample data** before processing large files
5. **Monitor processing metrics** for performance optimization
6. **Keep processing logs** for audit trails
7. **Use lookup operations** for data enrichment when possible
8. **Validate output data** to ensure quality

## Troubleshooting

### Common Issues

1. **File encoding errors**: Use automatic encoding detection or specify encoding
2. **Memory issues with large files**: Process in chunks or increase memory
3. **Data type conversion errors**: Validate data before conversion
4. **Lookup key mismatches**: Ensure key columns exist and have matching data types
5. **Validation failures**: Review validation rules and data quality

### Debug Mode

Enable detailed logging for troubleshooting:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Integration with FlowForge

The ETL system is designed to integrate seamlessly with FlowForge:

1. **Visual Node Editor**: Drag-and-drop ETL nodes
2. **Configuration UI**: Visual configuration of processing parameters
3. **Progress Tracking**: Real-time processing progress
4. **Result Visualization**: Preview and download processed data
5. **Workflow Orchestration**: Combine with other FlowForge nodes

This comprehensive ETL system provides enterprise-grade file processing capabilities while maintaining flexibility and ease of use.
