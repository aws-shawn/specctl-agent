"""
ECS parser for extracting and transforming ECS resources to Kubernetes format.

This module provides parsing functionality for ECS resources including
task definitions, service definitions, target groups, and CloudMap namespaces.
"""

import logging
from typing import Dict, Any, List, Optional

from specctl_agent.models import (
    K8sDeployment,
    K8sService,
    K8sConfigMap,
    K8sSecret,
    K8sIngress,
    K8sServiceAccount,
    K8sSecurityGroupPolicy,
    K8sContainer,
    K8sPort,
    K8sEnvVar,
    K8sResourceRequirements,
    K8sDeploymentStrategy,
    K8sServicePort,
    K8sIngressRule,
)
from specctl_agent.converters.resource_converter import (
    convert_deployment_strategy_ecs_to_k8s,
    k8s_conform_name,
)

logger = logging.getLogger(__name__)


class ECSParser:
    """Parser for ECS resource specifications."""

    def parse_task_definition(
        self,
        task_def: Dict[str, Any],
        service_def: Optional[Dict[str, Any]] = None
    ) -> K8sDeployment:
        """
        Parse ECS task definition to Kubernetes Deployment.
        
        Args:
            task_def: ECS task definition dictionary
            service_def: Optional ECS service definition for additional context
            
        Returns:
            K8sDeployment object with parsed data
        """
        family = task_def.get("family", "")
        
        # Extract namespace from tags or use default
        namespace = "default"
        tags = task_def.get("tags", [])
        for tag in tags:
            if tag.get("key") == "namespace":
                namespace = tag.get("value", "default")
                break
        
        # Parse containers
        containers = self.get_pod_containers(task_def)
        
        # Extract IAM role
        task_role_arn = task_def.get("taskRoleArn", "")
        service_account_name = ""
        if task_role_arn:
            # Extract role name from ARN
            service_account_name = task_role_arn.split("/")[-1]
        
        # Parse deployment strategy from service definition
        strategy = K8sDeploymentStrategy(type="RollingUpdate")
        replicas = 1
        
        if service_def:
            replicas = service_def.get("desiredCount", 1)
            deployment_config = service_def.get("deploymentConfiguration", {})
            if deployment_config:
                strategy_dict = convert_deployment_strategy_ecs_to_k8s(deployment_config)
                strategy = K8sDeploymentStrategy(
                    type=strategy_dict.get("type", "RollingUpdate"),
                    rolling_update=strategy_dict.get("rollingUpdate")
                )
        
        # Convert tags to labels
        labels = {}
        for tag in tags:
            key = k8s_conform_name(tag.get("key", ""))
            value = k8s_conform_name(tag.get("value", ""))
            if key:
                labels[key] = value
        
        return K8sDeployment(
            name=k8s_conform_name(family),
            namespace=namespace,
            replicas=replicas,
            containers=containers,
            labels=labels,
            pod_labels=labels.copy(),
            service_account_name=service_account_name,
            strategy=strategy,
            task_tags=labels.copy(),
        )

    def parse_service_definition(
        self,
        service_def: Dict[str, Any],
        task_def: Optional[Dict[str, Any]] = None
    ) -> K8sService:
        """
        Parse ECS service definition to Kubernetes Service.
        
        Args:
            service_def: ECS service definition dictionary
            task_def: Optional task definition for port information
            
        Returns:
            K8sService object with parsed data
        """
        service_name = service_def.get("serviceName", "")
        
        # Extract namespace from tags or use default
        namespace = "default"
        tags = service_def.get("tags", [])
        for tag in tags:
            if tag.get("key") == "namespace":
                namespace = tag.get("value", "default")
                break
        
        # Determine service type based on load balancers
        load_balancers = service_def.get("loadBalancers", [])
        service_type = "LoadBalancer" if load_balancers else "ClusterIP"
        
        # Parse service ports from load balancers or task definition
        ports = []
        if load_balancers:
            for lb in load_balancers:
                container_port = lb.get("containerPort", 0)
                if container_port:
                    ports.append(K8sServicePort(
                        name=f"port-{container_port}",
                        port=container_port,
                        target_port=container_port,
                        protocol="TCP",
                    ))
        elif task_def:
            # Extract ports from task definition containers
            for container in task_def.get("containerDefinitions", []):
                for port_mapping in container.get("portMappings", []):
                    container_port = port_mapping.get("containerPort", 0)
                    if container_port:
                        ports.append(K8sServicePort(
                            name=f"port-{container_port}",
                            port=container_port,
                            target_port=container_port,
                            protocol=port_mapping.get("protocol", "tcp").upper(),
                        ))
        
        # Create selector from service name
        selector = {"app": k8s_conform_name(service_name)}
        
        # Convert tags to labels
        labels = {}
        for tag in tags:
            key = k8s_conform_name(tag.get("key", ""))
            value = k8s_conform_name(tag.get("value", ""))
            if key:
                labels[key] = value
        
        return K8sService(
            name=k8s_conform_name(service_name),
            namespace=namespace,
            service_type=service_type,
            ports=ports,
            selector=selector,
            labels=labels,
        )

    def parse_target_group(
        self,
        tg_details: Dict[str, Any],
        listener_details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Parse ECS target group to Ingress configuration data.
        
        Args:
            tg_details: Target group details dictionary
            listener_details: Optional listener details for protocol/port info
            
        Returns:
            Dictionary with ingress configuration data
        """
        tg_name = tg_details.get("TargetGroupName", "")
        port = tg_details.get("Port", 80)
        protocol = tg_details.get("Protocol", "HTTP")
        
        # Extract health check configuration
        health_check_path = tg_details.get("HealthCheckPath", "/")
        health_check_protocol = tg_details.get("HealthCheckProtocol", "HTTP")
        health_check_interval = tg_details.get("HealthCheckIntervalSeconds", 30)
        health_check_timeout = tg_details.get("HealthCheckTimeoutSeconds", 5)
        healthy_threshold = tg_details.get("HealthyThresholdCount", 2)
        unhealthy_threshold = tg_details.get("UnhealthyThresholdCount", 2)
        
        # Extract matcher
        matcher = tg_details.get("Matcher", {})
        
        ingress_data = {
            "target_group_name": tg_name,
            "port": port,
            "protocol": protocol,
            "health_check_path": health_check_path,
            "health_check_protocol": health_check_protocol,
            "health_check_interval_seconds": health_check_interval,
            "health_check_timeout_seconds": health_check_timeout,
            "healthy_threshold_count": healthy_threshold,
            "unhealthy_threshold_count": unhealthy_threshold,
            "matcher": matcher,
        }
        
        # Add listener information if available
        if listener_details:
            ingress_data["listener_port"] = listener_details.get("Port", 80)
            ingress_data["listener_protocol"] = listener_details.get("Protocol", "HTTP")
            
            # Extract SSL/TLS information
            certificates = listener_details.get("Certificates", [])
            if certificates:
                ingress_data["certificate_arn"] = certificates[0].get("CertificateArn", "")
            
            ssl_policy = listener_details.get("SslPolicy")
            if ssl_policy:
                ingress_data["ssl_policy"] = ssl_policy
        
        return ingress_data

    def get_pod_iam(self, task_def: Dict[str, Any]) -> Optional[K8sServiceAccount]:
        """
        Extract IAM role from task definition and create ServiceAccount.
        
        Args:
            task_def: ECS task definition dictionary
            
        Returns:
            K8sServiceAccount object if IAM role exists, None otherwise
        """
        task_role_arn = task_def.get("taskRoleArn", "")
        if not task_role_arn:
            return None
        
        family = task_def.get("family", "")
        
        # Extract namespace from tags
        namespace = "default"
        tags = task_def.get("tags", [])
        for tag in tags:
            if tag.get("key") == "namespace":
                namespace = tag.get("value", "default")
                break
        
        # Extract role name from ARN
        role_name = task_role_arn.split("/")[-1]
        
        return K8sServiceAccount(
            name=k8s_conform_name(role_name),
            namespace=namespace,
            annotations={
                "eks.amazonaws.com/role-arn": task_role_arn
            },
            labels={"app": k8s_conform_name(family)},
        )

    def get_pod_sgp(
        self,
        service_def: Dict[str, Any],
        task_def: Optional[Dict[str, Any]] = None
    ) -> Optional[K8sSecurityGroupPolicy]:
        """
        Extract security groups from service definition and create SecurityGroupPolicy.
        
        Args:
            service_def: ECS service definition dictionary
            task_def: Optional task definition for additional context
            
        Returns:
            K8sSecurityGroupPolicy object if security groups exist, None otherwise
        """
        # Extract security groups from network configuration
        network_config = service_def.get("networkConfiguration", {})
        awsvpc_config = network_config.get("awsvpcConfiguration", {})
        security_groups = awsvpc_config.get("securityGroups", [])
        
        if not security_groups:
            return None
        
        service_name = service_def.get("serviceName", "")
        
        # Extract namespace from tags
        namespace = "default"
        tags = service_def.get("tags", [])
        for tag in tags:
            if tag.get("key") == "namespace":
                namespace = tag.get("value", "default")
                break
        
        # Create pod selector based on service name
        pod_selector = {
            "matchLabels": {
                "app": k8s_conform_name(service_name)
            }
        }
        
        return K8sSecurityGroupPolicy(
            name=f"{k8s_conform_name(service_name)}-sgp",
            namespace=namespace,
            pod_selector=pod_selector,
            security_group_ids=security_groups,
        )

    def get_pod_containers(self, task_def: Dict[str, Any]) -> List[K8sContainer]:
        """
        Convert ECS container definitions to Kubernetes containers.
        
        Args:
            task_def: ECS task definition dictionary
            
        Returns:
            List of K8sContainer objects
        """
        containers = []
        
        for container_def in task_def.get("containerDefinitions", []):
            # Parse ports
            ports = []
            for port_mapping in container_def.get("portMappings", []):
                container_port = port_mapping.get("containerPort", 0)
                protocol = port_mapping.get("protocol", "tcp").upper()
                if container_port:
                    ports.append(K8sPort(
                        container_port=container_port,
                        protocol=protocol,
                    ))
            
            # Parse environment variables
            environment = []
            for env_var in container_def.get("environment", []):
                environment.append(K8sEnvVar(
                    name=env_var.get("name", ""),
                    value=env_var.get("value", ""),
                ))
            
            # Parse secrets (SSM parameters)
            for secret in container_def.get("secrets", []):
                env_name = secret.get("name", "")
                value_from = secret.get("valueFrom", "")
                
                # Create valueFrom reference for SSM parameter
                environment.append(K8sEnvVar(
                    name=env_name,
                    value_from={
                        "secretKeyRef": {
                            "name": "ssm-secret",  # Placeholder
                            "key": env_name,
                        }
                    }
                ))
            
            # Parse resources
            # ECS uses integer values, convert to Kubernetes format
            cpu = container_def.get("cpu", 0)
            memory = container_def.get("memory", 0)
            memory_reservation = container_def.get("memoryReservation", 0)
            
            resources = K8sResourceRequirements()
            if memory:
                resources.limits["memory"] = f"{memory}Mi"
            if cpu:
                # Convert ECS CPU units to Kubernetes CPU
                # 1024 ECS units = 1 Kubernetes CPU
                k8s_cpu = cpu / 1024
                resources.limits["cpu"] = f"{k8s_cpu}"
            
            if memory_reservation:
                resources.requests["memory"] = f"{memory_reservation}Mi"
            if cpu:
                k8s_cpu = cpu / 1024
                resources.requests["cpu"] = f"{k8s_cpu}"
            
            # Parse command
            command = container_def.get("command", [])
            entry_point = container_def.get("entryPoint", [])
            
            containers.append(K8sContainer(
                name=container_def.get("name", ""),
                image=container_def.get("image", ""),
                ports=ports,
                environment=environment,
                resources=resources,
                command=entry_point if entry_point else command,
                args=command if entry_point else [],
            ))
        
        return containers

    def ingress_parser(
        self,
        target_group_data: Dict[str, Any],
        service_name: str,
        namespace: str = "default"
    ) -> K8sIngress:
        """
        Convert target group data to Kubernetes Ingress resource.
        
        Args:
            target_group_data: Target group configuration data
            service_name: Name of the Kubernetes service
            namespace: Kubernetes namespace
            
        Returns:
            K8sIngress object
        """
        tg_name = target_group_data.get("target_group_name", "")
        port = target_group_data.get("port", 80)
        protocol = target_group_data.get("protocol", "HTTP")
        health_check_path = target_group_data.get("health_check_path", "/")
        
        # Build annotations for ALB
        annotations = {
            "kubernetes.io/ingress.class": "alb",
            "alb.ingress.kubernetes.io/scheme": "internet-facing",
            "alb.ingress.kubernetes.io/target-type": "ip",
            "alb.ingress.kubernetes.io/healthcheck-path": health_check_path,
        }
        
        # Add health check configuration
        if "health_check_interval_seconds" in target_group_data:
            annotations["alb.ingress.kubernetes.io/healthcheck-interval-seconds"] = \
                str(target_group_data["health_check_interval_seconds"])
        
        if "health_check_timeout_seconds" in target_group_data:
            annotations["alb.ingress.kubernetes.io/healthcheck-timeout-seconds"] = \
                str(target_group_data["health_check_timeout_seconds"])
        
        if "healthy_threshold_count" in target_group_data:
            annotations["alb.ingress.kubernetes.io/healthy-threshold-count"] = \
                str(target_group_data["healthy_threshold_count"])
        
        if "unhealthy_threshold_count" in target_group_data:
            annotations["alb.ingress.kubernetes.io/unhealthy-threshold-count"] = \
                str(target_group_data["unhealthy_threshold_count"])
        
        # Add SSL/TLS configuration if HTTPS
        listener_protocol = target_group_data.get("listener_protocol", "HTTP")
        if listener_protocol == "HTTPS":
            if "certificate_arn" in target_group_data:
                annotations["alb.ingress.kubernetes.io/certificate-arn"] = \
                    target_group_data["certificate_arn"]
            
            if "ssl_policy" in target_group_data:
                annotations["alb.ingress.kubernetes.io/ssl-policy"] = \
                    target_group_data["ssl_policy"]
        
        # Create ingress rule
        rules = [K8sIngressRule(
            http={
                "paths": [{
                    "path": "/",
                    "pathType": "Prefix",
                    "backend": {
                        "service": {
                            "name": service_name,
                            "port": {
                                "number": port
                            }
                        }
                    }
                }]
            }
        )]
        
        return K8sIngress(
            name=f"{k8s_conform_name(service_name)}-ingress",
            namespace=namespace,
            annotations=annotations,
            rules=rules,
        )

    def ssm_secret_parser(
        self,
        ssm_parameters: List[Dict[str, Any]],
        namespace: str = "default"
    ) -> List[Any]:
        """
        Convert SSM parameters to Kubernetes ConfigMap or Secret resources.
        
        Args:
            ssm_parameters: List of SSM parameter dictionaries
            namespace: Kubernetes namespace
            
        Returns:
            List of K8sConfigMap and K8sSecret objects
        """
        resources = []
        
        # Group parameters by name prefix (before first slash after leading slash)
        configmaps = {}
        secrets = {}
        
        for param in ssm_parameters:
            param_name = param.get("Name", "")
            param_type = param.get("Type", "String")
            param_value = param.get("Value", "")
            
            # Extract resource name and key from parameter name
            # Format: /resource-name/key
            parts = param_name.strip("/").split("/", 1)
            if len(parts) != 2:
                logger.warning(f"Invalid SSM parameter name format: {param_name}")
                continue
            
            resource_name, key = parts
            
            if param_type == "SecureString":
                # Create Secret
                if resource_name not in secrets:
                    secrets[resource_name] = K8sSecret(
                        name=k8s_conform_name(resource_name),
                        namespace=namespace,
                        data={},
                    )
                # Base64 encode the value
                import base64
                encoded_value = base64.b64encode(param_value.encode()).decode()
                secrets[resource_name].data[key] = encoded_value
            else:
                # Create ConfigMap
                if resource_name not in configmaps:
                    configmaps[resource_name] = K8sConfigMap(
                        name=k8s_conform_name(resource_name),
                        namespace=namespace,
                        data={},
                    )
                configmaps[resource_name].data[key] = param_value
        
        resources.extend(configmaps.values())
        resources.extend(secrets.values())
        
        return resources

    def namespace_parser(self, cloudmap_namespace: str) -> str:
        """
        Extract Kubernetes namespace from CloudMap namespace.
        
        CloudMap namespaces typically use format: namespace.cluster.local
        Extract the first part before the dot.
        
        Args:
            cloudmap_namespace: CloudMap namespace string
            
        Returns:
            Kubernetes namespace string
        """
        if not cloudmap_namespace:
            return "default"
        
        # Extract namespace before first dot
        parts = cloudmap_namespace.split(".")
        if parts:
            namespace = parts[0]
            # Ensure it's Kubernetes-compliant
            return k8s_conform_name(namespace)
        
        return "default"
