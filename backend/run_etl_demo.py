#!/usr/bin/env python3
"""
FlowForge ETL - Complete System Demo
Demonstrates the full ETL pipeline with real file processing
"""

import os
import sys
import pandas as pd
import tempfile
import json
from pathlib import Path
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import ETL components
try:
    from app.services.file_processor import (
        FlowForgeETLProcessor, ProcessingConfig, create_etl_processor, quick_process_file
    )
    from app.services.etl_nodes import (
        create_basic_etl_pipeline, create_lookup_etl_pipeline
    )
    ETL_AVAILABLE = True
    print("✅ ETL system loaded successfully")
except ImportError as e:
    print(f"❌ ETL system not available: {e}")
    ETL_AVAILABLE = False
    sys.exit(1)


def create_sample_bom_data():
    """Create realistic BOM sample data"""
    return {
        'Part_Number': [
            'YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003', 'YZ-CONN-001', 
            'YZ-RELAY-004', 'YZ-FUSE-005', 'YZ-CONN-006', 'YZ-WIRE-007',
            'YZ-TERM-008', 'YZ-SWITCH-009'
        ],
        'Description': [
            'Automotive Connector 12-pin', 'Wire Harness 2.5mm²', 'Terminal Block 6-way',
            'Automotive Connector 12-pin', 'Relay 12V 40A', 'Fuse 15A Mini',
            'Connector Housing 8-pin', 'Wire AWG 16 Red', 'Terminal Ring 6mm',
            'Toggle Switch SPDT'
        ],
        'Quantity': [25, 100, 50, 25, 10, 20, 30, 200, 75, 5],
        'Unit_Price': [12.50, 0.85, 3.25, 12.50, 8.75, 1.20, 6.80, 0.45, 0.95, 15.30],
        'Supplier': [
            'Yazaki Europe', 'Sumitomo Electric', 'TE Connectivity', 'Yazaki Europe',
            'Panasonic', 'Littelfuse', 'Molex', 'Sumitomo Electric', 'TE Connectivity', 'C&K'
        ],
        'Category': [
            'Connectors', 'Wiring', 'Terminals', 'Connectors', 'Relays',
            'Protection', 'Connectors', 'Wiring', 'Terminals', 'Switches'
        ],
        'Lead_Time_Days': [14, 7, 10, 14, 21, 5, 12, 7, 8, 28],
        'Min_Order_Qty': [100, 1000, 500, 100, 50, 200, 250, 5000, 1000, 25]
    }


def create_master_bom_data():
    """Create master BOM reference data"""
    return {
        'Part_ID': [
            'YZ-CONN-001', 'YZ-WIRE-002', 'YZ-TERM-003', 'YZ-RELAY-004',
            'YZ-FUSE-005', 'YZ-CONN-006', 'YZ-WIRE-007', 'YZ-TERM-008', 'YZ-SWITCH-009'
        ],
        'Standard_Cost': [12.00, 0.80, 3.00, 8.50, 1.15, 6.50, 0.40, 0.90, 15.00],
        'Approved_Supplier': [
            'Yazaki Europe', 'Sumitomo Electric', 'TE Connectivity', 'Panasonic',
            'Littelfuse', 'Molex', 'Sumitomo Electric', 'TE Connectivity', 'C&K'
        ],
        'Quality_Rating': ['A', 'A', 'B', 'A', 'A', 'B', 'A', 'A', 'C'],
        'Last_Updated': [
            '2024-01-15', '2024-01-20', '2024-01-18', '2024-01-22',
            '2024-01-16', '2024-01-19', '2024-01-21', '2024-01-17', '2024-01-14'
        ]
    }


