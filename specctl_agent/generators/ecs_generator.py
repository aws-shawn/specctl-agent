"""
ECS generator for creating ECS task definitions, service definitions, and Terraform files.

This module provides functionality to generate Amazon ECS resources from parsed
Kubernetes specifications.
"""

import json
import logging
from typing import Dict, Any, List, Optional

from specctl_agent.models import (
    ECSTaskDefinition,
    ECSServiceDefinition,
    ECSContainer,
    ECSPortMapping,
    ECSEnvironmentVariable,
    ECSSecret,
    ECSLoadBalancer,
    ECSDeploymentConfiguration,
    ECSNetworkConfiguration,
    ECSServiceRegistry,
    K8sDeployment,
    K8sService,
)

logger = logging.getLogger(__name__)


class ECSGenerator:
    """Generator for ECS resources."""

    def generate_task_definition(
        self,
        deployment: K8sDeployment,
        task_role_arn: str = "",
        execution_role_arn: str = "",
        cpu: str = "256",
        memory: str = "512",
    ) -> Dict[str, Any]:
        """
        Generate ECS task definition from Kubernetes Deployment.
        
        Args:
            deployment: K8sDeployment object
            task_role_arn: IAM role ARN for task
            execution_role_arn: IAM role ARN for task execution
            cpu: Task CPU in ECS units (e.g., "256", "512", "1024")
            memory: Task memory in MiB (e.g., "512", "1024", "2048")
            
        Returns:
            Dictionary representing ECS task definition JSON
        """
        # Convert containers
        container_definitions = []
        
        # Process init containers first (marked as non-essential)
        for init_container in deployment.init_containers:
            container_def = self._convert_container(init_container, essential=False)
            container_definitions.append(container_def)
        
        # Process main containers
        for container in deployment.containers:
            container_def = self._convert_container(container, essential=True)
            container_definitions.append(container_def)
        
        # Build task definition
        task_def = {
            "family": deployment.name,
            "cpu": cpu,
            "memory": memory,
            "networkMode": "awsvpc",
            "requiresCompatibilities": ["FARGATE"],
            "containerDefinitions": container_definitions,
        }
        
        # Add task role if provided
        if task_role_arn:
            task_def["taskRoleArn"] = task_role_arn
        
        # Add execution role if provided
        if execution_role_arn:
            task_def["executionRoleArn"] = execution_role_arn
        
        # Add tags from deployment labels
        if deployment.task_tags:
            tags = []
            for key, value in deployment.task_tags.items():
                tags.append({"key": key, "value": value})
            task_def["tags"] = tags
        
        logger.info(f"Generated task definition for deployment '{deployment.name}'")
        
        return task_def

    def generate_service_definition(
        self,
        deployment: K8sDeployment,
        service: Optional[K8sService] = None,
        cluster: str = "default",
        subnets: List[str] = None,
        security_groups: List[str] = None,
        target_group_arn: str = "",
        service_registry_arn: str = "",
        health_check_grace_period: int = 0,
    ) -> Dict[str, Any]:
        """
        Generate ECS service definition from Kubernetes Deployment and Service.
        
        Args:
            deployment: K8sDeployment object
            service: Optional K8sService object for load balancer configuration
            cluster: ECS cluster name
            subnets: List of subnet IDs for awsvpc network configuration
            security_groups: List of security group IDs
            target_group_arn: Target group ARN for load balancer
            service_registry_arn: CloudMap service registry ARN
            health_check_grace_period: Health check grace period in seconds
            
        Returns:
            Dictionary representing ECS service definition JSON
        """
        subnets = subnets or []
        security_groups = security_groups or []
        
        # Build service definition
        service_def = {
            "serviceName": deployment.name,
            "cluster": cluster,
            "taskDefinition": deployment.name,
            "desiredCount": deployment.replicas,
            "launchType": "FARGATE",
            "networkConfiguration": {
                "awsvpcConfiguration": {
                    "subnets": subnets,
                    "securityGroups": security_groups,
                    "assignPublicIp": "ENABLED"
                }
            },
        }
        
        # Add deployment configuration from strategy
        if deployment.strategy and deployment.strategy.rolling_update:
            from specctl_agent.converters import convert_deployment_strategy_k8s_to_ecs
            ecs_config = convert_deployment_strategy_k8s_to_ecs({
                "type": deployment.strategy.type,
                "rollingUpdate": deployment.strategy.rolling_update
            })
            service_def["deploymentConfiguration"] = {
                "maximumPercent": ecs_config["maximum_percent"],
                "minimumHealthyPercent": ecs_config["minimum_healthy_percent"]
            }
        
        # Add load balancer configuration if service type is LoadBalancer
        if service and service.service_type == "LoadBalancer" and target_group_arn:
            # Find the first container with ports
            container_name = ""
            container_port = 0
            
            if deployment.containers:
                container_name = deployment.containers[0].name
                if deployment.containers[0].ports:
                    container_port = deployment.containers[0].ports[0].container_port
            
            if container_name and container_port:
                service_def["loadBalancers"] = [{
                    "targetGroupArn": target_group_arn,
                    "containerName": container_name,
                    "containerPort": container_port
                }]
                
                if health_check_grace_period > 0:
                    service_def["healthCheckGracePeriodSeconds"] = health_check_grace_period
        
        # Add service registry (CloudMap) if provided
        if service_registry_arn:
            service_def["serviceRegistries"] = [{
                "registryArn": service_registry_arn
            }]
        
        # Add tags from deployment labels
        if deployment.task_tags:
            tags = []
            for key, value in deployment.task_tags.items():
                tags.append({"key": key, "value": value})
            service_def["tags"] = tags
        
        logger.info(f"Generated service definition for deployment '{deployment.name}'")
        
        return service_def

    def generate_terraform_tfvars(
        self,
        deployment: K8sDeployment,
        service: Optional[K8sService] = None,
        namespace: str = "default",
        cpu: str = "256",
        memory: str = "512",
        subnets: List[str] = None,
        security_groups: List[str] = None,
        target_group_arn: str = "",
        health_check_path: str = "/",
    ) -> str:
        """
        Generate Terraform tfvars file content for ECS deployment.
        
        Args:
            deployment: K8sDeployment object
            service: Optional K8sService object
            namespace: Kubernetes namespace
            cpu: Task CPU in ECS units
            memory: Task memory in MiB
            subnets: List of subnet IDs
            security_groups: List of security group IDs
            target_group_arn: Target group ARN for load balancer
            health_check_path: Health check path for ALB
            
        Returns:
            String containing Terraform tfvars file content
        """
        subnets = subnets or []
        security_groups = security_groups or []
        
        # Build tfvars content
        lines = []
        lines.append(f'# Terraform variables for {deployment.name}')
        lines.append(f'namespace = "{namespace}"')
        lines.append(f'service_name = "{deployment.name}"')
        lines.append(f'task_family = "{deployment.name}"')
        lines.append(f'desired_count = {deployment.replicas}')
        lines.append(f'cpu = "{cpu}"')
        lines.append(f'memory = "{memory}"')
        lines.append('')
        
        # Add container configuration
        if deployment.containers:
            container = deployment.containers[0]
            lines.append(f'container_name = "{container.name}"')
            lines.append(f'container_image = "{container.image}"')
            
            if container.ports:
                lines.append(f'container_port = {container.ports[0].container_port}')
            lines.append('')
        
        # Add network configuration
        if subnets:
            lines.append(f'subnets = {json.dumps(subnets)}')
        if security_groups:
            lines.append(f'security_groups = {json.dumps(security_groups)}')
        lines.append('')
        
        # Add load balancer configuration if applicable
        if service and service.service_type == "LoadBalancer":
            lines.append('# Load balancer configuration')
            lines.append('enable_load_balancer = true')
            if target_group_arn:
                lines.append(f'target_group_arn = "{target_group_arn}"')
            lines.append(f'health_check_path = "{health_check_path}"')
            lines.append('')
        
        # Add deployment configuration
        if deployment.strategy and deployment.strategy.rolling_update:
            from specctl_agent.converters import convert_deployment_strategy_k8s_to_ecs
            ecs_config = convert_deployment_strategy_k8s_to_ecs({
                "type": deployment.strategy.type,
                "rollingUpdate": deployment.strategy.rolling_update
            })
            lines.append('# Deployment configuration')
            lines.append(f'maximum_percent = {ecs_config["maximum_percent"]}')
            lines.append(f'minimum_healthy_percent = {ecs_config["minimum_healthy_percent"]}')
            lines.append('')
        
        # Add environment variables
        if deployment.containers and deployment.containers[0].environment:
            lines.append('# Environment variables')
            env_vars = {}
            for env_var in deployment.containers[0].environment:
                if env_var.value:
                    env_vars[env_var.name] = env_var.value
            
            if env_vars:
                lines.append(f'environment_variables = {json.dumps(env_vars, indent=2)}')
                lines.append('')
        
        logger.info(f"Generated Terraform tfvars for deployment '{deployment.name}'")
        
        return '\n'.join(lines)

    def _convert_container(
        self,
        container,
        essential: bool = True
    ) -> Dict[str, Any]:
        """
        Convert Kubernetes container to ECS container definition.
        
        Args:
            container: K8sContainer object
            essential: Whether the container is essential
            
        Returns:
            Dictionary representing ECS container definition
        """
        container_def = {
            "name": container.name,
            "image": container.image,
            "essential": essential,
        }
        
        # Add port mappings
        if container.ports:
            port_mappings = []
            for port in container.ports:
                port_mappings.append({
                    "containerPort": port.container_port,
                    "protocol": port.protocol.lower()
                })
            container_def["portMappings"] = port_mappings
        
        # Add environment variables
        if container.environment:
            environment = []
            secrets = []
            
            for env_var in container.environment:
                if env_var.value is not None:
                    # Regular environment variable
                    environment.append({
                        "name": env_var.name,
                        "value": env_var.value
                    })
                elif env_var.value_from:
                    # Secret reference (SSM parameter)
                    # This is a simplified conversion - in reality, we'd need to
                    # construct the full SSM parameter ARN
                    value_from = env_var.value_from
                    if "configMapKeyRef" in value_from:
                        cm_ref = value_from["configMapKeyRef"]
                        param_name = f"/{cm_ref.get('name', '')}/{cm_ref.get('key', '')}"
                        secrets.append({
                            "name": env_var.name,
                            "valueFrom": param_name
                        })
                    elif "secretKeyRef" in value_from:
                        secret_ref = value_from["secretKeyRef"]
                        param_name = f"/{secret_ref.get('name', '')}/{secret_ref.get('key', '')}"
                        secrets.append({
                            "name": env_var.name,
                            "valueFrom": param_name
                        })
            
            if environment:
                container_def["environment"] = environment
            if secrets:
                container_def["secrets"] = secrets
        
        # Add command if present
        if container.command:
            container_def["command"] = container.command
        
        # Add args as part of command
        if container.args:
            if "command" in container_def:
                container_def["command"].extend(container.args)
            else:
                container_def["command"] = container.args
        
        # Add log configuration (default to awslogs)
        container_def["logConfiguration"] = {
            "logDriver": "awslogs",
            "options": {
                "awslogs-group": f"/ecs/{container.name}",
                "awslogs-region": "us-west-2",
                "awslogs-stream-prefix": "ecs"
            }
        }
        
        return container_def


