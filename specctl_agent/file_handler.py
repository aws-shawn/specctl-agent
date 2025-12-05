"""
File I/O handler for reading and writing container orchestration specifications.

This module provides functionality for reading YAML files, writing JSON/YAML/Terraform
files, and managing directory structures for transformation outputs.
"""

import json
import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

import yaml

logger = logging.getLogger(__name__)


class FileHandler:
    """Handler for file I/O operations in container orchestration transformations."""

    def __init__(self):
        """Initialize the FileHandler."""
        pass

    def read_yaml_file(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Read YAML file and return list of documents.
        
        Supports multi-document YAML files using yaml.safe_load_all().
        
        Args:
            file_path: Path to YAML file
            
        Returns:
            List of parsed YAML documents as dictionaries
            
        Raises:
            FileNotFoundError: If file does not exist
            PermissionError: If file is not readable
            yaml.YAMLError: If YAML parsing fails
        """
        # Validate file path
        if not self.validate_file_path(file_path):
            raise FileNotFoundError(f"File not found or not readable: {file_path}")
        
        logger.info(f"Reading YAML file: {file_path}")
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                # Use safe_load_all to handle multi-document YAML files
                documents = list(yaml.safe_load_all(f))
                
                # Filter out None documents (empty documents in YAML)
                documents = [doc for doc in documents if doc is not None]
                
                logger.debug(f"Successfully parsed {len(documents)} document(s) from {file_path}")
                return documents
                
        except yaml.YAMLError as e:
            logger.error(f"YAML parsing error in file {file_path}: {e}")
            raise
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            raise

    def read_yaml_directory(self, dir_path: str) -> List[Dict[str, Any]]:
        """
        Read all YAML files in directory and return list of documents.
        
        Traverses the directory and reads all files with .yaml or .yml extensions.
        
        Args:
            dir_path: Path to directory containing YAML files
            
        Returns:
            List of parsed YAML documents from all files
            
        Raises:
            NotADirectoryError: If path is not a directory
            PermissionError: If directory is not readable
        """
        # Validate directory path
        if not self.validate_directory(dir_path):
            raise NotADirectoryError(f"Directory not found or not readable: {dir_path}")
        
        logger.info(f"Reading YAML files from directory: {dir_path}")
        
        all_documents = []
        yaml_extensions = {'.yaml', '.yml'}
        
        # Walk through directory
        for root, dirs, files in os.walk(dir_path):
            for file in files:
                # Check if file has YAML extension
                if Path(file).suffix.lower() in yaml_extensions:
                    file_path = os.path.join(root, file)
                    
                    try:
                        documents = self.read_yaml_file(file_path)
                        all_documents.extend(documents)
                        logger.debug(f"Read {len(documents)} document(s) from {file_path}")
                    except Exception as e:
                        # Log error but continue processing other files
                        logger.error(f"Failed to read {file_path}: {e}")
                        continue
        
        logger.info(f"Successfully read {len(all_documents)} total document(s) from {dir_path}")
        return all_documents

    def write_json_file(self, file_path: str, data: Dict[str, Any]) -> None:
        """
        Write JSON file with proper formatting.
        
        Args:
            file_path: Path to output JSON file
            data: Dictionary to write as JSON
            
        Raises:
            PermissionError: If file cannot be written
            OSError: If directory creation fails
        """
        logger.info(f"Writing JSON file: {file_path}")
        
        try:
            # Ensure parent directory exists
            parent_dir = os.path.dirname(file_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            
            # Write JSON with proper formatting
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write('\n')  # Add trailing newline
            
            logger.debug(f"Successfully wrote JSON file: {file_path}")
            
        except Exception as e:
            logger.error(f"Error writing JSON file {file_path}: {e}")
            raise

    def write_yaml_file(self, file_path: str, data: Dict[str, Any]) -> None:
        """
        Write YAML file with proper formatting.
        
        Args:
            file_path: Path to output YAML file
            data: Dictionary to write as YAML
            
        Raises:
            PermissionError: If file cannot be written
            OSError: If directory creation fails
        """
        logger.info(f"Writing YAML file: {file_path}")
        
        try:
            # Ensure parent directory exists
            parent_dir = os.path.dirname(file_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            
            # Write YAML with proper formatting
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.safe_dump(
                    data,
                    f,
                    default_flow_style=False,
                    sort_keys=False,
                    allow_unicode=True,
                    explicit_start=True
                )
            
            logger.debug(f"Successfully wrote YAML file: {file_path}")
            
        except Exception as e:
            logger.error(f"Error writing YAML file {file_path}: {e}")
            raise

    def write_terraform_file(self, file_path: str, content: str) -> None:
        """
        Write Terraform tfvars file.
        
        Args:
            file_path: Path to output tfvars file
            content: Terraform configuration content as string
            
        Raises:
            PermissionError: If file cannot be written
            OSError: If directory creation fails
        """
        logger.info(f"Writing Terraform file: {file_path}")
        
        try:
            # Ensure parent directory exists
            parent_dir = os.path.dirname(file_path)
            if parent_dir:
                os.makedirs(parent_dir, exist_ok=True)
            
            # Write Terraform content
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
                if not content.endswith('\n'):
                    f.write('\n')  # Add trailing newline if not present
            
            logger.debug(f"Successfully wrote Terraform file: {file_path}")
            
        except Exception as e:
            logger.error(f"Error writing Terraform file {file_path}: {e}")
            raise

    def create_directory_structure(
        self,
        base_dir: str,
        namespaces: List[str],
        services: List[Dict[str, str]]
    ) -> None:
        """
        Create organized directory structure for transformation output.
        
        Creates namespace folders and service subdirectories within namespaces.
        Directory structure:
        - base_dir/
          - namespaces/
          - namespace1/
            - service1/
            - service2/
          - namespace2/
            - service3/
        
        Args:
            base_dir: Base output directory path
            namespaces: List of namespace names
            services: List of service dictionaries with 'name' and 'namespace' keys
            
        Raises:
            OSError: If directory creation fails
            PermissionError: If insufficient permissions
        """
        logger.info(f"Creating directory structure in: {base_dir}")
        
        try:
            # Create base directory
            os.makedirs(base_dir, exist_ok=True)
            logger.debug(f"Created base directory: {base_dir}")
            
            # Create namespaces directory for shared resources
            namespaces_dir = os.path.join(base_dir, "namespaces")
            os.makedirs(namespaces_dir, exist_ok=True)
            logger.debug(f"Created namespaces directory: {namespaces_dir}")
            
            # Create namespace directories
            for namespace in namespaces:
                namespace_dir = os.path.join(base_dir, namespace)
                os.makedirs(namespace_dir, exist_ok=True)
                logger.debug(f"Created namespace directory: {namespace_dir}")
            
            # Create service subdirectories within namespaces
            for service in services:
                service_name = service.get('name', '')
                service_namespace = service.get('namespace', 'default')
                
                if not service_name:
                    logger.warning("Service with empty name encountered, skipping directory creation")
                    continue
                
                service_dir = os.path.join(base_dir, service_namespace, service_name)
                os.makedirs(service_dir, exist_ok=True)
                logger.debug(f"Created service directory: {service_dir}")
            
            logger.info(
                f"Successfully created directory structure with {len(namespaces)} namespace(s) "
                f"and {len(services)} service(s)"
            )
            
        except Exception as e:
            logger.error(f"Error creating directory structure in {base_dir}: {e}")
            raise

    def validate_file_path(self, path: str) -> bool:
        """
        Validate that file path exists and is readable.
        
        Args:
            path: File path to validate
            
        Returns:
            True if file exists and is readable, False otherwise
        """
        if not path:
            logger.warning("Empty file path provided")
            return False
        
        if not os.path.exists(path):
            logger.warning(f"File does not exist: {path}")
            return False
        
        if not os.path.isfile(path):
            logger.warning(f"Path is not a file: {path}")
            return False
        
        if not os.access(path, os.R_OK):
            logger.warning(f"File is not readable: {path}")
            return False
        
        return True

    def validate_directory(self, path: str) -> bool:
        """
        Validate that directory path exists and is readable.
        
        Args:
            path: Directory path to validate
            
        Returns:
            True if directory exists and is readable, False otherwise
        """
        if not path:
            logger.warning("Empty directory path provided")
            return False
        
        if not os.path.exists(path):
            logger.warning(f"Directory does not exist: {path}")
            return False
        
        if not os.path.isdir(path):
            logger.warning(f"Path is not a directory: {path}")
            return False
        
        if not os.access(path, os.R_OK):
            logger.warning(f"Directory is not readable: {path}")
            return False
        
        return True
