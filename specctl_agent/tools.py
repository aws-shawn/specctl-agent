"""
Strands tools for container orchestration transformations.

This module provides Strands SDK tools that expose transformation capabilities
to the LLM for converting between Kubernetes, ECS, and Docker Compose formats.
"""

import logging
import os
from typing import Dict, Any, List, Optional

# Import Strands SDK tool decorator
try:
    from strands_agents import tool
except ImportError:
    # Fallback for development/testing without strands_agents installed
    def tool(func):
        """Fallback tool decorator for development."""
        func._is_tool = True
        return func

from specctl_agent.file_handler import FileHandler
from specctl_agent.aws_client import AWSClient
from specctl_agent.validation import validate_configuration
from specctl_agent.parsers.k8s_parser import KubernetesParser
from specctl_agent.parsers.ecs_parser import ECSParser
from specctl_agent.parsers.docker_compose_parser import DockerComposeParser
from specctl_agent.generators.ecs_generator import ECSGenerator
from specctl_agent.generators.k8s_generator import KubernetesGenerator
from specctl_agent.generators.terraform_generator import TerraformGenerator
from specctl_agent.converters.resource_converter import (
    convert_cpu_k8s_to_ecs,
    convert_memory_k8s_to_ecs,
    calculate_fargate_sku,
)

logger = logging.getLogger(__name__)