# ============================================================================
# Convenience functions
# ============================================================================

def generate_task_definition(
    deployment: K8sDeployment,
    task_role_arn: str = "",
    execution_role_arn: str = "",
    cpu: str = "256",
    memory: str = "512",
) -> Dict[str, Any]:
    """
    Generate ECS task definition from Kubernetes Deployment.
    
    Convenience function that creates an ECSGenerator instance and calls
    generate_task_definition.
    
    Args:
        deployment: K8sDeployment object
        task_role_arn: IAM role ARN for task
        execution_role_arn: IAM role ARN for task execution
        cpu: Task CPU in ECS units
        memory: Task memory in MiB
        
    Returns:
        Dictionary representing ECS task definition JSON
    """
    generator = ECSGenerator()
    return generator.generate_task_definition(
        deployment=deployment,
        task_role_arn=task_role_arn,
        execution_role_arn=execution_role_arn,
        cpu=cpu,
        memory=memory,
    )


def generate_service_definition(
    deployment: K8sDeployment,
    service: Optional[K8sService] = None,
    cluster: str = "default",
    subnets: List[str] = None,
    security_groups: List[str] = None,
    target_group_arn: str = "",
    service_registry_arn: str = "",
    health_check_grace_period: int = 0,
) -> Dict[str, Any]:
    """
    Generate ECS service definition from Kubernetes Deployment and Service.
    
    Convenience function that creates an ECSGenerator instance and calls
    generate_service_definition.
    
    Args:
        deployment: K8sDeployment object
        service: Optional K8sService object
        cluster: ECS cluster name
        subnets: List of subnet IDs
        security_groups: List of security group IDs
        target_group_arn: Target group ARN for load balancer
        service_registry_arn: CloudMap service registry ARN
        health_check_grace_period: Health check grace period in seconds
        
    Returns:
        Dictionary representing ECS service definition JSON
    """
    generator = ECSGenerator()
    return generator.generate_service_definition(
        deployment=deployment,
        service=service,
        cluster=cluster,
        subnets=subnets,
        security_groups=security_groups,
        target_group_arn=target_group_arn,
        service_registry_arn=service_registry_arn,
        health_check_grace_period=health_check_grace_period,
    )


def generate_terraform_tfvars(
    deployment: K8sDeployment,
    service: Optional[K8sService] = None,
    namespace: str = "default",
    cpu: str = "256",
    memory: str = "512",
    subnets: List[str] = None,
    security_groups: List[str] = None,
    target_group_arn: str = "",
    health_check_path: str = "/",
) -> str:
    """
    Generate Terraform tfvars file content for ECS deployment.
    
    Convenience function that creates an ECSGenerator instance and calls
    generate_terraform_tfvars.
    
    Args:
        deployment: K8sDeployment object
        service: Optional K8sService object
        namespace: Kubernetes namespace
        cpu: Task CPU in ECS units
        memory: Task memory in MiB
        subnets: List of subnet IDs
        security_groups: List of security group IDs
        target_group_arn: Target group ARN for load balancer
        health_check_path: Health check path for ALB
        
    Returns:
        String containing Terraform tfvars file content
    """
    generator = ECSGenerator()
    return generator.generate_terraform_tfvars(
        deployment=deployment,
        service=service,
        namespace=namespace,
        cpu=cpu,
        memory=memory,
        subnets=subnets,
        security_groups=security_groups,
        target_group_arn=target_group_arn,
        health_check_path=health_check_path,
    )
