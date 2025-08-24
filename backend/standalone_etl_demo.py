#!/usr/bin/env python3
"""
FlowForge ETL - Standalone System Demo
Complete ETL demonstration without module dependencies
"""

import os
import pandas as pd
import tempfile
import json
from pathlib import Path
from datetime import datetime
import uuid


def create_sample_manufacturing_data():
    """Create realistic manufacturing BOM data"""
    return {
        'Part_Number': [
            'YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003', 'YZ-CONN-001', 
            'YZ-RELAY-004', 'YZ-FUSE-005', 'YZ-CONN-006', 'YZ-WIRE-007',
            'YZ-TERM-008', 'YZ-SWITCH-009', '', 'YZ-INVALID'
        ],
        'Description': [
            'Automotive Connector 12-pin', 'Wire Harness 2.5mm²', 'Terminal Block 6-way',
            'Automotive Connector 12-pin', 'Relay 12V 40A', 'Fuse 15A Mini',
            'Connector Housing 8-pin', 'Wire AWG 16 Red', 'Terminal Ring 6mm',
            'Toggle Switch SPDT', 'Unknown Part', 'Invalid Part'
        ],
        'Quantity': [25, 100, 50, 25, 10, 20, 30, 200, 75, 5, 'invalid', -10],
        'Unit_Price': [12.50, 0.85, 3.25, 12.50, 8.75, 1.20, 6.80, 0.45, 0.95, 15.30, 0, 'bad_price'],
        'Supplier': [
            'Yazaki Europe', 'Sumitomo Electric', 'TE Connectivity', 'Yazaki Europe',
            'Panasonic', 'Littelfuse', 'Molex', 'Sumitomo Electric', 'TE Connectivity', 
            'C&K', '', 'Unknown Supplier'
        ],
        'Category': [
            'Connectors', 'Wiring', 'Terminals', 'Connectors', 'Relays',
            'Protection', 'Connectors', 'Wiring', 'Terminals', 'Switches',
            'Unknown', 'Invalid'
        ]
    }


def standardize_column_names(df):
    """Standardize column names"""
    new_columns = {}
    for col in df.columns:
        new_name = str(col).lower().replace(' ', '_').replace('-', '_')
        new_name = ''.join(c for c in new_name if c.isalnum() or c == '_')
        new_columns[col] = new_name
    return df.rename(columns=new_columns)


def clean_data(df):
    """Clean and normalize data"""
    # Fill missing values
    df = df.fillna('N/A')
    
    # Remove duplicates
    initial_count = len(df)
    df = df.drop_duplicates()
    duplicates_removed = initial_count - len(df)
    
    # Convert data types
    numeric_columns = ['quantity', 'unit_price']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    return df, duplicates_removed


def validate_data(df):
    """Validate data quality"""
    validation_errors = []
    
    # Check required columns
    required_columns = ['part_number', 'description']
    for col in required_columns:
        if col in df.columns:
            empty_count = df[df[col].isin(['', 'N/A'])].shape[0]
            if empty_count > 0:
                validation_errors.append(f"Column '{col}' has {empty_count} empty values")
    
    # Check numeric ranges
    if 'quantity' in df.columns:
        negative_qty = df[df['quantity'] < 0].shape[0]
        if negative_qty > 0:
            validation_errors.append(f"Found {negative_qty} negative quantities")
    
    if 'unit_price' in df.columns:
        zero_price = df[df['unit_price'] <= 0].shape[0]
        if zero_price > 0:
            validation_errors.append(f"Found {zero_price} zero or negative prices")
    
    return validation_errors


def perform_lookup_merge(df, master_df, lookup_key, master_key):
    """Perform lookup operation with master data"""
    merged_df = df.merge(master_df, left_on=lookup_key, right_on=master_key, how='left', suffixes=('', '_master'))
    
    # Calculate match statistics
    matches = merged_df[master_key].notna().sum()
    unmatched = len(df) - matches
    
    return merged_df, matches, unmatched


def export_results(df, output_dir, base_name):
    """Export processed data to multiple formats"""
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    
    output_files = {}
    
    # Export to CSV
    csv_path = os.path.join(output_dir, f"{base_name}_processed_{timestamp}_{unique_id}.csv")
    df.to_csv(csv_path, index=False)
    output_files['csv'] = csv_path
    
    # Export to Excel
    excel_path = os.path.join(output_dir, f"{base_name}_processed_{timestamp}_{unique_id}.xlsx")
    df.to_excel(excel_path, index=False, sheet_name='ProcessedData')
    output_files['excel'] = excel_path
    
    return output_files