@tool
def k8s_to_ecs_transform(
    source_path: str,
    output_directory: str = "./output",
    tf_modules_directory: str = "./terraform",
    namespaces: Optional[List[str]] = None
) -> dict:
    """Transform Kubernetes specifications to ECS format.
    
    This tool converts Kubernetes YAML specifications (Deployments, Services, ConfigMaps,
    Secrets, Ingress, ServiceAccounts, SecurityGroupPolicies) to Amazon ECS task definitions,
    service definitions, and Terraform configuration files.
    
    Args:
        source_path: Path to Kubernetes YAML file or directory containing YAML files
        output_directory: Directory where output files will be written (default: "./output")
        tf_modules_directory: Path to directory containing Terraform modules (default: "./terraform")
        namespaces: Optional list of namespace names to filter (processes all if not specified)
        
    Returns:
        Dictionary with transformation results:
        - status: "success" or "error"
        - results: Summary of transformation including counts of resources processed
        - files_generated: List of file paths that were created
        - errors: List of error messages if any occurred
    """
    logger.info(f"Starting k8s_to_ecs transformation from {source_path}")
    
    try:
        # Initialize components
        file_handler = FileHandler()
        k8s_parser = KubernetesParser()
        ecs_generator = ECSGenerator()
        tf_generator = TerraformGenerator(tf_modules_directory=tf_modules_directory)
        
        # Read Kubernetes specifications
        if os.path.isfile(source_path):
            documents = file_handler.read_yaml_file(source_path)
        elif os.path.isdir(source_path):
            documents = file_handler.read_yaml_directory(source_path)
        else:
            return {
                "status": "error",
                "results": {},
                "files_generated": [],
                "errors": [f"Source path does not exist: {source_path}"]
            }
        
        # Parse Kubernetes resources
        deployments = []
        services = []
        configmaps = []
        secrets = []
        service_accounts = []
        security_group_policies = []
        ingresses = []
        
        for doc in documents:
            if not doc or "kind" not in doc:
                continue
            
            kind = doc.get("kind", "")
            namespace = doc.get("metadata", {}).get("namespace", "default")
            
            # Filter by namespace if specified
            if namespaces and namespace not in namespaces:
                continue
            
            try:
                if kind == "Deployment":
                    deployments.append(k8s_parser.parse_deployment(doc))
                elif kind == "Service":
                    services.append(k8s_parser.parse_service(doc))
                elif kind == "ConfigMap":
                    configmaps.append(doc)
                elif kind == "Secret":
                    secrets.append(doc)
                elif kind == "ServiceAccount":
                    service_accounts.append(k8s_parser.parse_service_account(doc))
                elif kind == "SecurityGroupPolicy":
                    security_group_policies.append(k8s_parser.parse_security_group_policy(doc))
                elif kind == "Ingress":
                    ingresses.append(k8s_parser.parse_ingress(doc))
            except Exception as e:
                logger.error(f"Error parsing {kind} resource: {e}")
                continue
        
        # Associate services with deployments
        associations = k8s_parser.associate_svc_to_dep(services, deployments)
        merged_services = k8s_parser.merge_services(services, associations)
        
        # Associate IAM roles
        iam_roles = k8s_parser.associate_task_iam_role(deployments, service_accounts)
        
        # Associate security groups
        sg_associations = k8s_parser.associate_sgp_to_pod(deployments, security_group_policies)
        
        # Collect unique namespaces
        unique_namespaces = set()
        for deployment in deployments:
            unique_namespaces.add(deployment.namespace)
        
        # Create directory structure
        service_list = [{"name": d.name, "namespace": d.namespace} for d in deployments]
        file_handler.create_directory_structure(
            output_directory,
            list(unique_namespaces),
            service_list
        )
        
        files_generated = []
        
        # Generate ECS resources for each deployment
        for deployment in deployments:
            namespace = deployment.namespace
            service_name = deployment.name
            
            # Calculate Fargate SKU
            total_cpu = 0
            total_memory = 0
            
            for container in deployment.containers:
                if container.resources.limits.get("cpu"):
                    total_cpu += convert_cpu_k8s_to_ecs(container.resources.limits["cpu"])
                if container.resources.limits.get("memory"):
                    total_memory += convert_memory_k8s_to_ecs(container.resources.limits["memory"])
            
            fargate_sku = calculate_fargate_sku(total_cpu, total_memory)
            
            # Get IAM role if available
            task_role_arn = iam_roles.get(deployment.name, "")
            
            # Generate task definition
            task_def = ecs_generator.generate_task_definition(
                deployment=deployment,
                task_role_arn=task_role_arn,
                cpu=str(fargate_sku["cpu"]),
                memory=str(fargate_sku["memory"])
            )
            
            # Write task definition
            task_def_path = os.path.join(
                output_directory,
                namespace,
                service_name,
                "task-definition.json"
            )
            file_handler.write_json_file(task_def_path, task_def)
            files_generated.append(task_def_path)
            
            # Generate service definition if service exists
            service = merged_services.get(deployment.name)
            if service:
                # Get security groups
                security_groups = sg_associations.get(deployment.name, [])
                
                service_def = ecs_generator.generate_service_definition(
                    deployment=deployment,
                    service=service,
                    security_groups=security_groups
                )
                
                # Write service definition
                service_def_path = os.path.join(
                    output_directory,
                    namespace,
                    service_name,
                    "service-definition.json"
                )
                file_handler.write_json_file(service_def_path, service_def)
                files_generated.append(service_def_path)
            
            # Generate Terraform tfvars
            tfvars_content = ecs_generator.generate_terraform_tfvars(
                deployment=deployment,
                service=service,
                namespace=namespace,
                cpu=str(fargate_sku["cpu"]),
                memory=str(fargate_sku["memory"])
            )
            
            tfvars_path = os.path.join(
                output_directory,
                namespace,
                service_name,
                "terraform.tfvars"
            )
            file_handler.write_terraform_file(tfvars_path, tfvars_content)
            files_generated.append(tfvars_path)
            
            # Copy Terraform modules
            try:
                copied_files = tf_generator.copy_terraform_modules(
                    deployment=deployment,
                    service=service,
                    output_directory=output_directory
                )
                files_generated.extend(copied_files)
            except Exception as e:
                logger.warning(f"Failed to copy Terraform modules for {service_name}: {e}")
        
        # Generate namespace-level Terraform configuration
        for namespace in unique_namespaces:
            # Filter configmaps and secrets for this namespace
            ns_configmaps = []
            ns_secrets = []
            
            for cm_doc in configmaps:
                if cm_doc.get("metadata", {}).get("namespace", "default") == namespace:
                    # Parse ConfigMap to SSM parameters
                    ssm_params = k8s_parser.parse_configmap(cm_doc)
                    # Convert to K8sConfigMap for generator
                    from specctl_agent.models import K8sConfigMap
                    cm_name = cm_doc.get("metadata", {}).get("name", "")
                    cm_data = cm_doc.get("data", {})
                    ns_configmaps.append(K8sConfigMap(name=cm_name, namespace=namespace, data=cm_data))
            
            for secret_doc in secrets:
                if secret_doc.get("metadata", {}).get("namespace", "default") == namespace:
                    # Parse Secret to SSM parameters
                    ssm_params = k8s_parser.parse_secret(secret_doc)
                    # Convert to K8sSecret for generator
                    from specctl_agent.models import K8sSecret
                    secret_name = secret_doc.get("metadata", {}).get("name", "")
                    secret_data = secret_doc.get("data", {})
                    ns_secrets.append(K8sSecret(name=secret_name, namespace=namespace, data=secret_data))
            
            if ns_configmaps or ns_secrets:
                ns_tfvars = tf_generator.generate_namespace_terraform(
                    namespace=namespace,
                    configmaps=ns_configmaps,
                    secrets=ns_secrets,
                    output_directory=output_directory
                )
                
                ns_tfvars_path = os.path.join(
                    output_directory,
                    "namespaces",
                    f"{namespace}.tfvars"
                )
                file_handler.write_terraform_file(ns_tfvars_path, ns_tfvars)
                files_generated.append(ns_tfvars_path)
        
        logger.info(f"Successfully completed k8s_to_ecs transformation")
        
        return {
            "status": "success",
            "results": {
                "deployments_processed": len(deployments),
                "services_processed": len(services),
                "configmaps_processed": len(configmaps),
                "secrets_processed": len(secrets),
                "namespaces": list(unique_namespaces),
                "files_generated_count": len(files_generated)
            },
            "files_generated": files_generated,
            "errors": []
        }
        
    except Exception as e:
        logger.error(f"Error in k8s_to_ecs transformation: {e}", exc_info=True)
        return {
            "status": "error",
            "results": {},
            "files_generated": [],
            "errors": [str(e)]
        }