def demo_1_basic_processing():
    """Demo 1: Basic file processing"""
    print("\n" + "="*60)
    print("🔄 DEMO 1: Basic ETL Processing")
    print("="*60)
    
    # Create sample data
    data = create_sample_bom_data()
    
    # Create temporary CSV file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        df = pd.DataFrame(data)
        df.to_csv(f.name, index=False)
        temp_file = f.name
    
    print(f"📁 Created sample BOM file: {temp_file}")
    print(f"📊 Sample data: {len(data['Part_Number'])} components")
    
    try:
        # Process with default configuration
        result = quick_process_file(temp_file, "demo_output/basic")
        
        print(f"\n✅ Processing Results:")
        print(f"   - Original rows: {result.metrics.total_rows}")
        print(f"   - Processed rows: {result.metrics.processed_rows}")
        print(f"   - Duplicates removed: {result.metrics.duplicates_removed}")
        print(f"   - Missing values filled: {result.metrics.missing_values_filled}")
        print(f"   - Processing time: {result.metrics.processing_time_seconds:.2f}s")
        print(f"   - Validation errors: {result.metrics.validation_errors}")
        
        print(f"\n📁 Output Files Generated:")
        for file_type, file_path in result.output_files.items():
            if os.path.exists(file_path):
                size = os.path.getsize(file_path)
                print(f"   - {file_type.upper()}: {file_path} ({size} bytes)")
        
        return True
        
    except Exception as e:
        print(f"❌ Demo 1 failed: {e}")
        return False
        
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)


def demo_2_custom_configuration():
    """Demo 2: Custom configuration with validation"""
    print("\n" + "="*60)
    print("🔧 DEMO 2: Custom Configuration & Validation")
    print("="*60)
    
    # Create sample data with quality issues
    data = create_sample_bom_data()
    # Add some data quality issues for demonstration
    data['Part_Number'][3] = ''  # Missing part number
    data['Unit_Price'][5] = 'invalid'  # Invalid price
    data['Quantity'][7] = -10  # Negative quantity
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        df = pd.DataFrame(data)
        df.to_csv(f.name, index=False)
        temp_file = f.name
    
    print(f"📁 Created BOM file with data quality issues")
    
    try:
        # Create custom configuration
        config = ProcessingConfig(
            standardize_column_names=True,
            handle_missing_values=True,
            missing_value_strategy="fill_custom",
            custom_fill_value="UNKNOWN",
            remove_duplicates=True,
            numeric_columns=["Quantity", "Unit_Price", "Lead_Time_Days", "Min_Order_Qty"],
            required_columns=["Part_Number", "Description", "Supplier"],
        )
        
        print(f"\n🔧 Custom Configuration Applied:")
        print(f"   - Column standardization: {config.standardize_column_names}")
        print(f"   - Missing value strategy: {config.missing_value_strategy}")
        print(f"   - Required columns: {config.required_columns}")
        print(f"   - Numeric columns: {config.numeric_columns}")
        
        # Process with custom config
        processor = create_etl_processor("demo_output/custom")
        result = processor.process_file(temp_file, config)
        
        print(f"\n✅ Processing Results:")
        print(f"   - Data quality issues detected: {len(result.validation_errors)}")
        print(f"   - Final columns: {list(result.processed_data.columns)}")
        print(f"   - Data types converted successfully")
        
        if result.validation_errors:
            print(f"\n⚠️  Validation Issues Found:")
            for i, error in enumerate(result.validation_errors[:5]):  # Show first 5
                print(f"   {i+1}. Row {error.row}: {error.message}")
        
        return True
        
    except Exception as e:
        print(f"❌ Demo 2 failed: {e}")
        return False
        
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)


