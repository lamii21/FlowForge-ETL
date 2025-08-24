"""
FlowForge ETL - Node-based ETL Pipeline
Modular nodes for FlowForge visual workflow builder
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
import pandas as pd
from abc import ABC, abstractmethod
import json

from app.services.file_processor import (
    FileExtractor, DataTransformer, DataMerger, DataValidator, DataExporter,
    ProcessingConfig, ValidationError, ProcessingMetrics
)


@dataclass
class NodeInput:
    """Input data for a node"""
    data: Any
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class NodeOutput:
    """Output data from a node"""
    data: Any
    metadata: Dict[str, Any] = None
    errors: List[str] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.errors is None:
            self.errors = []


class ETLNode(ABC):
    """Base class for all ETL nodes"""
    
    def __init__(self, node_id: str, name: str):
        self.node_id = node_id
        self.name = name
        self.config = {}
    
    @abstractmethod
    def execute(self, inputs: List[NodeInput]) -> NodeOutput:
        """Execute the node logic"""
        pass
    
    def configure(self, config: Dict[str, Any]):
        """Configure the node"""
        self.config = config
    
    def get_schema(self) -> Dict[str, Any]:
        """Get node configuration schema"""
        return {
            "node_id": self.node_id,
            "name": self.name,
            "type": self.__class__.__name__,
            "config_schema": self._get_config_schema()
        }
    
    @abstractmethod
    def _get_config_schema(self) -> Dict[str, Any]:
        """Get configuration schema for this node type"""
        pass


class FileUploadNode(ETLNode):
    """Node for file upload and initial extraction"""
    
    def __init__(self, node_id: str = "file_upload"):
        super().__init__(node_id, "File Upload")
        self.extractor = FileExtractor()
    
    def execute(self, inputs: List[NodeInput]) -> NodeOutput:
        """Execute file upload and extraction"""
        if not inputs or not inputs[0].data:
            return NodeOutput(
                data=None,
                errors=["No file path provided"]
            )
        
        file_path = inputs[0].data
        sheet_name = self.config.get("sheet_name")
        
        try:
            # Load data
            df = self.extractor.load_data(file_path, sheet_name)
            
            # Generate preview
            preview = self.extractor.generate_preview(df)
            
            return NodeOutput(
                data=df,
                metadata={
                    "file_path": file_path,
                    "sheet_name": sheet_name,
                    "preview": preview.to_dict(),
                    "total_rows": len(df),
                    "columns": list(df.columns)
                }
            )
            
        except Exception as e:
            return NodeOutput(
                data=None,
                errors=[f"File extraction failed: {str(e)}"]
            )
    
    def _get_config_schema(self) -> Dict[str, Any]:
        return {
            "sheet_name": {
                "type": "string",
                "description": "Sheet name for Excel files",
                "required": False
            }
        }


class DataCleaningNode(ETLNode):
    """Node for data cleaning and transformation"""
    
    def __init__(self, node_id: str = "data_cleaning"):
        super().__init__(node_id, "Data Cleaning")
        self.transformer = DataTransformer()
    
    def execute(self, inputs: List[NodeInput]) -> NodeOutput:
        """Execute data cleaning operations"""
        if not inputs or not isinstance(inputs[0].data, pd.DataFrame):
            return NodeOutput(
                data=None,
                errors=["No DataFrame provided"]
            )
        
        df = inputs[0].data.copy()
        metadata = inputs[0].metadata.copy() if inputs[0].metadata else {}
        
        try:
            # Apply transformations based on config
            if self.config.get("standardize_column_names", True):
                df = self.transformer.standardize_column_names(df)
            
            if self.config.get("handle_missing_values", True):
                strategy = self.config.get("missing_value_strategy", "fill_na")
                custom_value = self.config.get("custom_fill_value", "N/A")
                df, filled_count = self.transformer.handle_missing_values(df, strategy, custom_value)
                metadata["missing_values_filled"] = filled_count
            
            if self.config.get("normalize_data", True):
                df = self.transformer.normalize_data(df)
            
            if self.config.get("remove_duplicates", True):
                df, duplicates_removed = self.transformer.remove_duplicates(df)
                metadata["duplicates_removed"] = duplicates_removed
            
            # Convert data types
            numeric_columns = self.config.get("numeric_columns", [])
            date_columns = self.config.get("date_columns", [])
            if numeric_columns or date_columns:
                df = self.transformer.convert_data_types(df, numeric_columns, date_columns)
            
            metadata["processed_rows"] = len(df)
            
            return NodeOutput(
                data=df,
                metadata=metadata
            )
            
        except Exception as e:
            return NodeOutput(
                data=df,
                metadata=metadata,
                errors=[f"Data cleaning failed: {str(e)}"]
            )
    
    def _get_config_schema(self) -> Dict[str, Any]:
        return {
            "standardize_column_names": {
                "type": "boolean",
                "description": "Standardize column names",
                "default": True
            },
            "handle_missing_values": {
                "type": "boolean",
                "description": "Handle missing values",
                "default": True
            },
            "missing_value_strategy": {
                "type": "string",
                "description": "Missing value strategy",
                "enum": ["fill_na", "drop_rows", "fill_zero", "fill_custom"],
                "default": "fill_na"
            },
            "custom_fill_value": {
                "type": "string",
                "description": "Custom fill value",
                "default": "N/A"
            },
            "normalize_data": {
                "type": "boolean",
                "description": "Normalize data",
                "default": True
            },
            "remove_duplicates": {
                "type": "boolean",
                "description": "Remove duplicate rows",
                "default": True
            },
            "numeric_columns": {
                "type": "array",
                "description": "Columns to convert to numeric",
                "items": {"type": "string"}
            },
            "date_columns": {
                "type": "array",
                "description": "Columns to convert to dates",
                "items": {"type": "string"}
            }
        }


class LookupNode(ETLNode):
    """Node for lookup/merge operations"""
    
    def __init__(self, node_id: str = "lookup"):
        super().__init__(node_id, "Lookup/Merge")
        self.merger = DataMerger()
    
    def execute(self, inputs: List[NodeInput]) -> NodeOutput:
        """Execute lookup operation"""
        if len(inputs) < 2:
            return NodeOutput(
                data=None,
                errors=["Lookup node requires two inputs: data and master dataset"]
            )
        
        if not isinstance(inputs[0].data, pd.DataFrame) or not isinstance(inputs[1].data, pd.DataFrame):
            return NodeOutput(
                data=None,
                errors=["Both inputs must be DataFrames"]
            )
        
        df = inputs[0].data
        master_df = inputs[1].data
        metadata = inputs[0].metadata.copy() if inputs[0].metadata else {}
        
        lookup_key = self.config.get("lookup_key_column")
        master_key = self.config.get("master_key_column")
        merge_type = self.config.get("merge_type", "left")
        
        if not lookup_key or not master_key:
            return NodeOutput(
                data=df,
                metadata=metadata,
                errors=["Lookup and master key columns must be specified"]
            )
        
        try:
            merged_df, matches, unmatched = self.merger.perform_lookup(
                df, master_df, lookup_key, master_key, merge_type
            )
            
            metadata.update({
                "lookup_matches": matches,
                "lookup_unmatched": unmatched,
                "lookup_key": lookup_key,
                "master_key": master_key
            })
            
            return NodeOutput(
                data=merged_df,
                metadata=metadata
            )
            
        except Exception as e:
            return NodeOutput(
                data=df,
                metadata=metadata,
                errors=[f"Lookup operation failed: {str(e)}"]
            )
    
    def _get_config_schema(self) -> Dict[str, Any]:
        return {
            "lookup_key_column": {
                "type": "string",
                "description": "Column name for lookup key in input data",
                "required": True
            },
            "master_key_column": {
                "type": "string",
                "description": "Column name for lookup key in master dataset",
                "required": True
            },
            "merge_type": {
                "type": "string",
                "description": "Type of merge operation",
                "enum": ["left", "right", "inner", "outer"],
                "default": "left"
            }
        }


class ValidationNode(ETLNode):
    """Node for data validation"""

    def __init__(self, node_id: str = "validation"):
        super().__init__(node_id, "Data Validation")
        self.validator = DataValidator()

    def execute(self, inputs: List[NodeInput]) -> NodeOutput:
        """Execute data validation"""
        if not inputs or not isinstance(inputs[0].data, pd.DataFrame):
            return NodeOutput(
                data=None,
                errors=["No DataFrame provided"]
            )

        df = inputs[0].data
        metadata = inputs[0].metadata.copy() if inputs[0].metadata else {}
        validation_errors = []

        try:
            # Required columns validation
            required_columns = self.config.get("required_columns", [])
            if required_columns:
                validation_errors.extend(
                    self.validator.validate_required_columns(df, required_columns)
                )

            # Data type validation
            numeric_columns = self.config.get("numeric_columns", [])
            date_columns = self.config.get("date_columns", [])
            if numeric_columns or date_columns:
                validation_errors.extend(
                    self.validator.validate_data_types(df, numeric_columns, date_columns)
                )

            # Range validation
            range_validations = self.config.get("range_validations", {})
            if range_validations:
                validation_errors.extend(
                    self.validator.validate_ranges(df, range_validations)
                )

            # Update metadata with validation results
            error_count = len([e for e in validation_errors if e.severity.value == "error"])
            warning_count = len([e for e in validation_errors if e.severity.value == "warning"])

            metadata.update({
                "validation_errors": error_count,
                "validation_warnings": warning_count,
                "validation_details": [
                    {
                        "row": e.row,
                        "column": e.column,
                        "severity": e.severity.value,
                        "message": e.message,
                        "value": str(e.value) if e.value is not None else None
                    }
                    for e in validation_errors
                ]
            })

            # Determine if validation passed
            validation_passed = error_count == 0
            metadata["validation_passed"] = validation_passed

            node_errors = [] if validation_passed else [f"Validation failed with {error_count} errors"]

            return NodeOutput(
                data=df,
                metadata=metadata,
                errors=node_errors
            )

        except Exception as e:
            return NodeOutput(
                data=df,
                metadata=metadata,
                errors=[f"Validation failed: {str(e)}"]
            )

    def _get_config_schema(self) -> Dict[str, Any]:
        return {
            "required_columns": {
                "type": "array",
                "description": "List of required column names",
                "items": {"type": "string"}
            },
            "numeric_columns": {
                "type": "array",
                "description": "Columns that should be numeric",
                "items": {"type": "string"}
            },
            "date_columns": {
                "type": "array",
                "description": "Columns that should be dates",
                "items": {"type": "string"}
            },
            "range_validations": {
                "type": "object",
                "description": "Range validations per column",
                "additionalProperties": {
                    "type": "object",
                    "properties": {
                        "min": {"type": "number"},
                        "max": {"type": "number"},
                        "allowed_values": {
                            "type": "array",
                            "items": {"type": "string"}
                        }
                    }
                }
            }
        }


class ExportNode(ETLNode):
    """Node for data export"""

    def __init__(self, node_id: str = "export"):
        super().__init__(node_id, "Data Export")
        self.exporter = DataExporter()

    def execute(self, inputs: List[NodeInput]) -> NodeOutput:
        """Execute data export"""
        if not inputs or not isinstance(inputs[0].data, pd.DataFrame):
            return NodeOutput(
                data=None,
                errors=["No DataFrame provided"]
            )

        df = inputs[0].data
        metadata = inputs[0].metadata.copy() if inputs[0].metadata else {}

        output_format = self.config.get("format", "csv")
        output_path = self.config.get("output_path", f"output.{output_format}")
        include_index = self.config.get("include_index", False)

        try:
            if output_format == "csv":
                result_path = self.exporter.export_to_csv(df, output_path, include_index)
            elif output_format == "excel":
                sheet_name = self.config.get("sheet_name", "ProcessedData")
                result_path = self.exporter.export_to_excel(df, output_path, sheet_name, include_index)
            elif output_format == "json":
                orient = self.config.get("json_orient", "records")
                result_path = self.exporter.export_to_json(df, output_path, orient)
            else:
                return NodeOutput(
                    data=df,
                    metadata=metadata,
                    errors=[f"Unsupported export format: {output_format}"]
                )

            metadata.update({
                "export_path": result_path,
                "export_format": output_format,
                "exported_rows": len(df)
            })

            return NodeOutput(
                data=df,
                metadata=metadata
            )

        except Exception as e:
            return NodeOutput(
                data=df,
                metadata=metadata,
                errors=[f"Export failed: {str(e)}"]
            )

    def _get_config_schema(self) -> Dict[str, Any]:
        return {
            "format": {
                "type": "string",
                "description": "Export format",
                "enum": ["csv", "excel", "json"],
                "default": "csv"
            },
            "output_path": {
                "type": "string",
                "description": "Output file path",
                "required": True
            },
            "include_index": {
                "type": "boolean",
                "description": "Include DataFrame index in export",
                "default": False
            },
            "sheet_name": {
                "type": "string",
                "description": "Sheet name for Excel export",
                "default": "ProcessedData"
            },
            "json_orient": {
                "type": "string",
                "description": "JSON orientation",
                "enum": ["records", "index", "values", "split", "table"],
                "default": "records"
            }
        }


class ETLPipeline:
    """Pipeline orchestrator for ETL nodes"""

    def __init__(self):
        self.nodes = {}
        self.connections = []

    def add_node(self, node: ETLNode):
        """Add a node to the pipeline"""
        self.nodes[node.node_id] = node

    def connect_nodes(self, from_node_id: str, to_node_id: str, output_index: int = 0):
        """Connect two nodes"""
        self.connections.append({
            "from": from_node_id,
            "to": to_node_id,
            "output_index": output_index
        })

    def execute_pipeline(self, initial_inputs: Dict[str, Any]) -> Dict[str, NodeOutput]:
        """Execute the entire pipeline"""
        results = {}
        execution_order = self._get_execution_order()

        for node_id in execution_order:
            node = self.nodes[node_id]

            # Get inputs for this node
            node_inputs = []

            # Check for initial inputs
            if node_id in initial_inputs:
                node_inputs.append(NodeInput(data=initial_inputs[node_id]))

            # Check for inputs from other nodes
            for connection in self.connections:
                if connection["to"] == node_id:
                    from_node_id = connection["from"]
                    if from_node_id in results:
                        node_inputs.append(NodeInput(
                            data=results[from_node_id].data,
                            metadata=results[from_node_id].metadata
                        ))

            # Execute node
            result = node.execute(node_inputs)
            results[node_id] = result

            # Stop execution if there are errors and strict mode is enabled
            if result.errors and self._is_strict_mode():
                break

        return results

    def _get_execution_order(self) -> List[str]:
        """Get topological order for node execution"""
        # Simple implementation - in practice, you'd want proper topological sorting
        visited = set()
        order = []

        def visit(node_id):
            if node_id in visited:
                return
            visited.add(node_id)

            # Visit dependencies first
            for connection in self.connections:
                if connection["to"] == node_id:
                    visit(connection["from"])

            order.append(node_id)

        for node_id in self.nodes:
            visit(node_id)

        return order

    def _is_strict_mode(self) -> bool:
        """Check if pipeline should stop on errors"""
        return True  # Default to strict mode

    def get_pipeline_schema(self) -> Dict[str, Any]:
        """Get schema for the entire pipeline"""
        return {
            "nodes": {node_id: node.get_schema() for node_id, node in self.nodes.items()},
            "connections": self.connections
        }


# Factory functions for creating common pipelines
def create_basic_etl_pipeline() -> ETLPipeline:
    """Create a basic ETL pipeline with standard nodes"""
    pipeline = ETLPipeline()

    # Add nodes
    pipeline.add_node(FileUploadNode("upload"))
    pipeline.add_node(DataCleaningNode("cleaning"))
    pipeline.add_node(ValidationNode("validation"))
    pipeline.add_node(ExportNode("export"))

    # Connect nodes
    pipeline.connect_nodes("upload", "cleaning")
    pipeline.connect_nodes("cleaning", "validation")
    pipeline.connect_nodes("validation", "export")

    return pipeline


def create_lookup_etl_pipeline() -> ETLPipeline:
    """Create an ETL pipeline with lookup functionality"""
    pipeline = ETLPipeline()

    # Add nodes
    pipeline.add_node(FileUploadNode("upload_data"))
    pipeline.add_node(FileUploadNode("upload_master"))
    pipeline.add_node(DataCleaningNode("cleaning"))
    pipeline.add_node(LookupNode("lookup"))
    pipeline.add_node(ValidationNode("validation"))
    pipeline.add_node(ExportNode("export"))

    # Connect nodes
    pipeline.connect_nodes("upload_data", "cleaning")
    pipeline.connect_nodes("cleaning", "lookup")
    pipeline.connect_nodes("upload_master", "lookup")
    pipeline.connect_nodes("lookup", "validation")
    pipeline.connect_nodes("validation", "export")

    return pipeline