@tool
def ecs_to_k8s_transform(
    cluster_name: str,
    region_name: str,
    output_directory: str = "./output",
    create_security_group_policies: bool = False
) -> dict:
    """Transform ECS specifications to Kubernetes format.
    
    This tool retrieves ECS service definitions and task definitions from AWS and converts
    them to Kubernetes YAML specifications (Deployments, Services, ConfigMaps, Secrets,
    ServiceAccounts, and optionally SecurityGroupPolicies).
    
    Args:
        cluster_name: Name of the ECS cluster to retrieve services from
        region_name: AWS region name (e.g., 'us-west-2')
        output_directory: Directory where output files will be written (default: "./output")
        create_security_group_policies: Whether to create SecurityGroupPolicy resources (default: False)
        
    Returns:
        Dictionary with transformation results:
        - status: "success" or "error"
        - results: Summary of transformation including counts of resources processed
        - files_generated: List of file paths that were created
        - errors: List of error messages if any occurred
    """
    logger.info(f"Starting ecs_to_k8s transformation from cluster {cluster_name} in {region_name}")
    
    try:
        # Initialize components
        file_handler = FileHandler()
        aws_client = AWSClient(region_name=region_name)
        ecs_parser = ECSParser()
        k8s_generator = KubernetesGenerator()
        
        # List ECS services
        service_arns = aws_client.list_ecs_services(cluster_name)
        
        if not service_arns:
            return {
                "status": "success",
                "results": {
                    "message": f"No services found in cluster {cluster_name}"
                },
                "files_generated": [],
                "errors": []
            }
        
        deployments = []
        services = []
        service_accounts = []
        security_group_policies = []
        unique_namespaces = set()
        
        # Process each service
        for service_arn in service_arns:
            try:
                # Get service definition
                service_def = aws_client.describe_ecs_service(cluster_name, service_arn)
                
                if not service_def:
                    continue
                
                # Get task definition
                task_def_arn = service_def.get("taskDefinition", "")
                task_def = aws_client.describe_task_definition(task_def_arn)
                
                if not task_def:
                    continue
                
                # Parse to Kubernetes resources
                deployment = ecs_parser.parse_task_definition(task_def, service_def)
                deployments.append(deployment)
                unique_namespaces.add(deployment.namespace)
                
                service = ecs_parser.parse_service_definition(service_def, task_def)
                services.append(service)
                
                # Extract ServiceAccount if IAM role exists
                service_account = ecs_parser.get_pod_iam(task_def)
                if service_account:
                    service_accounts.append(service_account)
                
                # Extract SecurityGroupPolicy if requested
                if create_security_group_policies:
                    sgp = ecs_parser.get_pod_sgp(service_def, task_def)
                    if sgp:
                        security_group_policies.append(sgp)
                
            except Exception as e:
                logger.error(f"Error processing service {service_arn}: {e}")
                continue
        
        # Create directory structure
        service_list = [{"name": d.name, "namespace": d.namespace} for d in deployments]
        file_handler.create_directory_structure(
            output_directory,
            list(unique_namespaces),
            service_list
        )
        
        files_generated = []
        
        # Generate Kubernetes YAML files
        for deployment in deployments:
            namespace = deployment.namespace
            service_name = deployment.name
            
            # Generate Deployment YAML
            deployment_yaml = k8s_generator.generate_deployment(deployment)
            deployment_path = os.path.join(
                output_directory,
                namespace,
                service_name,
                "deployment.yaml"
            )
            file_handler.write_yaml_file(deployment_path, deployment_yaml)
            files_generated.append(deployment_path)
        
        for service in services:
            namespace = service.namespace
            service_name = service.name
            
            # Generate Service YAML
            service_yaml = k8s_generator.generate_service(service)
            service_path = os.path.join(
                output_directory,
                namespace,
                service_name,
                "service.yaml"
            )
            file_handler.write_yaml_file(service_path, service_yaml)
            files_generated.append(service_path)
        
        for service_account in service_accounts:
            namespace = service_account.namespace
            
            # Generate ServiceAccount YAML
            sa_yaml = k8s_generator.generate_service_account(service_account)
            sa_path = os.path.join(
                output_directory,
                namespace,
                f"serviceaccount-{service_account.name}.yaml"
            )
            file_handler.write_yaml_file(sa_path, sa_yaml)
            files_generated.append(sa_path)
        
        for sgp in security_group_policies:
            namespace = sgp.namespace
            
            # Generate SecurityGroupPolicy YAML
            sgp_yaml = k8s_generator.generate_security_group_policy(sgp)
            sgp_path = os.path.join(
                output_directory,
                namespace,
                f"securitygrouppolicy-{sgp.name}.yaml"
            )
            file_handler.write_yaml_file(sgp_path, sgp_yaml)
            files_generated.append(sgp_path)
        
        logger.info(f"Successfully completed ecs_to_k8s transformation")
        
        return {
            "status": "success",
            "results": {
                "services_processed": len(service_arns),
                "deployments_generated": len(deployments),
                "services_generated": len(services),
                "service_accounts_generated": len(service_accounts),
                "security_group_policies_generated": len(security_group_policies),
                "namespaces": list(unique_namespaces),
                "files_generated_count": len(files_generated)
            },
            "files_generated": files_generated,
            "errors": []
        }
        
    except Exception as e:
        logger.error(f"Error in ecs_to_k8s transformation: {e}", exc_info=True)
        return {
            "status": "error",
            "results": {},
            "files_generated": [],
            "errors": [str(e)]
        }