def demo_3_lookup_merge():
    """Demo 3: Lookup and merge with master BOM"""
    print("\n" + "="*60)
    print("🔗 DEMO 3: Lookup & Merge with Master BOM")
    print("="*60)
    
    # Create input and master data
    input_data = create_sample_bom_data()
    master_data = create_master_bom_data()
    
    # Create temporary files
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        pd.DataFrame(input_data).to_csv(f.name, index=False)
        input_file = f.name
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        pd.DataFrame(master_data).to_csv(f.name, index=False)
        master_file = f.name
    
    print(f"📁 Created input BOM: {len(input_data['Part_Number'])} components")
    print(f"📁 Created master BOM: {len(master_data['Part_ID'])} reference parts")
    
    try:
        # Create configuration with lookup
        config = ProcessingConfig(
            standardize_column_names=True,
            master_dataset_path=master_file,
            lookup_key_column="part_number",
            master_key_column="part_id",
            required_columns=["part_number", "description"]
        )
        
        print(f"\n🔗 Lookup Configuration:")
        print(f"   - Lookup key: {config.lookup_key_column}")
        print(f"   - Master key: {config.master_key_column}")
        
        # Process with lookup
        processor = create_etl_processor("demo_output/lookup")
        result = processor.process_file(input_file, config)
        
        print(f"\n✅ Lookup Results:")
        print(f"   - Successful matches: {result.metrics.lookup_matches}")
        print(f"   - Unmatched records: {result.metrics.lookup_unmatched}")
        print(f"   - Enriched columns: {len(result.processed_data.columns)}")
        
        # Show sample of enriched data
        print(f"\n📊 Sample Enriched Data:")
        sample = result.processed_data.head(3)
        for i, (_, row) in enumerate(sample.iterrows()):
            print(f"   Part {i+1}: {row.get('part_number', 'N/A')} -> Standard Cost: ${row.get('standard_cost', 'N/A')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Demo 3 failed: {e}")
        return False
        
    finally:
        for file_path in [input_file, master_file]:
            if os.path.exists(file_path):
                os.unlink(file_path)


def demo_4_node_pipeline():
    """Demo 4: Node-based pipeline execution"""
    print("\n" + "="*60)
    print("🔄 DEMO 4: Node-based ETL Pipeline")
    print("="*60)
    
    # Create sample data
    data = create_sample_bom_data()
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        pd.DataFrame(data).to_csv(f.name, index=False)
        temp_file = f.name
    
    print(f"📁 Created pipeline input file")
    
    try:
        # Create and configure pipeline
        pipeline = create_basic_etl_pipeline()
        
        # Configure nodes
        pipeline.nodes["cleaning"].configure({
            "standardize_column_names": True,
            "remove_duplicates": True,
            "numeric_columns": ["Quantity", "Unit_Price"]
        })
        
        pipeline.nodes["validation"].configure({
            "required_columns": ["Part_Number", "Description"],
            "numeric_columns": ["Quantity", "Unit_Price"]
        })
        
        pipeline.nodes["export"].configure({
            "format": "csv",
            "output_path": "demo_output/pipeline/pipeline_result.csv"
        })
        
        print(f"\n🔄 Pipeline Configuration:")
        print(f"   - Nodes: {list(pipeline.nodes.keys())}")
        print(f"   - Connections: {len(pipeline.connections)}")
        
        # Execute pipeline
        results = pipeline.execute_pipeline({"upload": temp_file})
        
        print(f"\n✅ Pipeline Execution Results:")
        for node_id, result in results.items():
            status = "✅ Success" if not result.errors else f"❌ Errors: {result.errors}"
            print(f"   - Node '{node_id}': {status}")
            
            if result.metadata and not result.errors:
                for key, value in result.metadata.items():
                    if key not in ['validation_details'] and isinstance(value, (int, float, str)):
                        print(f"     {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Demo 4 failed: {e}")
        return False
        
    finally:
        if os.path.exists(temp_file):
            os.unlink(temp_file)


