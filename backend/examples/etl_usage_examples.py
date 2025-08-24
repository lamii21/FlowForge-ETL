"""
FlowForge ETL - Usage Examples
Comprehensive examples demonstrating the ETL pipeline capabilities
"""

import pandas as pd
import tempfile
import os
from pathlib import Path
import json

# Import FlowForge ETL components
from app.services.file_processor import (
    FlowForgeETLProcessor, ProcessingConfig, create_etl_processor, quick_process_file
)
from app.services.etl_nodes import (
    FileUploadNode, DataCleaningNode, LookupNode, ValidationNode, ExportNode,
    ETLPipeline, create_basic_etl_pipeline, create_lookup_etl_pipeline
)


def example_1_basic_file_processing():
    """Example 1: Basic file processing with default configuration"""
    print("=== Example 1: Basic File Processing ===")
    
    # Create sample data
    sample_data = {
        'Part Number': ['P001', 'P002', 'P003', 'P001', 'P004', ''],
        'Description': ['Connector A', 'Wire B', 'Terminal C', 'Connector A', 'Relay D', 'Unknown'],
        'Quantity': [10, 20, 15, 10, 5, 'invalid'],
        'Price': [1.50, 0.75, 2.25, 1.50, 12.00, 0],
        'Supplier': ['Supplier 1', 'Supplier 2', 'Supplier 1', 'Supplier 1', 'Supplier 3', '']
    }
    
    # Create temporary CSV file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        df = pd.DataFrame(sample_data)
        df.to_csv(f.name, index=False)
        temp_file = f.name
    
    try:
        # Process with default configuration
        result = quick_process_file(temp_file, "output/example1")
        
        print(f"✅ Processing completed!")
        print(f"   Original rows: {result.metrics.total_rows}")
        print(f"   Processed rows: {result.metrics.processed_rows}")
        print(f"   Duplicates removed: {result.metrics.duplicates_removed}")
        print(f"   Missing values filled: {result.metrics.missing_values_filled}")
        print(f"   Processing time: {result.metrics.processing_time_seconds:.2f}s")
        print(f"   Output files: {list(result.output_files.keys())}")
        
        if result.validation_errors:
            print(f"   Validation issues: {len(result.validation_errors)}")
            for error in result.validation_errors[:3]:  # Show first 3
                print(f"     - {error.severity.value}: {error.message}")
        
    finally:
        os.unlink(temp_file)


