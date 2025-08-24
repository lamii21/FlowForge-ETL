"""
FlowForge ETL - Simple Test Script
Test the ETL system functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import tempfile
from pathlib import Path
import json

# Import FlowForge ETL components
from app.services.file_processor import (
    FlowForgeETLProcessor, ProcessingConfig, create_etl_processor, quick_process_file
)


def test_basic_processing():
    """Test basic file processing"""
    print("=== Testing Basic ETL Processing ===")
    
    # Create sample data
    sample_data = {
        'Part Number': ['P001', 'P002', 'P003', 'P001', 'P004'],
        'Description': ['Connector A', 'Wire B', 'Terminal C', 'Connector A', 'Relay D'],
        'Quantity': [10, 20, 15, 10, 5],
        'Price': [1.50, 0.75, 2.25, 1.50, 12.00],
        'Supplier': ['Supplier 1', 'Supplier 2', 'Supplier 1', 'Supplier 1', 'Supplier 3']
    }
    
    # Create temporary CSV file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        df = pd.DataFrame(sample_data)
        df.to_csv(f.name, index=False)
        temp_file = f.name
    
    try:
        print(f"📁 Created test file: {temp_file}")
        print(f"📊 Original data: {len(sample_data['Part Number'])} rows")
        
        # Test file preview
        processor = create_etl_processor("test_output")
        preview = processor.get_file_preview(temp_file)
        
        print(f"✅ File preview generated:")
        print(f"   - Total rows: {preview.total_rows}")
        print(f"   - Columns: {[col.name for col in preview.columns]}")
        print(f"   - Sample data: {preview.sample_rows[0] if preview.sample_rows else 'None'}")
        
        # Test quick processing
        result = quick_process_file(temp_file, "test_output")
        
        print(f"✅ Processing completed!")
        print(f"   - Original rows: {result.metrics.total_rows}")
        print(f"   - Processed rows: {result.metrics.processed_rows}")
        print(f"   - Duplicates removed: {result.metrics.duplicates_removed}")
        print(f"   - Missing values filled: {result.metrics.missing_values_filled}")
        print(f"   - Processing time: {result.metrics.processing_time_seconds:.2f}s")
        print(f"   - Output files: {list(result.output_files.keys())}")
        print(f"   - Validation errors: {result.metrics.validation_errors}")
        
        # Check output files exist
        for file_type, file_path in result.output_files.items():
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                print(f"   - {file_type.upper()} file: {file_path} ({file_size} bytes)")
            else:
                print(f"   - ❌ {file_type.upper()} file not found: {file_path}")
        
        return True
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # Clean up
        if os.path.exists(temp_file):
            os.unlink(temp_file)


def test_custom_configuration():
    """Test custom configuration processing"""
    print("\n=== Testing Custom Configuration ===")
    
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
        
        print(f"📋 Custom configuration:")
        print(f"   - Standardize columns: {config.standardize_column_names}")
        print(f"   - Missing value strategy: {config.missing_value_strategy}")
        print(f"   - Numeric columns: {config.numeric_columns}")
        print(f"   - Date columns: {config.date_columns}")
        print(f"   - Required columns: {config.required_columns}")
        
        # Process with custom config
        processor = create_etl_processor("test_output")
        result = processor.process_file(temp_file, config)
        
        print(f"✅ Custom processing completed!")
        print(f"   - Final columns: {list(result.processed_data.columns)}")
        print(f"   - Data types: {dict(result.processed_data.dtypes)}")
        print(f"   - Validation errors: {result.metrics.validation_errors}")
        print(f"   - Validation warnings: {result.metrics.validation_warnings}")
        
        return True
        
    except Exception as e:
        print(f"❌ Custom configuration test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)


def test_excel_processing():
    """Test Excel file processing"""
    print("\n=== Testing Excel Processing ===")
    
    try:
        # Create sample data for Excel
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
        
        print(f"📁 Created Excel file: {excel_file}")
        
        # Test Excel file preview
        processor = create_etl_processor("test_output")
        preview = processor.get_file_preview(excel_file)
        
        print(f"✅ Excel file analysis:")
        print(f"   - Available sheets: {preview.sheets}")
        print(f"   - Default sheet columns: {[col.name for col in preview.columns]}")
        print(f"   - Total rows: {preview.total_rows}")
        
        # Process specific sheet
        config = ProcessingConfig(
            selected_sheet="Suppliers",
            standardize_column_names=True,
            required_columns=["Part_Number", "Supplier"]
        )
        
        result = processor.process_file(excel_file, config)
        
        print(f"✅ Excel processing completed!")
        print(f"   - Processed sheet: {config.selected_sheet}")
        print(f"   - Final columns: {list(result.processed_data.columns)}")
        print(f"   - Rows processed: {result.metrics.processed_rows}")
        
        return True
        
    except Exception as e:
        print(f"❌ Excel processing test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        if os.path.exists(excel_file):
            os.unlink(excel_file)


def run_all_tests():
    """Run all tests"""
    print("🚀 FlowForge ETL System - Test Suite")
    print("=" * 50)
    
    # Ensure output directory exists
    os.makedirs("test_output", exist_ok=True)
    
    tests = [
        ("Basic Processing", test_basic_processing),
        ("Custom Configuration", test_custom_configuration),
        ("Excel Processing", test_excel_processing)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n🧪 Running: {test_name}")
        try:
            if test_func():
                passed += 1
                print(f"✅ {test_name} PASSED")
            else:
                print(f"❌ {test_name} FAILED")
        except Exception as e:
            print(f"❌ {test_name} FAILED with exception: {e}")
    
    print(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! ETL system is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
