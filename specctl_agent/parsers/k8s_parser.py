"""
Kubernetes parser for extracting and transforming Kubernetes resources.

This module provides parsing functionality for Kubernetes resources including
Deployments, Services, ConfigMaps, Secrets, Ingress, ServiceAccounts, and
SecurityGroupPolicies.
"""

import base64
import logging
from typing import Dict, Any, List, Optional, Tuple

from specctl_agent.models import (
    K8sDeployment,
    K8sService,
    K8sConfigMap,
    K8sSecret,
    K8sIngress,
    K8sServiceAccount,
    K8sSecurityGroupPolicy,
    K8sPod,
    K8sContainer,
    K8sPort,
    K8sEnvVar,
    K8sResourceRequirements,
    K8sProbe,
    K8sDeploymentStrategy,
    K8sServicePort,
    K8sIngressRule,
)

logger = logging.getLogger(__name__)


class KubernetesParser:
    """Parser for Kubernetes resource specifications."""

    def parse_deployment(self, spec: Dict[str, Any]) -> K8sDeployment:
        """
        Parse Kubernetes Deployment resource.
        
        Args:
            spec: Kubernetes Deployment specification dictionary
            
        Returns:
            K8sDeployment object with parsed data
        """
        metadata = spec.get("metadata", {})
        spec_data = spec.get("spec", {})
        template = spec_data.get("template", {})
        template_metadata = template.get("metadata", {})
        template_spec = template.get("spec", {})
        
        # Parse containers
        containers = []
        for container_spec in template_spec.get("containers", []):
            containers.append(self._parse_container(container_spec))
        
        # Parse init containers
        init_containers = []
        for init_container_spec in template_spec.get("initContainers", []):
            init_containers.append(self._parse_container(init_container_spec))
        
        # Parse deployment strategy
        strategy = self._parse_deployment_strategy(spec_data.get("strategy", {}))
        
        return K8sDeployment(
            name=metadata.get("name", ""),
            namespace=metadata.get("namespace", "default"),
            replicas=spec_data.get("replicas", 1),
            containers=containers,
            init_containers=init_containers,
            labels=metadata.get("labels", {}),
            pod_labels=template_metadata.get("labels", {}),
            service_account_name=template_spec.get("serviceAccountName", ""),
            strategy=strategy,
            task_tags=metadata.get("labels", {}),
        )

    def parse_service(self, spec: Dict[str, Any]) -> K8sService:
        """
        Parse Kubernetes Service resource.
        
        Args:
            spec: Kubernetes Service specification dictionary
            
        Returns:
            K8sService object with parsed data
        """
        metadata = spec.get("metadata", {})
        spec_data = spec.get("spec", {})
        
        # Parse service ports
        ports = []
        for port_spec in spec_data.get("ports", []):
            ports.append(K8sServicePort(
                name=port_spec.get("name"),
                port=port_spec.get("port", 0),
                target_port=port_spec.get("targetPort"),
                protocol=port_spec.get("protocol", "TCP"),
                node_port=port_spec.get("nodePort"),
            ))
        
        return K8sService(
            name=metadata.get("name", ""),
            namespace=metadata.get("namespace", "default"),
            service_type=spec_data.get("type", "ClusterIP"),
            ports=ports,
            selector=spec_data.get("selector", {}),
            labels=metadata.get("labels", {}),
            annotations=metadata.get("annotations", {}),
        )

    def parse_configmap(self, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse Kubernetes ConfigMap to SSM parameters.
        
        Generates SSM parameter paths formatted as /name/key.
        
        Args:
            spec: Kubernetes ConfigMap specification dictionary
            
        Returns:
            List of SSM parameter dictionaries
        """
        metadata = spec.get("metadata", {})
        name = metadata.get("name", "")
        namespace = metadata.get("namespace", "default")
        data = spec.get("data", {})
        
        ssm_parameters = []
        for key, value in data.items():
            # Format: /name/key
            parameter_name = f"/{name}/{key}"
            ssm_parameters.append({
                "name": parameter_name,
                "value": value,
                "type": "String",
                "namespace": namespace,
                "configmap_name": name,
                "key": key,
            })
        
        return ssm_parameters

    def parse_secret(self, spec: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse Kubernetes Secret to SSM parameters with base64 handling.
        
        Decodes base64-encoded values and generates SSM SecureString parameters.
        
        Args:
            spec: Kubernetes Secret specification dictionary
            
        Returns:
            List of SSM parameter dictionaries
        """
        metadata = spec.get("metadata", {})
        name = metadata.get("name", "")
        namespace = metadata.get("namespace", "default")
        data = spec.get("data", {})
        
        ssm_parameters = []
        for key, encoded_value in data.items():
            # Decode base64 value
            try:
                decoded_value = base64.b64decode(encoded_value).decode("utf-8")
            except Exception as e:
                logger.warning(f"Failed to decode secret {name}/{key}: {e}")
                decoded_value = encoded_value
            
            # Format: /name/key
            parameter_name = f"/{name}/{key}"
            ssm_parameters.append({
                "name": parameter_name,
                "value": decoded_value,
                "type": "SecureString",
                "namespace": namespace,
                "secret_name": name,
                "key": key,
            })
        
        return ssm_parameters

    def parse_ingress(self, spec: Dict[str, Any]) -> K8sIngress:
        """
        Parse Kubernetes Ingress resource.
        
        Args:
            spec: Kubernetes Ingress specification dictionary
            
        Returns:
            K8sIngress object with parsed data
        """
        metadata = spec.get("metadata", {})
        spec_data = spec.get("spec", {})
        
        # Parse ingress rules
        rules = []
        for rule_spec in spec_data.get("rules", []):
            rules.append(K8sIngressRule(
                host=rule_spec.get("host"),
                http=rule_spec.get("http"),
            ))
        
        return K8sIngress(
            name=metadata.get("name", ""),
            namespace=metadata.get("namespace", "default"),
            annotations=metadata.get("annotations", {}),
            rules=rules,
            labels=metadata.get("labels", {}),
        )

    def parse_service_account(self, spec: Dict[str, Any]) -> K8sServiceAccount:
        """
        Parse Kubernetes ServiceAccount resource.
        
        Args:
            spec: Kubernetes ServiceAccount specification dictionary
            
        Returns:
            K8sServiceAccount object with parsed data
        """
        metadata = spec.get("metadata", {})
        
        return K8sServiceAccount(
            name=metadata.get("name", ""),
            namespace=metadata.get("namespace", "default"),
            annotations=metadata.get("annotations", {}),
            labels=metadata.get("labels", {}),
        )

    def parse_security_group_policy(self, spec: Dict[str, Any]) -> K8sSecurityGroupPolicy:
        """
        Parse Kubernetes SecurityGroupPolicy resource.
        
        Args:
            spec: Kubernetes SecurityGroupPolicy specification dictionary
            
        Returns:
            K8sSecurityGroupPolicy object with parsed data
        """
        metadata = spec.get("metadata", {})
        spec_data = spec.get("spec", {})
        
        return K8sSecurityGroupPolicy(
            name=metadata.get("name", ""),
            namespace=metadata.get("namespace", "default"),
            pod_selector=spec_data.get("podSelector", {}),
            service_account_selector=spec_data.get("serviceAccountSelector", {}),
            security_group_ids=spec_data.get("securityGroups", {}).get("groupIds", []),
        )

    def parse_pod(self, spec: Dict[str, Any]) -> K8sPod:
        """
        Parse Kubernetes Pod resource.
        
        Args:
            spec: Kubernetes Pod specification dictionary
            
        Returns:
            K8sPod object with parsed data
        """
        metadata = spec.get("metadata", {})
        spec_data = spec.get("spec", {})
        
        # Parse containers
        containers = []
        for container_spec in spec_data.get("containers", []):
            containers.append(self._parse_container(container_spec))
        
        # Parse init containers
        init_containers = []
        for init_container_spec in spec_data.get("initContainers", []):
            init_containers.append(self._parse_container(init_container_spec))
        
        return K8sPod(
            name=metadata.get("name", ""),
            namespace=metadata.get("namespace", "default"),
            containers=containers,
            init_containers=init_containers,
            labels=metadata.get("labels", {}),
            service_account_name=spec_data.get("serviceAccountName", ""),
        )

    def _parse_container(self, container_spec: Dict[str, Any]) -> K8sContainer:
        """
        Parse container specification.
        
        Args:
            container_spec: Container specification dictionary
            
        Returns:
            K8sContainer object with parsed data
        """
        # Parse ports
        ports = []
        for port_spec in container_spec.get("ports", []):
            ports.append(K8sPort(
                name=port_spec.get("name"),
                container_port=port_spec.get("containerPort", 0),
                protocol=port_spec.get("protocol", "TCP"),
            ))
        
        # Parse environment variables
        environment = []
        for env_spec in container_spec.get("env", []):
            environment.append(K8sEnvVar(
                name=env_spec.get("name", ""),
                value=env_spec.get("value"),
                value_from=env_spec.get("valueFrom"),
            ))
        
        # Parse envFrom
        env_from = container_spec.get("envFrom", [])
        
        # Parse resources
        resources_spec = container_spec.get("resources", {})
        resources = K8sResourceRequirements(
            limits=resources_spec.get("limits", {}),
            requests=resources_spec.get("requests", {}),
        )
        
        # Parse probes
        liveness_probe = None
        if "livenessProbe" in container_spec:
            liveness_probe = self._parse_probe(container_spec["livenessProbe"])
        
        readiness_probe = None
        if "readinessProbe" in container_spec:
            readiness_probe = self._parse_probe(container_spec["readinessProbe"])
        
        return K8sContainer(
            name=container_spec.get("name", ""),
            image=container_spec.get("image", ""),
            ports=ports,
            environment=environment,
            env_from=env_from,
            resources=resources,
            command=container_spec.get("command", []),
            args=container_spec.get("args", []),
            liveness_probe=liveness_probe,
            readiness_probe=readiness_probe,
        )

    def _parse_probe(self, probe_spec: Dict[str, Any]) -> K8sProbe:
        """
        Parse probe specification.
        
        Args:
            probe_spec: Probe specification dictionary
            
        Returns:
            K8sProbe object with parsed data
        """
        return K8sProbe(
            http_get=probe_spec.get("httpGet"),
            exec_command=probe_spec.get("exec", {}).get("command"),
            tcp_socket=probe_spec.get("tcpSocket"),
            initial_delay_seconds=probe_spec.get("initialDelaySeconds", 0),
            period_seconds=probe_spec.get("periodSeconds", 10),
            timeout_seconds=probe_spec.get("timeoutSeconds", 1),
            success_threshold=probe_spec.get("successThreshold", 1),
            failure_threshold=probe_spec.get("failureThreshold", 3),
        )

    def _parse_deployment_strategy(self, strategy_spec: Dict[str, Any]) -> K8sDeploymentStrategy:
        """
        Parse deployment strategy specification.
        
        Args:
            strategy_spec: Deployment strategy specification dictionary
            
        Returns:
            K8sDeploymentStrategy object with parsed data
        """
        return K8sDeploymentStrategy(
            type=strategy_spec.get("type", "RollingUpdate"),
            rolling_update=strategy_spec.get("rollingUpdate"),
        )

    # ========================================================================
    # Service-Deployment Association Logic
    # ========================================================================

    def check_subset(self, selector: Dict[str, str], labels: Dict[str, str]) -> bool:
        """
        Check if selector is a subset of labels.
        
        This helper function determines if all key-value pairs in the selector
        exist in the labels dictionary with matching values.
        
        Args:
            selector: Label selector dictionary
            labels: Pod labels dictionary
            
        Returns:
            True if selector is a subset of labels, False otherwise
        """
        if not selector:
            return False
        
        for key, value in selector.items():
            if key not in labels or labels[key] != value:
                return False
        
        return True

    def associate_svc_to_dep(
        self,
        services: List[K8sService],
        deployments: List[K8sDeployment]
    ) -> Dict[str, List[str]]:
        """
        Associate Kubernetes Services to Deployments using label selectors.
        
        For each service, finds matching deployments where the service's selector
        is a subset of the deployment's pod labels.
        
        Args:
            services: List of K8sService objects
            deployments: List of K8sDeployment objects
            
        Returns:
            Dictionary mapping deployment names to lists of associated service names
        """
        associations = {}
        
        for service in services:
            for deployment in deployments:
                # Check if service selector matches deployment pod labels
                if self.check_subset(service.selector, deployment.pod_labels):
                    # Associate this service with this deployment
                    if deployment.name not in associations:
                        associations[deployment.name] = []
                    associations[deployment.name].append(service.name)
                    
                    logger.debug(
                        f"Associated service '{service.name}' with deployment '{deployment.name}' "
                        f"in namespace '{service.namespace}'"
                    )
        
        # Log warnings for services without matching deployments
        for service in services:
            found = False
            for deployment_services in associations.values():
                if service.name in deployment_services:
                    found = True
                    break
            
            if not found:
                logger.warning(
                    f"Service '{service.name}' in namespace '{service.namespace}' "
                    f"has no matching deployment (headless or redundant service)"
                )
        
        return associations

    def merge_services(
        self,
        services: List[K8sService],
        associations: Dict[str, List[str]]
    ) -> Dict[str, K8sService]:
        """
        Merge multiple services that reference the same deployment.
        
        When multiple services reference the same deployment, this function
        merges them into a single service while preserving all service names
        as labels.
        
        Args:
            services: List of K8sService objects
            associations: Dictionary mapping deployment names to service names
            
        Returns:
            Dictionary mapping deployment names to merged K8sService objects
        """
        merged = {}
        
        for deployment_name, service_names in associations.items():
            if not service_names:
                continue
            
            # Find the first service as the base
            base_service = None
            for service in services:
                if service.name == service_names[0]:
                    base_service = service
                    break
            
            if not base_service:
                continue
            
            # If only one service, use it directly
            if len(service_names) == 1:
                merged[deployment_name] = base_service
                continue
            
            # Merge multiple services
            merged_service = K8sService(
                name=base_service.name,
                namespace=base_service.namespace,
                service_type=base_service.service_type,
                ports=list(base_service.ports),  # Copy ports
                selector=dict(base_service.selector),  # Copy selector
                labels=dict(base_service.labels),  # Copy labels
                annotations=dict(base_service.annotations),  # Copy annotations
            )
            
            # Add all service names as labels
            for service_name in service_names:
                merged_service.labels[f"service-{service_name}"] = "true"
            
            # Merge ports from all services
            for service_name in service_names[1:]:
                for service in services:
                    if service.name == service_name:
                        for port in service.ports:
                            # Check if port already exists
                            port_exists = False
                            for existing_port in merged_service.ports:
                                if existing_port.port == port.port:
                                    port_exists = True
                                    break
                            
                            if not port_exists:
                                merged_service.ports.append(port)
            
            merged[deployment_name] = merged_service
            
            logger.info(
                f"Merged {len(service_names)} services for deployment '{deployment_name}': "
                f"{', '.join(service_names)}"
            )
        
        return merged

    def associate_task_iam_role(
        self,
        deployments: List[K8sDeployment],
        service_accounts: List[K8sServiceAccount]
    ) -> Dict[str, str]:
        """
        Associate IAM roles from ServiceAccounts to Deployments.
        
        Extracts IAM role ARNs from ServiceAccount annotations and associates
        them with deployments that reference those service accounts.
        
        Args:
            deployments: List of K8sDeployment objects
            service_accounts: List of K8sServiceAccount objects
            
        Returns:
            Dictionary mapping deployment names to IAM role ARNs
        """
        iam_roles = {}
        
        # Build a map of service account names to IAM role ARNs
        sa_to_role = {}
        for sa in service_accounts:
            # Look for IAM role annotation
            role_arn = sa.annotations.get("eks.amazonaws.com/role-arn")
            if role_arn:
                sa_to_role[sa.name] = role_arn
        
        # Associate IAM roles with deployments
        for deployment in deployments:
            if deployment.service_account_name and deployment.service_account_name in sa_to_role:
                iam_roles[deployment.name] = sa_to_role[deployment.service_account_name]
                logger.debug(
                    f"Associated IAM role '{sa_to_role[deployment.service_account_name]}' "
                    f"with deployment '{deployment.name}'"
                )
        
        return iam_roles

    def associate_sgp_to_pod(
        self,
        deployments: List[K8sDeployment],
        security_group_policies: List[K8sSecurityGroupPolicy]
    ) -> Dict[str, List[str]]:
        """
        Associate security groups from SecurityGroupPolicies to Deployments.
        
        Matches security group policies to deployments based on pod selectors
        and service account selectors.
        
        Args:
            deployments: List of K8sDeployment objects
            security_group_policies: List of K8sSecurityGroupPolicy objects
            
        Returns:
            Dictionary mapping deployment names to lists of security group IDs
        """
        sg_associations = {}
        
        for sgp in security_group_policies:
            for deployment in deployments:
                matched = False
                
                # Check pod selector match
                if sgp.pod_selector.get("matchLabels"):
                    if self.check_subset(sgp.pod_selector["matchLabels"], deployment.pod_labels):
                        matched = True
                
                # Check service account selector match
                if sgp.service_account_selector.get("matchLabels"):
                    # For service account matching, we need to check if the deployment's
                    # service account would match the selector
                    # This is a simplified check - in reality, we'd need to look up
                    # the service account's labels
                    if deployment.service_account_name:
                        matched = True
                
                if matched:
                    if deployment.name not in sg_associations:
                        sg_associations[deployment.name] = []
                    
                    # Add security group IDs
                    for sg_id in sgp.security_group_ids:
                        if sg_id not in sg_associations[deployment.name]:
                            sg_associations[deployment.name].append(sg_id)
                    
                    logger.debug(
                        f"Associated security groups {sgp.security_group_ids} "
                        f"with deployment '{deployment.name}'"
                    )
        
        return sg_associations

    def handle_named_ports(
        self,
        deployments: List[K8sDeployment],
        services: List[K8sService]
    ) -> Dict[Tuple[str, str], int]:
        """
        Resolve named ports from containers to numeric port values.
        
        Creates a mapping of (container_name, port_name) to numeric port values
        for use in service port resolution.
        
        Args:
            deployments: List of K8sDeployment objects
            services: List of K8sService objects
            
        Returns:
            Dictionary mapping (container_name, port_name) tuples to port numbers
        """
        named_ports = {}
        
        # Build map of named ports from deployments
        for deployment in deployments:
            for container in deployment.containers:
                for port in container.ports:
                    if port.name:
                        key = (container.name, port.name)
                        named_ports[key] = port.container_port
                        logger.debug(
                            f"Registered named port '{port.name}' -> {port.container_port} "
                            f"for container '{container.name}' in deployment '{deployment.name}'"
                        )
        
        # Log warnings for services referencing named ports that don't exist
        for service in services:
            for service_port in service.ports:
                if isinstance(service_port.target_port, str):
                    # This is a named port reference
                    found = False
                    for (container_name, port_name), port_num in named_ports.items():
                        if port_name == service_port.target_port:
                            found = True
                            break
                    
                    if not found:
                        logger.warning(
                            f"Service '{service.name}' references named port "
                            f"'{service_port.target_port}' which was not found in any container"
                        )
        
        return named_ports

    def configure_lb_health_check(
        self,
        deployments: List[K8sDeployment],
        services: List[K8sService]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Configure load balancer health check settings from container probes.
        
        Extracts health check configuration from container liveness probes
        for services with LoadBalancer type.
        
        Args:
            deployments: List of K8sDeployment objects
            services: List of K8sService objects
            
        Returns:
            Dictionary mapping service names to health check configurations
        """
        health_checks = {}
        
        # Build associations first
        associations = self.associate_svc_to_dep(services, deployments)
        
        for service in services:
            if service.service_type != "LoadBalancer":
                continue
            
            # Find the deployment associated with this service
            deployment = None
            for dep_name, service_names in associations.items():
                if service.name in service_names:
                    # Find the deployment object
                    for dep in deployments:
                        if dep.name == dep_name:
                            deployment = dep
                            break
                    break
            
            if not deployment:
                continue
            
            # Extract health check from first container with liveness probe
            for container in deployment.containers:
                if container.liveness_probe and container.liveness_probe.http_get:
                    http_get = container.liveness_probe.http_get
                    
                    health_checks[service.name] = {
                        "path": http_get.get("path", "/"),
                        "port": http_get.get("port", 80),
                        "protocol": http_get.get("scheme", "HTTP"),
                        "interval_seconds": container.liveness_probe.period_seconds,
                        "timeout_seconds": container.liveness_probe.timeout_seconds,
                        "healthy_threshold": container.liveness_probe.success_threshold,
                        "unhealthy_threshold": container.liveness_probe.failure_threshold,
                    }
                    
                    logger.debug(
                        f"Configured health check for service '{service.name}' "
                        f"from container '{container.name}' liveness probe"
                    )
                    break
        
        return health_checks
