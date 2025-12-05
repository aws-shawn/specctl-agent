"""
Kubernetes generator for creating Kubernetes resource YAML files.

This module provides functionality to generate Kubernetes resources from parsed
ECS specifications or other sources.
"""

import logging
import base64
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
    K8sServicePort,
    K8sIngressRule,
)

logger = logging.getLogger(__name__)


class KubernetesGenerator:
    """Generator for Kubernetes resources."""

    def generate_deployment(self, deployment: K8sDeployment) -> Dict[str, Any]:
        """
        Generate Kubernetes Deployment YAML from K8sDeployment object.
        
        Args:
            deployment: K8sDeployment object
            
        Returns:
            Dictionary representing Kubernetes Deployment YAML
        """
        # Build container specs
        containers = []
        for container in deployment.containers:
            containers.append(self._convert_container(container))
        
        # Build init container specs if present
        init_containers = []
        for init_container in deployment.init_containers:
            init_containers.append(self._convert_container(init_container))
        
        # Build pod template
        pod_template = {
            "metadata": {
                "labels": deployment.pod_labels if deployment.pod_labels else deployment.labels
            },
            "spec": {
                "containers": containers
            }
        }
        
        # Add init containers if present
        if init_containers:
            pod_template["spec"]["initContainers"] = init_containers
        
        # Add service account if specified
        if deployment.service_account_name:
            pod_template["spec"]["serviceAccountName"] = deployment.service_account_name
        
        # Build deployment spec
        deployment_spec = {
            "replicas": deployment.replicas,
            "selector": {
                "matchLabels": deployment.pod_labels if deployment.pod_labels else deployment.labels
            },
            "template": pod_template
        }
        
        # Add deployment strategy if specified
        if deployment.strategy:
            strategy_dict = {"type": deployment.strategy.type}
            if deployment.strategy.rolling_update:
                strategy_dict["rollingUpdate"] = deployment.strategy.rolling_update
            deployment_spec["strategy"] = strategy_dict
        
        # Build full deployment resource
        deployment_yaml = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": deployment.name,
                "namespace": deployment.namespace,
            },
            "spec": deployment_spec
        }
        
        # Add labels to metadata if present
        if deployment.labels:
            deployment_yaml["metadata"]["labels"] = deployment.labels
        
        logger.info(f"Generated Deployment YAML for '{deployment.name}'")
        
        return deployment_yaml

    def generate_service(self, service: K8sService) -> Dict[str, Any]:
        """
        Generate Kubernetes Service YAML from K8sService object.
        
        Args:
            service: K8sService object
            
        Returns:
            Dictionary representing Kubernetes Service YAML
        """
        # Build service ports
        ports = []
        for port in service.ports:
            port_dict = {
                "port": port.port,
                "targetPort": port.target_port if port.target_port is not None else port.port,
                "protocol": port.protocol
            }
            if port.name:
                port_dict["name"] = port.name
            if port.node_port:
                port_dict["nodePort"] = port.node_port
            ports.append(port_dict)
        
        # Build service spec
        service_spec = {
            "type": service.service_type,
            "selector": service.selector,
            "ports": ports
        }
        
        # Build full service resource
        service_yaml = {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": service.name,
                "namespace": service.namespace,
            },
            "spec": service_spec
        }
        
        # Add labels to metadata if present
        if service.labels:
            service_yaml["metadata"]["labels"] = service.labels
        
        # Add annotations if present
        if service.annotations:
            service_yaml["metadata"]["annotations"] = service.annotations
        
        logger.info(f"Generated Service YAML for '{service.name}'")
        
        return service_yaml

    def generate_configmap(self, configmap: K8sConfigMap) -> Dict[str, Any]:
        """
        Generate Kubernetes ConfigMap YAML from K8sConfigMap object.
        
        Args:
            configmap: K8sConfigMap object
            
        Returns:
            Dictionary representing Kubernetes ConfigMap YAML
        """
        configmap_yaml = {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {
                "name": configmap.name,
                "namespace": configmap.namespace,
            },
            "data": configmap.data
        }
        
        # Add labels to metadata if present
        if configmap.labels:
            configmap_yaml["metadata"]["labels"] = configmap.labels
        
        logger.info(f"Generated ConfigMap YAML for '{configmap.name}'")
        
        return configmap_yaml

    def generate_secret(self, secret: K8sSecret) -> Dict[str, Any]:
        """
        Generate Kubernetes Secret YAML from K8sSecret object.
        
        Args:
            secret: K8sSecret object
            
        Returns:
            Dictionary representing Kubernetes Secret YAML
        """
        secret_yaml = {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {
                "name": secret.name,
                "namespace": secret.namespace,
            },
            "type": secret.type,
            "data": secret.data
        }
        
        # Add labels to metadata if present
        if secret.labels:
            secret_yaml["metadata"]["labels"] = secret.labels
        
        logger.info(f"Generated Secret YAML for '{secret.name}'")
        
        return secret_yaml

    def generate_ingress(self, ingress: K8sIngress) -> Dict[str, Any]:
        """
        Generate Kubernetes Ingress YAML from K8sIngress object.
        
        Args:
            ingress: K8sIngress object
            
        Returns:
            Dictionary representing Kubernetes Ingress YAML
        """
        # Build ingress rules
        rules = []
        for rule in ingress.rules:
            rule_dict = {}
            if rule.host:
                rule_dict["host"] = rule.host
            if rule.http:
                rule_dict["http"] = rule.http
            rules.append(rule_dict)
        
        # Build ingress spec
        ingress_spec = {
            "rules": rules
        }
        
        # Build full ingress resource
        ingress_yaml = {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {
                "name": ingress.name,
                "namespace": ingress.namespace,
            },
            "spec": ingress_spec
        }
        
        # Add annotations if present
        if ingress.annotations:
            ingress_yaml["metadata"]["annotations"] = ingress.annotations
        
        # Add labels to metadata if present
        if ingress.labels:
            ingress_yaml["metadata"]["labels"] = ingress.labels
        
        logger.info(f"Generated Ingress YAML for '{ingress.name}'")
        
        return ingress_yaml

    def generate_service_account(self, service_account: K8sServiceAccount) -> Dict[str, Any]:
        """
        Generate Kubernetes ServiceAccount YAML from K8sServiceAccount object.
        
        Args:
            service_account: K8sServiceAccount object
            
        Returns:
            Dictionary representing Kubernetes ServiceAccount YAML
        """
        service_account_yaml = {
            "apiVersion": "v1",
            "kind": "ServiceAccount",
            "metadata": {
                "name": service_account.name,
                "namespace": service_account.namespace,
            }
        }
        
        # Add annotations if present (e.g., IAM role ARN)
        if service_account.annotations:
            service_account_yaml["metadata"]["annotations"] = service_account.annotations
        
        # Add labels to metadata if present
        if service_account.labels:
            service_account_yaml["metadata"]["labels"] = service_account.labels
        
        logger.info(f"Generated ServiceAccount YAML for '{service_account.name}'")
        
        return service_account_yaml

    def generate_security_group_policy(
        self,
        sgp: K8sSecurityGroupPolicy
    ) -> Dict[str, Any]:
        """
        Generate Kubernetes SecurityGroupPolicy YAML from K8sSecurityGroupPolicy object.
        
        Args:
            sgp: K8sSecurityGroupPolicy object
            
        Returns:
            Dictionary representing Kubernetes SecurityGroupPolicy YAML
        """
        sgp_spec = {
            "securityGroups": {
                "groupIds": sgp.security_group_ids
            }
        }
        
        # Add pod selector if present
        if sgp.pod_selector:
            sgp_spec["podSelector"] = sgp.pod_selector
        
        # Add service account selector if present
        if sgp.service_account_selector:
            sgp_spec["serviceAccountSelector"] = sgp.service_account_selector
        
        # Build full SecurityGroupPolicy resource
        sgp_yaml = {
            "apiVersion": "vpcresources.k8s.aws/v1beta1",
            "kind": "SecurityGroupPolicy",
            "metadata": {
                "name": sgp.name,
                "namespace": sgp.namespace,
            },
            "spec": sgp_spec
        }
        
        logger.info(f"Generated SecurityGroupPolicy YAML for '{sgp.name}'")
        
        return sgp_yaml

    def _convert_container(self, container: K8sContainer) -> Dict[str, Any]:
        """
        Convert K8sContainer to Kubernetes container spec dictionary.
        
        Args:
            container: K8sContainer object
            
        Returns:
            Dictionary representing Kubernetes container spec
        """
        container_spec = {
            "name": container.name,
            "image": container.image,
        }
        
        # Add ports if present
        if container.ports:
            ports = []
            for port in container.ports:
                port_dict = {
                    "containerPort": port.container_port,
                    "protocol": port.protocol
                }
                if port.name:
                    port_dict["name"] = port.name
                ports.append(port_dict)
            container_spec["ports"] = ports
        
        # Add environment variables if present
        if container.environment:
            env = []
            for env_var in container.environment:
                env_dict = {"name": env_var.name}
                if env_var.value is not None:
                    env_dict["value"] = env_var.value
                elif env_var.value_from:
                    env_dict["valueFrom"] = env_var.value_from
                env.append(env_dict)
            container_spec["env"] = env
        
        # Add envFrom if present
        if container.env_from:
            container_spec["envFrom"] = container.env_from
        
        # Add resources if present
        if container.resources:
            resources = {}
            if container.resources.limits:
                resources["limits"] = container.resources.limits
            if container.resources.requests:
                resources["requests"] = container.resources.requests
            if resources:
                container_spec["resources"] = resources
        
        # Add command if present
        if container.command:
            container_spec["command"] = container.command
        
        # Add args if present
        if container.args:
            container_spec["args"] = container.args
        
        # Add liveness probe if present
        if container.liveness_probe:
            container_spec["livenessProbe"] = self._convert_probe(container.liveness_probe)
        
        # Add readiness probe if present
        if container.readiness_probe:
            container_spec["readinessProbe"] = self._convert_probe(container.readiness_probe)
        
        return container_spec

    def _convert_probe(self, probe) -> Dict[str, Any]:
        """
        Convert K8sProbe to Kubernetes probe spec dictionary.
        
        Args:
            probe: K8sProbe object
            
        Returns:
            Dictionary representing Kubernetes probe spec
        """
        probe_spec = {}
        
        if probe.http_get:
            probe_spec["httpGet"] = probe.http_get
        elif probe.exec_command:
            probe_spec["exec"] = {"command": probe.exec_command}
        elif probe.tcp_socket:
            probe_spec["tcpSocket"] = probe.tcp_socket
        
        if probe.initial_delay_seconds:
            probe_spec["initialDelaySeconds"] = probe.initial_delay_seconds
        if probe.period_seconds:
            probe_spec["periodSeconds"] = probe.period_seconds
        if probe.timeout_seconds:
            probe_spec["timeoutSeconds"] = probe.timeout_seconds
        if probe.success_threshold:
            probe_spec["successThreshold"] = probe.success_threshold
        if probe.failure_threshold:
            probe_spec["failureThreshold"] = probe.failure_threshold
        
        return probe_spec