def create_processing_log(metrics, validation_errors, output_dir, base_name):
    """Create processing log"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    
    log_data = {
        'timestamp': datetime.now().isoformat(),
        'metrics': metrics,
        'validation_errors': validation_errors,
        'processing_summary': {
            'success': len(validation_errors) == 0,
            'data_quality_score': max(0, 100 - len(validation_errors) * 10)
        }
    }
    
    log_path = os.path.join(output_dir, f"{base_name}_log_{timestamp}_{unique_id}.json")
    with open(log_path, 'w') as f:
        json.dump(log_data, f, indent=2)
    
    return log_path


def demo_basic_etl_processing():
    """Demonstrate basic ETL processing"""
    print("\n" + "="*60)
    print("🔄 DEMO: Basic ETL Processing")
    print("="*60)
    
    # Create sample data
    data = create_sample_manufacturing_data()
    df = pd.DataFrame(data)
    
    print(f"📊 Input Data: {len(df)} rows, {len(df.columns)} columns")
    print(f"   Columns: {list(df.columns)}")
    
    start_time = datetime.now()
    
    # EXTRACT: Data is already loaded
    print(f"\n📥 EXTRACT Phase: Data loaded successfully")
    
    # TRANSFORM: Clean and standardize
    print(f"🔄 TRANSFORM Phase:")
    
    # Standardize column names
    df = standardize_column_names(df)
    print(f"   ✅ Standardized column names: {list(df.columns)}")
    
    # Clean data
    df, duplicates_removed = clean_data(df)
    print(f"   ✅ Removed {duplicates_removed} duplicate rows")
    print(f"   ✅ Filled missing values and converted data types")
    
    # VALIDATE: Check data quality
    print(f"🔍 VALIDATION Phase:")
    validation_errors = validate_data(df)
    print(f"   ✅ Validation completed: {len(validation_errors)} issues found")
    
    if validation_errors:
        for error in validation_errors:
            print(f"     - {error}")
    
    # LOAD: Export results
    print(f"📤 LOAD Phase:")
    output_files = export_results(df, "demo_output", "basic_etl")
    
    # Create metrics
    end_time = datetime.now()
    processing_time = (end_time - start_time).total_seconds()
    
    metrics = {
        'total_rows': len(pd.DataFrame(data)),
        'processed_rows': len(df),
        'duplicates_removed': duplicates_removed,
        'validation_errors': len(validation_errors),
        'processing_time_seconds': processing_time
    }
    
    # Create processing log
    log_path = create_processing_log(metrics, validation_errors, "demo_output", "basic_etl")
    
    print(f"   ✅ Exported to CSV: {output_files['csv']}")
    print(f"   ✅ Exported to Excel: {output_files['excel']}")
    print(f"   ✅ Created processing log: {log_path}")
    
    print(f"\n📊 Processing Summary:")
    print(f"   - Processing time: {processing_time:.2f} seconds")
    print(f"   - Data quality: {max(0, 100 - len(validation_errors) * 10)}%")
    print(f"   - Success rate: {(len(df) / len(pd.DataFrame(data)) * 100):.1f}%")
    
    return True


def demo_lookup_operations():
    """Demonstrate lookup and merge operations"""
    print("\n" + "="*60)
    print("🔗 DEMO: Lookup & Merge Operations")
    print("="*60)
    
    # Create input data
    input_data = {
        'part_number': ['YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003', 'YZ-UNKNOWN'],
        'quantity': [25, 100, 50, 10],
        'project': ['Project A', 'Project B', 'Project A', 'Project C']
    }
    
    # Create master data
    master_data = {
        'part_id': ['YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003'],
        'standard_cost': [12.00, 0.80, 3.00],
        'approved_supplier': ['Yazaki Europe', 'Sumitomo Electric', 'TE Connectivity'],
        'quality_rating': ['A', 'A', 'B']
    }
    
    df_input = pd.DataFrame(input_data)
    df_master = pd.DataFrame(master_data)
    
    print(f"📊 Input data: {len(df_input)} rows")
    print(f"📊 Master data: {len(df_master)} reference parts")
    
    # Perform lookup
    merged_df, matches, unmatched = perform_lookup_merge(
        df_input, df_master, 'part_number', 'part_id'
    )
    
    print(f"\n🔗 Lookup Results:")
    print(f"   - Successful matches: {matches}")
    print(f"   - Unmatched records: {unmatched}")
    print(f"   - Enriched columns: {len(merged_df.columns)}")
    
    # Show sample enriched data
    print(f"\n📋 Sample Enriched Data:")
    for i, (_, row) in enumerate(merged_df.head(3).iterrows()):
        part_num = row.get('part_number', 'N/A')
        cost = row.get('standard_cost', 'N/A')
        supplier = row.get('approved_supplier', 'N/A')
        print(f"   {i+1}. {part_num} -> Cost: ${cost}, Supplier: {supplier}")
    
    # Export enriched data
    output_files = export_results(merged_df, "demo_output", "lookup_merge")
    print(f"\n📁 Exported enriched data:")
    print(f"   - CSV: {output_files['csv']}")
    print(f"   - Excel: {output_files['excel']}")
    
    return True


def demo_excel_processing():
    """Demonstrate Excel multi-sheet processing"""
    print("\n" + "="*60)
    print("📊 DEMO: Excel Multi-sheet Processing")
    print("="*60)
    
    # Create multi-sheet data
    bom_data = {
        'Part_Number': ['YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003'],
        'Description': ['Connector 12-pin', 'Wire Harness', 'Terminal Block'],
        'Quantity': [25, 100, 50]
    }
    
    supplier_data = {
        'Supplier_Name': ['Yazaki Europe', 'Sumitomo Electric', 'TE Connectivity'],
        'Country': ['Germany', 'Japan', 'Switzerland'],
        'Quality_Rating': ['A', 'A', 'B']
    }
    
    # Create Excel file
    with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
        with pd.ExcelWriter(f.name, engine='openpyxl') as writer:
            pd.DataFrame(bom_data).to_excel(writer, sheet_name='BOM_Data', index=False)
            pd.DataFrame(supplier_data).to_excel(writer, sheet_name='Suppliers', index=False)
        excel_file = f.name
    
    try:
        print(f"📁 Created Excel file: {excel_file}")
        
        # Read and analyze sheets
        excel_data = pd.ExcelFile(excel_file)
        sheets = excel_data.sheet_names
        
        print(f"📊 Excel Analysis:")
        print(f"   - Available sheets: {sheets}")
        
        for sheet in sheets:
            df = pd.read_excel(excel_file, sheet_name=sheet)
            print(f"   - Sheet '{sheet}': {len(df)} rows, {len(df.columns)} columns")
        
        # Process specific sheet
        df_suppliers = pd.read_excel(excel_file, sheet_name='Suppliers')
        df_suppliers = standardize_column_names(df_suppliers)
        
        print(f"\n🔄 Processed 'Suppliers' sheet:")
        print(f"   - Standardized columns: {list(df_suppliers.columns)}")
        print(f"   - Sample data: {df_suppliers.iloc[0].to_dict()}")
        
        # Export processed data
        output_files = export_results(df_suppliers, "demo_output", "excel_suppliers")
        print(f"\n📁 Exported processed sheet:")
        print(f"   - CSV: {output_files['csv']}")
        print(f"   - Excel: {output_files['excel']}")
        
        return True
        
    finally:
        # Fix Windows file locking issue
        try:
            if os.path.exists(excel_file):
                import time
                time.sleep(0.1)  # Brief delay to allow file handles to close
                os.unlink(excel_file)
        except PermissionError:
            # File is still locked, schedule for cleanup later
            print(f"   ⚠️  Temporary file cleanup delayed: {excel_file}")
            pass


def run_comprehensive_demo():
    """Run comprehensive ETL system demonstration"""
    print("🚀 FlowForge ETL System - Comprehensive Demonstration")
    print("="*70)
    print("Enterprise-grade ETL capabilities for manufacturing data processing")
    print("="*70)
    
    # Ensure output directory exists
    os.makedirs("demo_output", exist_ok=True)
    
    demos = [
        ("Basic ETL Processing", demo_basic_etl_processing),
        ("Lookup & Merge Operations", demo_lookup_operations),
        ("Excel Multi-sheet Processing", demo_excel_processing)
    ]
    
    passed = 0
    total = len(demos)
    
    for demo_name, demo_func in demos:
        print(f"\n🧪 Running: {demo_name}")
        try:
            if demo_func():
                passed += 1
                print(f"✅ {demo_name} COMPLETED SUCCESSFULLY")
            else:
                print(f"❌ {demo_name} FAILED")
        except Exception as e:
            print(f"❌ {demo_name} FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n" + "="*70)
    print(f"📊 DEMONSTRATION RESULTS")
    print(f"="*70)
    print(f"✅ Successful demos: {passed}/{total}")
    print(f"📈 Success rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print(f"\n🎉 ALL DEMONSTRATIONS COMPLETED SUCCESSFULLY!")
        print(f"✅ FlowForge ETL system is fully operational")
    else:
        print(f"\n⚠️  Some demonstrations had issues")
    
    # Show generated files
    print(f"\n📁 Generated Output Files:")
    if os.path.exists("demo_output"):
        for file in os.listdir("demo_output"):
            file_path = os.path.join("demo_output", file)
            if os.path.isfile(file_path):
                size = os.path.getsize(file_path)
                print(f"   - {file} ({size} bytes)")
    
    return passed == total


if __name__ == "__main__":
    print("🔧 FlowForge ETL - Standalone System Test")
    print("Testing core ETL functionality without external dependencies")
    
    success = run_comprehensive_demo()
    
    print(f"\n🏁 FlowForge ETL Demonstration Complete!")
    print(f"{'✅ FULL SUCCESS' if success else '❌ PARTIAL SUCCESS'}")
    
    exit(0 if success else 1)