@tool
def docker_compose_to_k8s_transform(
    source_path: str,
    output_directory: str = "./output",
    env_file: Optional[str] = None
) -> dict:
    """Transform Docker Compose specifications to Kubernetes format.
    
    This tool converts Docker Compose YAML files to Kubernetes YAML specifications
    (Deployments and Services). It supports environment variable substitution from
    environment files.
    
    Args:
        source_path: Path to Docker Compose YAML file
        output_directory: Directory where output files will be written (default: "./output")
        env_file: Optional path to environment file for variable substitution
        
    Returns:
        Dictionary with transformation results:
        - status: "success" or "error"
        - results: Summary of transformation including counts of resources processed
        - files_generated: List of file paths that were created
        - errors: List of error messages if any occurred
    """
    logger.info(f"Starting docker_compose_to_k8s transformation from {source_path}")
    
    try:
        # Initialize components
        file_handler = FileHandler()
        
        # Load environment variables if env_file provided
        env_vars = {}
        if env_file:
            dc_parser_temp = DockerComposeParser()
            env_vars = dc_parser_temp.load_env_file(env_file)
        
        dc_parser = DockerComposeParser(env_vars=env_vars)
        k8s_generator = KubernetesGenerator()
        
        # Read Docker Compose file
        documents = file_handler.read_yaml_file(source_path)
        
        if not documents:
            return {
                "status": "error",
                "results": {},
                "files_generated": [],
                "errors": ["No documents found in Docker Compose file"]
            }
        
        # Parse Docker Compose (typically first document)
        compose_doc = documents[0]
        services_spec = compose_doc.get("services", {})
        
        if not services_spec:
            return {
                "status": "error",
                "results": {},
                "files_generated": [],
                "errors": ["No services found in Docker Compose file"]
            }
        
        # Parse services
        dc_services = []
        for service_name, service_spec in services_spec.items():
            try:
                dc_service = dc_parser.parse_service(service_name, service_spec)
                dc_services.append(dc_service)
            except Exception as e:
                logger.error(f"Error parsing Docker Compose service {service_name}: {e}")
                continue
        
        # Convert to Kubernetes resources
        from specctl_agent.models import (
            K8sDeployment, K8sService, K8sContainer, K8sPort,
            K8sEnvVar, K8sServicePort, K8sResourceRequirements
        )
        
        deployments = []
        services = []
        namespace = "default"
        
        for dc_service in dc_services:
            # Create Kubernetes container
            ports = []
            for port_spec in dc_service.ports:
                # Parse port spec (e.g., "8080:80" or "80")
                if ":" in port_spec:
                    parts = port_spec.split(":")
                    container_port = int(parts[-1])
                else:
                    container_port = int(port_spec)
                
                ports.append(K8sPort(container_port=container_port, protocol="TCP"))
            
            # Create environment variables
            environment = []
            for key, value in dc_service.environment.items():
                environment.append(K8sEnvVar(name=key, value=value))
            
            # Create container
            container = K8sContainer(
                name=dc_service.name,
                image=dc_service.image or "nginx:latest",  # Fallback image
                ports=ports,
                environment=environment,
                command=dc_service.command.split() if dc_service.command else [],
                resources=K8sResourceRequirements()
            )
            
            # Create deployment
            deployment = K8sDeployment(
                name=dc_service.name,
                namespace=namespace,
                replicas=1,
                containers=[container],
                labels={"app": dc_service.name},
                pod_labels={"app": dc_service.name}
            )
            deployments.append(deployment)
            
            # Create service if ports are defined
            if ports:
                service_ports = []
                for port in ports:
                    service_ports.append(K8sServicePort(
                        port=port.container_port,
                        target_port=port.container_port,
                        protocol=port.protocol
                    ))
                
                service = K8sService(
                    name=dc_service.name,
                    namespace=namespace,
                    service_type="ClusterIP",
                    ports=service_ports,
                    selector={"app": dc_service.name},
                    labels={"app": dc_service.name}
                )
                services.append(service)
        
        # Create directory structure
        service_list = [{"name": d.name, "namespace": namespace} for d in deployments]
        file_handler.create_directory_structure(
            output_directory,
            [namespace],
            service_list
        )
        
        files_generated = []
        
        # Generate Kubernetes YAML files
        for deployment in deployments:
            service_name = deployment.name
            
            # Generate Deployment YAML
            deployment_yaml = k8s_generator.generate_deployment(deployment)
            deployment_path = os.path.join(
                output_directory,
                namespace,
                service_name,
                "deployment.yaml"
            )
            file_handler.write_yaml_file(deployment_path, deployment_yaml)
            files_generated.append(deployment_path)
        
        for service in services:
            service_name = service.name
            
            # Generate Service YAML
            service_yaml = k8s_generator.generate_service(service)
            service_path = os.path.join(
                output_directory,
                namespace,
                service_name,
                "service.yaml"
            )
            file_handler.write_yaml_file(service_path, service_yaml)
            files_generated.append(service_path)
        
        logger.info(f"Successfully completed docker_compose_to_k8s transformation")
        
        return {
            "status": "success",
            "results": {
                "services_processed": len(dc_services),
                "deployments_generated": len(deployments),
                "services_generated": len(services),
                "files_generated_count": len(files_generated)
            },
            "files_generated": files_generated,
            "errors": []
        }
        
    except Exception as e:
        logger.error(f"Error in docker_compose_to_k8s transformation: {e}", exc_info=True)
        return {
            "status": "error",
            "results": {},
            "files_generated": [],
            "errors": [str(e)]
        }


