"""
Validation utilities for input specifications and configurations.

This module provides validation functions for file paths, directories,
and transformation parameters.
"""

import os
import logging
from typing import List, Dict, Any, Optional, Tuple
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

logger = logging.getLogger(__name__)

# Valid transformation modes
VALID_MODES = ["k2e", "e2k", "d2k"]


def validate_transformation_mode(mode: str) -> bool:
    """
    Validate that the transformation mode is valid.
    
    Args:
        mode: Transformation mode to validate (k2e, e2k, d2k)
        
    Returns:
        True if mode is valid, False otherwise
    """
    if not mode:
        logger.error("Empty transformation mode provided")
        return False
    
    if mode not in VALID_MODES:
        logger.error(
            f"Invalid transformation mode: {mode}. "
            f"Valid modes are: {', '.join(VALID_MODES)}"
        )
        return False
    
    logger.debug(f"Transformation mode '{mode}' is valid")
    return True


def validate_file_path(path: str) -> bool:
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
    
    logger.debug(f"File path '{path}' is valid")
    return True


def validate_directory(path: str) -> bool:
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
    
    logger.debug(f"Directory path '{path}' is valid")
    return True


def validate_aws_credentials() -> bool:
    """
    Validate that AWS credentials are available.
    
    Checks for AWS credentials in environment variables or boto3 session.
    
    Returns:
        True if credentials are available, False otherwise
    """
    # Check environment variables
    has_env_creds = (
        os.environ.get("AWS_ACCESS_KEY_ID") and 
        os.environ.get("AWS_SECRET_ACCESS_KEY")
    )
    
    if has_env_creds:
        logger.debug("AWS credentials found in environment variables")
        return True
    
    # Check boto3 session
    try:
        session = boto3.Session()
        credentials = session.get_credentials()
        
        if credentials:
            logger.debug("AWS credentials found in boto3 session")
            return True
        else:
            logger.error("No AWS credentials found in environment or boto3 session")
            return False
            
    except NoCredentialsError:
        logger.error("No AWS credentials found")
        return False
    except Exception as e:
        logger.error(f"Error checking AWS credentials: {e}")
        return False


def validate_required_fields(spec: Dict[str, Any], required_fields: List[str]) -> Tuple[bool, List[str]]:
    """
    Validate that required fields are present in a specification.
    
    Args:
        spec: Specification dictionary to validate
        required_fields: List of required field names
        
    Returns:
        Tuple of (is_valid, missing_fields) where is_valid is True if all
        required fields are present, and missing_fields is a list of missing field names
    """
    if not spec:
        logger.warning("Empty specification provided for validation")
        return False, required_fields
    
    missing_fields = []
    
    for field in required_fields:
        # Support nested field access with dot notation (e.g., "metadata.name")
        if "." in field:
            parts = field.split(".")
            current = spec
            found = True
            
            for part in parts:
                if isinstance(current, dict) and part in current:
                    current = current[part]
                else:
                    found = False
                    break
            
            if not found:
                missing_fields.append(field)
        else:
            if field not in spec:
                missing_fields.append(field)
    
    if missing_fields:
        logger.warning(
            f"Missing required fields in specification: {', '.join(missing_fields)}"
        )
        return False, missing_fields
    
    logger.debug("All required fields present in specification")
    return True, []


def detect_orphan_services(
    services: List[Dict[str, Any]], 
    deployments: List[Dict[str, Any]]
) -> List[str]:
    """
    Detect Kubernetes Services that have no matching Deployments.
    
    A service is considered orphaned if its selector does not match any
    deployment's pod labels.
    
    Args:
        services: List of Kubernetes Service specifications
        deployments: List of Kubernetes Deployment specifications
        
    Returns:
        List of orphaned service names
    """
    orphan_services = []
    
    for service in services:
        service_name = service.get("metadata", {}).get("name", "unknown")
        service_selector = service.get("spec", {}).get("selector", {})
        
        # Skip services without selectors (headless services)
        if not service_selector:
            logger.debug(f"Service '{service_name}' has no selector (headless service)")
            continue
        
        # Check if any deployment matches this service's selector
        matched = False
        
        for deployment in deployments:
            deployment_name = deployment.get("metadata", {}).get("name", "unknown")
            pod_labels = (
                deployment.get("spec", {})
                .get("template", {})
                .get("metadata", {})
                .get("labels", {})
            )
            
            # Check if service selector is a subset of pod labels
            if _is_selector_match(service_selector, pod_labels):
                logger.debug(
                    f"Service '{service_name}' matches deployment '{deployment_name}'"
                )
                matched = True
                break
        
        if not matched:
            logger.warning(
                f"Orphan service detected: '{service_name}' has no matching deployment. "
                f"Selector: {service_selector}"
            )
            orphan_services.append(service_name)
    
    return orphan_services


def _is_selector_match(selector: Dict[str, str], labels: Dict[str, str]) -> bool:
    """
    Check if a selector matches a set of labels.
    
    A selector matches if all selector key-value pairs are present in labels.
    
    Args:
        selector: Selector dictionary
        labels: Labels dictionary
        
    Returns:
        True if selector matches labels, False otherwise
    """
    if not selector:
        return False
    
    for key, value in selector.items():
        if labels.get(key) != value:
            return False
    
    return True


def validate_configuration(
    mode: str,
    source_path: Optional[str] = None,
    cluster_name: Optional[str] = None,
    region_name: Optional[str] = None
) -> Tuple[bool, List[str]]:
    """
    Validate configuration parameters for transformation.
    
    Args:
        mode: Transformation mode (k2e, e2k, d2k)
        source_path: Path to source specifications (required for k2e and d2k)
        cluster_name: ECS cluster name (required for e2k)
        region_name: AWS region (required for e2k)
        
    Returns:
        Tuple of (is_valid, errors) where is_valid is True if configuration
        is valid, and errors is a list of error messages
    """
    errors = []
    
    # Validate transformation mode
    if not validate_transformation_mode(mode):
        errors.append(f"Invalid transformation mode: {mode}")
    
    # Mode-specific validation
    if mode == "k2e":
        # Kubernetes to ECS requires source path
        if not source_path:
            errors.append("Source path is required for k2e transformation")
        elif os.path.isfile(source_path):
            if not validate_file_path(source_path):
                errors.append(f"Invalid source file: {source_path}")
        elif os.path.isdir(source_path):
            if not validate_directory(source_path):
                errors.append(f"Invalid source directory: {source_path}")
        else:
            errors.append(f"Source path does not exist: {source_path}")
    
    elif mode == "e2k":
        # ECS to Kubernetes requires cluster name, region, and AWS credentials
        if not cluster_name:
            errors.append("Cluster name is required for e2k transformation")
        
        if not region_name:
            errors.append("Region name is required for e2k transformation")
        
        if not validate_aws_credentials():
            errors.append(
                "AWS credentials not found. Set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY environment variables or configure boto3 session"
            )
    
    elif mode == "d2k":
        # Docker Compose to Kubernetes requires source path
        if not source_path:
            errors.append("Source path is required for d2k transformation")
        elif not validate_file_path(source_path):
            errors.append(f"Invalid source file: {source_path}")
    
    if errors:
        for error in errors:
            logger.error(f"Configuration validation error: {error}")
        return False, errors
    
    logger.info(f"Configuration validation passed for mode '{mode}'")
    return True, []