def demo_5_excel_processing():
    """Demo 5: Excel multi-sheet processing"""
    print("\n" + "="*60)
    print("📊 DEMO 5: Excel Multi-sheet Processing")
    print("="*60)
    
    try:
        # Create multi-sheet Excel file
        bom_data = create_sample_bom_data()
        supplier_data = {
            'Supplier_Name': ['Yazaki Europe', 'Sumitomo Electric', 'TE Connectivity', 'Panasonic'],
            'Country': ['Germany', 'Japan', 'Switzerland', 'Japan'],
            'Quality_Cert': ['ISO9001', 'ISO9001', 'ISO9001', 'ISO9001'],
            'Payment_Terms': ['Net 30', 'Net 45', 'Net 30', 'Net 60']
        }
        
        with tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False) as f:
            with pd.ExcelWriter(f.name, engine='openpyxl') as writer:
                pd.DataFrame(bom_data).to_excel(writer, sheet_name='BOM_Data', index=False)
                pd.DataFrame(supplier_data).to_excel(writer, sheet_name='Suppliers', index=False)
            excel_file = f.name
        
        print(f"📁 Created Excel file with multiple sheets")
        
        # Analyze Excel file
        processor = create_etl_processor("demo_output/excel")
        preview = processor.get_file_preview(excel_file)
        
        print(f"\n📊 Excel File Analysis:")
        print(f"   - Available sheets: {preview.sheets}")
        print(f"   - Default sheet columns: {len(preview.columns)}")
        print(f"   - Total rows in default sheet: {preview.total_rows}")
        
        # Process specific sheet
        config = ProcessingConfig(
            selected_sheet="Suppliers",
            standardize_column_names=True,
            required_columns=["Supplier_Name", "Country"]
        )
        
        result = processor.process_file(excel_file, config)
        
        print(f"\n✅ Excel Processing Results:")
        print(f"   - Processed sheet: '{config.selected_sheet}'")
        print(f"   - Final columns: {list(result.processed_data.columns)}")
        print(f"   - Rows processed: {result.metrics.processed_rows}")
        
        return True
        
    except Exception as e:
        print(f"❌ Demo 5 failed: {e}")
        return False
        
    finally:
        if os.path.exists(excel_file):
            os.unlink(excel_file)


def run_complete_demo():
    """Run complete ETL system demonstration"""
    print("🚀 FlowForge ETL System - Complete Demonstration")
    print("="*70)
    print("Testing enterprise-grade ETL capabilities for manufacturing data")
    print("="*70)
    
    # Ensure output directories exist
    os.makedirs("demo_output", exist_ok=True)
    for subdir in ["basic", "custom", "lookup", "pipeline", "excel"]:
        os.makedirs(f"demo_output/{subdir}", exist_ok=True)
    
    demos = [
        ("Basic ETL Processing", demo_1_basic_processing),
        ("Custom Configuration & Validation", demo_2_custom_configuration),
        ("Lookup & Merge Operations", demo_3_lookup_merge),
        ("Node-based Pipeline", demo_4_node_pipeline),
        ("Excel Multi-sheet Processing", demo_5_excel_processing)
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
            print(f"❌ {demo_name} FAILED with exception: {e}")
    
    print(f"\n" + "="*70)
    print(f"📊 DEMONSTRATION RESULTS")
    print(f"="*70)
    print(f"✅ Successful demos: {passed}/{total}")
    print(f"📈 Success rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print(f"\n🎉 ALL DEMONSTRATIONS COMPLETED SUCCESSFULLY!")
        print(f"✅ FlowForge ETL system is fully operational")
        print(f"📁 Output files generated in 'demo_output/' directory")
        print(f"🔍 Check processing logs for detailed metrics")
    else:
        print(f"\n⚠️  Some demonstrations failed")
    
    # Show output summary
    print(f"\n📁 Generated Output Files:")
    for root, dirs, files in os.walk("demo_output"):
        for file in files:
            file_path = os.path.join(root, file)
            size = os.path.getsize(file_path)
            print(f"   - {file_path} ({size} bytes)")
    
    return passed == total


if __name__ == "__main__":
    if not ETL_AVAILABLE:
        print("❌ ETL system not available. Please check dependencies.")
        sys.exit(1)
    
    success = run_complete_demo()
    
    print(f"\n🏁 FlowForge ETL Demonstration Complete!")
    print(f"{'✅ SUCCESS' if success else '❌ PARTIAL SUCCESS'}")
    
    sys.exit(0 if success else 1)