def example_2_custom_configuration():
    """Example 2: Custom processing configuration"""
    print("\n=== Example 2: Custom Configuration ===")
    
    # Create sample data with specific requirements
    sample_data = {
        'PART_ID': ['P001', 'P002', 'P003', 'P004'],
        'Part Name': ['Connector A', 'Wire B', 'Terminal C', 'Relay D'],
        'QTY': [10, 20, 15, 5],
        'Unit Price': [1.50, 0.75, 2.25, 12.00],
        'Date Added': ['2024-01-15', '2024-01-16', '2024-01-17', '2024-01-18'],
        'Category': ['Electrical', 'Wire', 'Terminal', 'Control']
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        df = pd.DataFrame(sample_data)
        df.to_csv(f.name, index=False)
        temp_file = f.name
    
    try:
        # Create custom configuration
        config = ProcessingConfig(
            standardize_column_names=True,
            handle_missing_values=True,
            missing_value_strategy="fill_custom",
            custom_fill_value="UNKNOWN",
            remove_duplicates=True,
            numeric_columns=["QTY", "Unit Price"],
            date_columns=["Date Added"],
            required_columns=["PART_ID", "Part Name"],
        )
        
        # Process with custom config
        processor = create_etl_processor("output/example2")
        result = processor.process_file(temp_file, config)
        
        print(f"✅ Custom processing completed!")
        print(f"   Configuration applied: standardized columns, custom fill values")
        print(f"   Numeric columns converted: {config.numeric_columns}")
        print(f"   Date columns converted: {config.date_columns}")
        print(f"   Required columns validated: {config.required_columns}")
        print(f"   Final columns: {list(result.processed_data.columns)}")
        
    finally:
        os.unlink(temp_file)


def example_3_lookup_merge():
    """Example 3: Lookup/merge with master dataset"""
    print("\n=== Example 3: Lookup/Merge Operations ===")
    
    # Create input data
    input_data = {
        'part_number': ['P001', 'P002', 'P003', 'P999'],
        'quantity': [10, 20, 15, 5],
        'project': ['Project A', 'Project B', 'Project A', 'Project C']
    }
    
    # Create master dataset
    master_data = {
        'part_id': ['P001', 'P002', 'P003'],
        'description': ['Connector A', 'Wire B', 'Terminal C'],
        'unit_price': [1.50, 0.75, 2.25],
        'supplier': ['Supplier 1', 'Supplier 2', 'Supplier 1']
    }
    
    # Create temporary files
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        pd.DataFrame(input_data).to_csv(f.name, index=False)
        input_file = f.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        pd.DataFrame(master_data).to_csv(f.name, index=False)
        master_file = f.name
    
    try:
        # Create configuration with lookup
        config = ProcessingConfig(
            standardize_column_names=True,
            master_dataset_path=master_file,
            lookup_key_column="part_number",
            master_key_column="part_id",
            required_columns=["part_number", "quantity"]
        )
        
        # Process with lookup
        processor = create_etl_processor("output/example3")
        result = processor.process_file(input_file, config)
        
        print(f"✅ Lookup processing completed!")
        print(f"   Lookup matches: {result.metrics.lookup_matches}")
        print(f"   Unmatched records: {result.metrics.lookup_unmatched}")
        print(f"   Final columns: {list(result.processed_data.columns)}")
        
        # Show sample of merged data
        print(f"   Sample merged data:")
        sample_data = result.processed_data.head(2).to_dict('records')
        for i, row in enumerate(sample_data):
            print(f"     Row {i+1}: {row}")
        
    finally:
        os.unlink(input_file)
        os.unlink(master_file)


def example_4_node_based_pipeline():
    """Example 4: Node-based pipeline execution"""
    print("\n=== Example 4: Node-based Pipeline ===")
    
    # Create sample data
    sample_data = {
        'Product_ID': ['A001', 'A002', 'A003', 'A001'],
        'Product Name': ['Widget A', 'Widget B', 'Widget C', 'Widget A'],
        'Price': [10.50, 15.75, 8.25, 10.50],
        'Stock': [100, 50, 75, 100]
    }
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        pd.DataFrame(sample_data).to_csv(f.name, index=False)
        temp_file = f.name
    
    try:
        # Create pipeline
        pipeline = create_basic_etl_pipeline()
        
        # Configure nodes
        pipeline.nodes["cleaning"].configure({
            "standardize_column_names": True,
            "remove_duplicates": True,
            "numeric_columns": ["Price", "Stock"]
        })
        
        pipeline.nodes["validation"].configure({
            "required_columns": ["Product_ID", "Product Name"],
            "numeric_columns": ["Price", "Stock"],
            "range_validations": {
                "Price": {"min": 0, "max": 1000},
                "Stock": {"min": 0}
            }
        })
        
        pipeline.nodes["export"].configure({
            "format": "csv",
            "output_path": "output/example4/pipeline_output.csv"
        })
        
        # Execute pipeline
        results = pipeline.execute_pipeline({"upload": temp_file})
        
        print(f"✅ Pipeline execution completed!")
        for node_id, result in results.items():
            print(f"   Node '{node_id}':")
            if result.errors:
                print(f"     ❌ Errors: {result.errors}")
            else:
                print(f"     ✅ Success")
                if result.metadata:
                    for key, value in result.metadata.items():
                        if key not in ['validation_details']:  # Skip verbose details
                            print(f"       {key}: {value}")
        
    finally:
        os.unlink(temp_file)


def example_5_excel_multi_sheet():
    """Example 5: Excel file with multiple sheets"""
    print("\n=== Example 5: Excel Multi-sheet Processing ===")
    
    # Create sample data for multiple sheets
    sheet1_data = {
        'Part_Number': ['P001', 'P002', 'P003'],
        'Description': ['Connector', 'Wire', 'Terminal'],
        'Price': [1.50, 0.75, 2.25]
    }
    
    sheet2_data = {
        'Part_Number': ['P001', 'P002', 'P003'],
        'Supplier': ['Supplier A', 'Supplier B', 'Supplier A'],
        'Lead_Time': [5, 3, 7]
    }
    
    # Create temporary Excel file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        with pd.ExcelWriter(f.name, engine='openpyxl') as writer:
            pd.DataFrame(sheet1_data).to_excel(writer, sheet_name='Parts', index=False)
            pd.DataFrame(sheet2_data).to_excel(writer, sheet_name='Suppliers', index=False)
        excel_file = f.name
    
    try:
        # Get file preview to see available sheets
        processor = create_etl_processor("output/example5")
        preview = processor.get_file_preview(excel_file)
        
        print(f"✅ Excel file analysis:")
        print(f"   Available sheets: {preview.sheets}")
        print(f"   Default sheet data preview:")
        print(f"     Columns: {[col.name for col in preview.columns]}")
        print(f"     Total rows: {preview.total_rows}")
        
        # Process specific sheet
        config = ProcessingConfig(
            selected_sheet="Suppliers",
            standardize_column_names=True,
            required_columns=["Part_Number", "Supplier"]
        )
        
        result = processor.process_file(excel_file, config)
        
        print(f"   Processed 'Suppliers' sheet:")
        print(f"     Final columns: {list(result.processed_data.columns)}")
        print(f"     Rows processed: {result.metrics.processed_rows}")
        
    finally:
        os.unlink(excel_file)


def run_all_examples():
    """Run all examples"""
    print("🚀 FlowForge ETL - Comprehensive Examples")
    print("=" * 50)
    
    # Ensure output directories exist
    os.makedirs("output", exist_ok=True)
    for i in range(1, 6):
        os.makedirs(f"output/example{i}", exist_ok=True)
    
    try:
        example_1_basic_file_processing()
        example_2_custom_configuration()
        example_3_lookup_merge()
        example_4_node_based_pipeline()
        example_5_excel_multi_sheet()
        
        print("\n🎉 All examples completed successfully!")
        print("\nOutput files have been generated in the 'output/' directory.")
        print("Check the processing logs for detailed information about each operation.")
        
    except Exception as e:
        print(f"\n❌ Example execution failed: {e}")
        raise


if __name__ == "__main__":
    run_all_examples()
