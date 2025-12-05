"""
Terraform generator for creating Terraform configuration files.

This module provides functionality to generate Terraform tfvars files and
copy Terraform module files for ECS deployments.
"""

import os
import shutil
import logging
from typing import Dict, Any, List, Optional

from specctl_agent.models import (
    K8sDeployment,
    K8sService,
    K8sConfigMap,
    K8sSecret,
)

logger = logging.getLogger(__name__)


class TerraformGenerator:
    """Generator for Terraform configuration files."""

    def __init__(self, tf_modules_directory: str = "./terraform"):
        """
        Initialize Terraform generator.
        
        Args:
            tf_modules_directory: Path to directory containing Terraform modules
        """
        self.tf_modules_directory = tf_modules_directory

    def generate_namespace_terraform(
        self,
        namespace: str,
        configmaps: List[K8sConfigMap] = None,
        secrets: List[K8sSecret] = None,
        output_directory: str = "./output",
    ) -> str:
        """
        Generate Terraform configuration for CloudMap namespace and SSM parameters.
        
        Args:
            namespace: Kubernetes namespace name
            configmaps: List of K8sConfigMap objects to convert to SSM parameters
            secrets: List of K8sSecret objects to convert to SSM SecureString parameters
            output_directory: Directory for output files
            
        Returns:
            String containing Terraform tfvars file content
        """
        configmaps = configmaps or []
        secrets = secrets or []
        
        lines = []
        lines.append(f'# Terraform configuration for namespace: {namespace}')
        lines.append(f'namespace = "{namespace}"')
        lines.append('')
        
        # Generate CloudMap namespace configuration
        lines.append('# CloudMap namespace configuration')
        lines.append(f'cloudmap_namespace = "{namespace}.local"')
        lines.append('')
        
        # Generate SSM parameters for ConfigMaps
        if configmaps:
            lines.append('# SSM parameters from ConfigMaps')
            lines.append('ssm_parameters = {')
            
            for configmap in configmaps:
                for key, value in configmap.data.items():
                    # Format: /namespace/configmap-name/key
                    param_name = f"/{namespace}/{configmap.name}/{key}"
                    lines.append(f'  "{param_name}" = {{')
                    lines.append(f'    value = "{value}"')
                    lines.append('    type  = "String"')
                    lines.append('  }')
            
            lines.append('}')
            lines.append('')
        
        # Generate SSM SecureString parameters for Secrets
        if secrets:
            lines.append('# SSM SecureString parameters from Secrets')
            lines.append('ssm_secure_parameters = {')
            
            for secret in secrets:
                for key, value in secret.data.items():
                    # Format: /namespace/secret-name/key
                    param_name = f"/{namespace}/{secret.name}/{key}"
                    lines.append(f'  "{param_name}" = {{')
                    # Note: In real implementation, value should be base64 decoded
                    lines.append(f'    value = "{value}"')
                    lines.append('    type  = "SecureString"')
                    lines.append('  }')
            
            lines.append('}')
            lines.append('')
        
        logger.info(f"Generated namespace Terraform configuration for '{namespace}'")
        
        return '\n'.join(lines)

    def copy_terraform_modules(
        self,
        deployment: K8sDeployment,
        service: Optional[K8sService] = None,
        output_directory: str = "./output",
        module_name_mapping: Dict[str, str] = None,
    ) -> List[str]:
        """
        Copy Terraform module files to output directory.
        
        Selects appropriate module based on service type:
        - ecs-lb-service: For services with LoadBalancer type
        - ecs-backend-service: For services without load balancer
        
        Args:
            deployment: K8sDeployment object
            service: Optional K8sService object
            output_directory: Directory for output files
            module_name_mapping: Optional custom module name mapping
            
        Returns:
            List of copied file paths
        """
        module_name_mapping = module_name_mapping or {}
        
        # Determine which module to use
        has_load_balancer = service and service.service_type == "LoadBalancer"
        
        if has_load_balancer:
            default_module = "ecs-lb-service"
        else:
            default_module = "ecs-backend-service"
        
        # Check for custom module name mapping
        module_name = module_name_mapping.get(default_module, default_module)
        
        # Source module directory
        source_module_dir = os.path.join(self.tf_modules_directory, module_name)
        
        # Validate source module directory exists
        if not os.path.exists(source_module_dir):
            logger.error(f"Terraform module directory not found: {source_module_dir}")
            raise FileNotFoundError(f"Terraform module directory not found: {source_module_dir}")
        
        # Destination directory: output_directory/namespace/service-name/terraform
        namespace = deployment.namespace
        service_name = deployment.name
        dest_dir = os.path.join(output_directory, namespace, service_name, "terraform")
        
        # Create destination directory if it doesn't exist
        os.makedirs(dest_dir, exist_ok=True)
        
        # Files to copy from module
        module_files = ["main.tf", "variables.tf", "outputs.tf", "versions.tf"]
        
        copied_files = []
        
        for filename in module_files:
            source_file = os.path.join(source_module_dir, filename)
            dest_file = os.path.join(dest_dir, filename)
            
            if os.path.exists(source_file):
                shutil.copy2(source_file, dest_file)
                copied_files.append(dest_file)
                logger.debug(f"Copied {filename} to {dest_dir}")
            else:
                logger.warning(f"Module file not found: {source_file}")
        
        logger.info(
            f"Copied {len(copied_files)} Terraform module files from '{module_name}' "
            f"to '{dest_dir}'"
        )
        
        return copied_files


# ============================================================================
# Convenience functions
# ============================================================================

def generate_namespace_terraform(
    namespace: str,
    configmaps: List[K8sConfigMap] = None,
    secrets: List[K8sSecret] = None,
    output_directory: str = "./output",
    tf_modules_directory: str = "./terraform",
) -> str:
    """
    Generate Terraform configuration for CloudMap namespace and SSM parameters.
    
    Convenience function that creates a TerraformGenerator instance and calls
    generate_namespace_terraform.
    
    Args:
        namespace: Kubernetes namespace name
        configmaps: List of K8sConfigMap objects
        secrets: List of K8sSecret objects
        output_directory: Directory for output files
        tf_modules_directory: Path to Terraform modules directory
        
    Returns:
        String containing Terraform tfvars file content
    """
    generator = TerraformGenerator(tf_modules_directory=tf_modules_directory)
    return generator.generate_namespace_terraform(
        namespace=namespace,
        configmaps=configmaps,
        secrets=secrets,
        output_directory=output_directory,
    )


def copy_terraform_modules(
    deployment: K8sDeployment,
    service: Optional[K8sService] = None,
    output_directory: str = "./output",
    tf_modules_directory: str = "./terraform",
    module_name_mapping: Dict[str, str] = None,
) -> List[str]:
    """
    Copy Terraform module files to output directory.
    
    Convenience function that creates a TerraformGenerator instance and calls
    copy_terraform_modules.
    
    Args:
        deployment: K8sDeployment object
        service: Optional K8sService object
        output_directory: Directory for output files
        tf_modules_directory: Path to Terraform modules directory
        module_name_mapping: Optional custom module name mapping
        
    Returns:
        List of copied file paths
    """
    generator = TerraformGenerator(tf_modules_directory=tf_modules_directory)
    return generator.copy_terraform_modules(
        deployment=deployment,
        service=service,
        output_directory=output_directory,
        module_name_mapping=module_name_mapping,
    )