@tool
def read_specifications(source_path: str) -> dict:
    """Read and parse YAML specifications from file or directory.
    
    This tool reads YAML files and parses them into structured data. It supports
    both single files and directories containing multiple YAML files. It also
    handles multi-document YAML files.
    
    Args:
        source_path: Path to YAML file or directory containing YAML files
        
    Returns:
        Dictionary with parsed specifications:
        - status: "success" or "error"
        - results: Dictionary containing parsed documents and metadata
        - files_generated: Empty list (this tool only reads)
        - errors: List of error messages if any occurred
    """
    logger.info(f"Reading specifications from {source_path}")
    
    try:
        file_handler = FileHandler()
        
        # Read YAML files
        if os.path.isfile(source_path):
            documents = file_handler.read_yaml_file(source_path)
            files_read = [source_path]
        elif os.path.isdir(source_path):
            documents = file_handler.read_yaml_directory(source_path)
            # Count YAML files in directory
            yaml_files = []
            for root, dirs, files in os.walk(source_path):
                for file in files:
                    if file.endswith(('.yaml', '.yml')):
                        yaml_files.append(os.path.join(root, file))
            files_read = yaml_files
        else:
            return {
                "status": "error",
                "results": {},
                "files_generated": [],
                "errors": [f"Source path does not exist: {source_path}"]
            }
        
        # Analyze documents
        resource_types = {}
        namespaces = set()
        
        for doc in documents:
            if not doc or "kind" not in doc:
                continue
            
            kind = doc.get("kind", "unknown")
            namespace = doc.get("metadata", {}).get("namespace", "default")
            
            resource_types[kind] = resource_types.get(kind, 0) + 1
            namespaces.add(namespace)
        
        logger.info(f"Successfully read {len(documents)} documents from {source_path}")
        
        return {
            "status": "success",
            "results": {
                "documents_count": len(documents),
                "files_read": files_read,
                "files_read_count": len(files_read),
                "resource_types": resource_types,
                "namespaces": list(namespaces),
                "documents": documents  # Include full documents for further processing
            },
            "files_generated": [],
            "errors": []
        }
        
    except Exception as e:
        logger.error(f"Error reading specifications: {e}", exc_info=True)
        return {
            "status": "error",
            "results": {},
            "files_generated": [],
            "errors": [str(e)]
        }


