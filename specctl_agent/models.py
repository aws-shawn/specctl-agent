"""
Data models for container orchestration resources.

This module defines dataclasses for Kubernetes, ECS, and Docker Compose resources
used throughout the transformation process.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any


# ============================================================================
# Kubernetes Resource Models
# ============================================================================

@dataclass
class K8sResourceRequirements:
    """Kubernetes container resource requirements."""
    limits: Dict[str, str] = field(default_factory=dict)
    requests: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sProbe:
    """Kubernetes container probe configuration."""
    http_get: Optional[Dict[str, Any]] = None
    exec_command: Optional[List[str]] = None
    tcp_socket: Optional[Dict[str, Any]] = None
    initial_delay_seconds: int = 0
    period_seconds: int = 10
    timeout_seconds: int = 1
    success_threshold: int = 1
    failure_threshold: int = 3


@dataclass
class K8sPort:
    """Kubernetes container port."""
    name: Optional[str] = None
    container_port: int = 0
    protocol: str = "TCP"


@dataclass
class K8sEnvVar:
    """Kubernetes environment variable."""
    name: str = ""
    value: Optional[str] = None
    value_from: Optional[Dict[str, Any]] = None


@dataclass
class K8sSecret:
    """Kubernetes secret reference."""
    name: str = ""
    key: str = ""


@dataclass
class K8sContainer:
    """Kubernetes container specification."""
    name: str = ""
    image: str = ""
    ports: List[K8sPort] = field(default_factory=list)
    environment: List[K8sEnvVar] = field(default_factory=list)
    secrets: List[K8sSecret] = field(default_factory=list)
    resources: K8sResourceRequirements = field(default_factory=K8sResourceRequirements)
    command: List[str] = field(default_factory=list)
    args: List[str] = field(default_factory=list)
    liveness_probe: Optional[K8sProbe] = None
    readiness_probe: Optional[K8sProbe] = None
    env_from: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class K8sDeploymentStrategy:
    """Kubernetes deployment strategy."""
    type: str = "RollingUpdate"
    rolling_update: Optional[Dict[str, Any]] = None


@dataclass
class K8sDeployment:
    """Kubernetes Deployment resource."""
    name: str = ""
    namespace: str = "default"
    replicas: int = 1
    containers: List[K8sContainer] = field(default_factory=list)
    init_containers: List[K8sContainer] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)
    service_account_name: str = ""
    strategy: K8sDeploymentStrategy = field(default_factory=K8sDeploymentStrategy)
    task_tags: Dict[str, str] = field(default_factory=dict)
    pod_labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sServicePort:
    """Kubernetes service port."""
    name: Optional[str] = None
    port: int = 0
    target_port: Any = None  # Can be int or string (named port)
    protocol: str = "TCP"
    node_port: Optional[int] = None


@dataclass
class K8sService:
    """Kubernetes Service resource."""
    name: str = ""
    namespace: str = "default"
    service_type: str = "ClusterIP"
    ports: List[K8sServicePort] = field(default_factory=list)
    selector: Dict[str, str] = field(default_factory=dict)
    labels: Dict[str, str] = field(default_factory=dict)
    annotations: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sConfigMap:
    """Kubernetes ConfigMap resource."""
    name: str = ""
    namespace: str = "default"
    data: Dict[str, str] = field(default_factory=dict)
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sSecret:
    """Kubernetes Secret resource."""
    name: str = ""
    namespace: str = "default"
    data: Dict[str, str] = field(default_factory=dict)  # base64 encoded values
    type: str = "Opaque"
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sIngressRule:
    """Kubernetes Ingress rule."""
    host: Optional[str] = None
    http: Optional[Dict[str, Any]] = None


@dataclass
class K8sIngress:
    """Kubernetes Ingress resource."""
    name: str = ""
    namespace: str = "default"
    annotations: Dict[str, str] = field(default_factory=dict)
    rules: List[K8sIngressRule] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sServiceAccount:
    """Kubernetes ServiceAccount resource."""
    name: str = ""
    namespace: str = "default"
    annotations: Dict[str, str] = field(default_factory=dict)  # Contains IAM role ARN
    labels: Dict[str, str] = field(default_factory=dict)


@dataclass
class K8sSecurityGroupPolicy:
    """Kubernetes SecurityGroupPolicy resource."""
    name: str = ""
    namespace: str = "default"
    pod_selector: Dict[str, Any] = field(default_factory=dict)
    service_account_selector: Dict[str, Any] = field(default_factory=dict)
    security_group_ids: List[str] = field(default_factory=list)


@dataclass
class K8sPod:
    """Kubernetes Pod specification."""
    name: str = ""
    namespace: str = "default"
    containers: List[K8sContainer] = field(default_factory=list)
    init_containers: List[K8sContainer] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)
    service_account_name: str = ""


# ============================================================================
# ECS Resource Models
# ============================================================================

@dataclass
class ECSPortMapping:
    """ECS container port mapping."""
    container_port: int = 0
    host_port: int = 0
    protocol: str = "tcp"


@dataclass
class ECSEnvironmentVariable:
    """ECS environment variable."""
    name: str = ""
    value: str = ""


@dataclass
class ECSSecret:
    """ECS secret reference (SSM parameter)."""
    name: str = ""
    value_from: str = ""  # SSM parameter ARN


@dataclass
class ECSContainerDependency:
    """ECS container dependency."""
    container_name: str = ""
    condition: str = "START"  # START, COMPLETE, SUCCESS, HEALTHY


@dataclass
class ECSLogConfiguration:
    """ECS log configuration."""
    log_driver: str = "awslogs"
    options: Dict[str, str] = field(default_factory=dict)


@dataclass
class ECSHealthCheck:
    """ECS health check configuration."""
    command: List[str] = field(default_factory=list)
    interval: int = 30
    timeout: int = 5
    retries: int = 3
    start_period: int = 0


@dataclass
class ECSContainer:
    """ECS container definition."""
    name: str = ""
    image: str = ""
    cpu: int = 0  # reservation
    memory: int = 0  # hard limit
    memory_reservation: int = 0  # soft limit
    port_mappings: List[ECSPortMapping] = field(default_factory=list)
    environment: List[ECSEnvironmentVariable] = field(default_factory=list)
    secrets: List[ECSSecret] = field(default_factory=list)
    command: List[str] = field(default_factory=list)
    entry_point: List[str] = field(default_factory=list)
    essential: bool = True
    dependencies: List[ECSContainerDependency] = field(default_factory=list)
    log_configuration: Optional[ECSLogConfiguration] = None
    health_check: Optional[ECSHealthCheck] = None


@dataclass
class ECSTaskDefinition:
    """ECS task definition."""
    family: str = ""
    cpu: str = "256"  # ECS vCPU units as string (256, 512, 1024, etc.)
    memory: str = "512"  # MiB as string
    containers: List[ECSContainer] = field(default_factory=list)
    task_role_arn: str = ""
    execution_role_arn: str = ""
    network_mode: str = "awsvpc"
    requires_compatibilities: List[str] = field(default_factory=lambda: ["FARGATE"])
    tags: List[Dict[str, str]] = field(default_factory=list)


@dataclass
class ECSNetworkConfiguration:
    """ECS network configuration."""
    awsvpc_configuration: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ECSLoadBalancer:
    """ECS load balancer configuration."""
    target_group_arn: str = ""
    container_name: str = ""
    container_port: int = 0


@dataclass
class ECSDeploymentConfiguration:
    """ECS deployment configuration."""
    maximum_percent: int = 200
    minimum_healthy_percent: int = 100
    deployment_circuit_breaker: Optional[Dict[str, Any]] = None


@dataclass
class ECSServiceRegistry:
    """ECS service registry (CloudMap)."""
    registry_arn: str = ""
    port: Optional[int] = None
    container_name: Optional[str] = None
    container_port: Optional[int] = None


@dataclass
class ECSServiceDefinition:
    """ECS service definition."""
    service_name: str = ""
    cluster: str = ""
    task_definition: str = ""
    desired_count: int = 1
    launch_type: str = "FARGATE"
    network_configuration: ECSNetworkConfiguration = field(default_factory=ECSNetworkConfiguration)
    load_balancers: List[ECSLoadBalancer] = field(default_factory=list)
    service_registries: List[ECSServiceRegistry] = field(default_factory=list)
    deployment_configuration: ECSDeploymentConfiguration = field(default_factory=ECSDeploymentConfiguration)
    health_check_grace_period_seconds: int = 0
    tags: List[Dict[str, str]] = field(default_factory=list)
    security_groups: List[str] = field(default_factory=list)
    subnets: List[str] = field(default_factory=list)


@dataclass
class ECSTargetGroup:
    """ECS target group details."""
    target_group_arn: str = ""
    target_group_name: str = ""
    port: int = 0
    protocol: str = "HTTP"
    vpc_id: str = ""
    health_check_path: str = "/"
    health_check_protocol: str = "HTTP"
    health_check_interval_seconds: int = 30
    health_check_timeout_seconds: int = 5
    healthy_threshold_count: int = 2
    unhealthy_threshold_count: int = 2
    matcher: Dict[str, str] = field(default_factory=dict)


@dataclass
class ECSListener:
    """ECS load balancer listener."""
    listener_arn: str = ""
    port: int = 0
    protocol: str = "HTTP"
    ssl_policy: Optional[str] = None
    certificates: List[Dict[str, str]] = field(default_factory=list)
    default_actions: List[Dict[str, Any]] = field(default_factory=list)


# ============================================================================
# Docker Compose Models
# ============================================================================

@dataclass
class DockerComposeBuild:
    """Docker Compose build configuration."""
    context: str = "."
    dockerfile: str = "Dockerfile"
    args: Dict[str, str] = field(default_factory=dict)


@dataclass
class DockerComposeService:
    """Docker Compose service definition."""
    name: str = ""
    image: Optional[str] = None
    build: Optional[DockerComposeBuild] = None
    ports: List[str] = field(default_factory=list)
    environment: Dict[str, str] = field(default_factory=dict)
    env_file: List[str] = field(default_factory=list)
    depends_on: List[str] = field(default_factory=list)
    command: Optional[str] = None
    volumes: List[str] = field(default_factory=list)
    networks: List[str] = field(default_factory=list)
    labels: Dict[str, str] = field(default_factory=dict)


# ============================================================================
# Transformation Context
# ============================================================================

@dataclass
class TransformationContext:
    """Configuration context for transformations."""
    mode: str = ""  # k2e (k8s to ecs), e2k (ecs to k8s), d2k (docker compose to k8s)
    source_path: Optional[str] = None
    output_directory: str = "./output"
    tf_modules_directory: str = "./terraform"
    cluster_name: Optional[str] = None
    region_name: Optional[str] = None
    namespaces: List[str] = field(default_factory=list)
    env_file: Optional[str] = None
    create_security_group_policies: bool = False
    task_definition_filename: str = "task-definition.json"
    service_definition_filename: str = "service-definition.json"
    module_name_mapping: Dict[str, str] = field(default_factory=dict)