# ============================================================================
# Convenience functions
# ============================================================================

def generate_deployment(deployment: K8sDeployment) -> Dict[str, Any]:
    """
    Generate Kubernetes Deployment YAML from K8sDeployment object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_deployment.
    
    Args:
        deployment: K8sDeployment object
        
    Returns:
        Dictionary representing Kubernetes Deployment YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_deployment(deployment)


def generate_service(service: K8sService) -> Dict[str, Any]:
    """
    Generate Kubernetes Service YAML from K8sService object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_service.
    
    Args:
        service: K8sService object
        
    Returns:
        Dictionary representing Kubernetes Service YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_service(service)


def generate_configmap(configmap: K8sConfigMap) -> Dict[str, Any]:
    """
    Generate Kubernetes ConfigMap YAML from K8sConfigMap object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_configmap.
    
    Args:
        configmap: K8sConfigMap object
        
    Returns:
        Dictionary representing Kubernetes ConfigMap YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_configmap(configmap)


def generate_secret(secret: K8sSecret) -> Dict[str, Any]:
    """
    Generate Kubernetes Secret YAML from K8sSecret object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_secret.
    
    Args:
        secret: K8sSecret object
        
    Returns:
        Dictionary representing Kubernetes Secret YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_secret(secret)


def generate_ingress(ingress: K8sIngress) -> Dict[str, Any]:
    """
    Generate Kubernetes Ingress YAML from K8sIngress object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_ingress.
    
    Args:
        ingress: K8sIngress object
        
    Returns:
        Dictionary representing Kubernetes Ingress YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_ingress(ingress)


def generate_service_account(service_account: K8sServiceAccount) -> Dict[str, Any]:
    """
    Generate Kubernetes ServiceAccount YAML from K8sServiceAccount object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_service_account.
    
    Args:
        service_account: K8sServiceAccount object
        
    Returns:
        Dictionary representing Kubernetes ServiceAccount YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_service_account(service_account)


def generate_security_group_policy(sgp: K8sSecurityGroupPolicy) -> Dict[str, Any]:
    """
    Generate Kubernetes SecurityGroupPolicy YAML from K8sSecurityGroupPolicy object.
    
    Convenience function that creates a KubernetesGenerator instance and calls
    generate_security_group_policy.
    
    Args:
        sgp: K8sSecurityGroupPolicy object
        
    Returns:
        Dictionary representing Kubernetes SecurityGroupPolicy YAML
    """
    generator = KubernetesGenerator()
    return generator.generate_security_group_policy(sgp)