@tool
def validate_configuration_tool(
    mode: str,
    source_path: Optional[str] = None,
    cluster_name: Optional[str] = None,
    region_name: Optional[str] = None
) -> dict:
    """Validate configuration parameters for transformation.
    
    This tool validates that all required parameters are present and valid for
    the specified transformation mode. It checks file paths, directories, AWS
    credentials, and other mode-specific requirements.
    
    Args:
        mode: Transformation mode - "k2e" (Kubernetes to ECS), "e2k" (ECS to Kubernetes),
              or "d2k" (Docker Compose to Kubernetes)
        source_path: Path to source specifications (required for k2e and d2k modes)
        cluster_name: ECS cluster name (required for e2k mode)
        region_name: AWS region name (required for e2k mode)
        
    Returns:
        Dictionary with validation results:
        - status: "success" if valid, "error" if invalid
        - results: Dictionary with validation details
        - files_generated: Empty list (this tool only validates)
        - errors: List of validation error messages
    """
    logger.info(f"Validating configuration for mode: {mode}")
    
    try:
        # Validate configuration
        is_valid, errors = validate_configuration(
            mode=mode,
            source_path=source_path,
            cluster_name=cluster_name,
            region_name=region_name
        )
        
        if is_valid:
            logger.info(f"Configuration validation passed for mode '{mode}'")
            return {
                "status": "success",
                "results": {
                    "valid": True,
                    "mode": mode,
                    "message": f"Configuration is valid for {mode} transformation"
                },
                "files_generated": [],
                "errors": []
            }
        else:
            logger.warning(f"Configuration validation failed for mode '{mode}': {errors}")
            return {
                "status": "error",
                "results": {
                    "valid": False,
                    "mode": mode
                },
                "files_generated": [],
                "errors": errors
            }
        
    except Exception as e:
        logger.error(f"Error validating configuration: {e}", exc_info=True)
        return {
            "status": "error",
            "results": {
                "valid": False
            },
            "files_generated": [],
            "errors": [str(e)]
        }
