"""
Property-based tests for ECS generator.

These tests verify correctness properties for ECS task definition, service definition,
and Terraform file generation using the Hypothesis library for property-based testing.
"""

import pytest
import json
from hypothesis import given, strategies as st, settings

from specctl_agent.generators.ecs_generator import (
    ECSGenerator,
    generate_task_definition,
    generate_service_definition,
    generate_terraform_tfvars,
)
from specctl_agent.models import (
    K8sDeployment,
    K8sService,
    K8sContainer,
    K8sPort,
    K8sEnvVar,
    K8sResourceRequirements,
    K8sDeploymentStrategy,
    K8sServicePort,
)


# ============================================================================
# Test Data Generators (Hypothesis Strategies)
# ============================================================================

@st.composite
def k8s_container_strategy(draw, require_ports=False):
    """Generate a valid K8sContainer for testing."""
    name = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(
        whitelist_categories=('Ll', 'Lu', 'Nd'), whitelist_characters='-'
    )))
    image = draw(st.text(min_size=5, max_size=50, alphabet=st.characters(
        whitelist_categories=('Ll', 'Nd'), whitelist_characters='/:.-'
    )))
    
    # Generate ports
    if require_ports:
        num_ports = draw(st.integers(min_value=1, max_value=3))
    else:
        num_ports = draw(st.integers(min_value=0, max_value=3))
    
    ports = []
    for _ in range(num_ports):
        port = K8sPort(
            name=draw(st.one_of(st.none(), st.text(min_size=1, max_size=10))),
            container_port=draw(st.integers(min_value=1, max_value=65535)),
            protocol=draw(st.sampled_from(["TCP", "UDP"]))
        )
        ports.append(port)
    
    # Generate environment variables
    num_env = draw(st.integers(min_value=0, max_value=5))
    environment = []
    for _ in range(num_env):
        env_var = K8sEnvVar(
            name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(
                whitelist_categories=('Lu', 'Nd'), whitelist_characters='_'
            ))),
            value=draw(st.one_of(st.none(), st.text(min_size=0, max_size=50)))
        )
        environment.append(env_var)
    
    return K8sContainer(
        name=name,
        image=image,
        ports=ports,
        environment=environment,
        command=draw(st.lists(st.text(min_size=1, max_size=20), max_size=3)),
        args=draw(st.lists(st.text(min_size=1, max_size=20), max_size=3)),
    )


@st.composite
def k8s_deployment_strategy(draw):
    """Generate a valid K8sDeployment for testing."""
    name = draw(st.text(min_size=1, max_size=30, alphabet=st.characters(
        whitelist_categories=('Ll', 'Nd'), whitelist_characters='-'
    )))
    namespace = draw(st.sampled_from(["default", "production", "staging", "dev"]))
    replicas = draw(st.integers(min_value=1, max_value=10))
    
    # Generate containers
    num_containers = draw(st.integers(min_value=1, max_value=3))
    containers = [draw(k8s_container_strategy()) for _ in range(num_containers)]
    
    # Generate deployment strategy
    max_unavailable = draw(st.integers(min_value=0, max_value=50))
    max_surge = draw(st.integers(min_value=0, max_value=50))
    strategy = K8sDeploymentStrategy(
        type="RollingUpdate",
        rolling_update={
            "maxUnavailable": f"{max_unavailable}%",
            "maxSurge": f"{max_surge}%"
        }
    )
    
    # Generate labels
    num_labels = draw(st.integers(min_value=0, max_value=5))
    labels = {}
    for _ in range(num_labels):
        key = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Ll', 'Nd'), whitelist_characters='-'
        )))
        value = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Ll', 'Nd'), whitelist_characters='-'
        )))
        labels[key] = value
    
    return K8sDeployment(
        name=name,
        namespace=namespace,
        replicas=replicas,
        containers=containers,
        labels=labels,
        task_tags=labels,
        pod_labels=labels,
        strategy=strategy,
    )


@st.composite
def k8s_service_strategy(draw):
    """Generate a valid K8sService for testing."""
    name = draw(st.text(min_size=1, max_size=30, alphabet=st.characters(
        whitelist_categories=('Ll', 'Nd'), whitelist_characters='-'
    )))
    namespace = draw(st.sampled_from(["default", "production", "staging", "dev"]))
    service_type = draw(st.sampled_from(["ClusterIP", "LoadBalancer", "NodePort"]))
    
    # Generate service ports
    num_ports = draw(st.integers(min_value=1, max_value=3))
    ports = []
    for _ in range(num_ports):
        port = K8sServicePort(
            name=draw(st.one_of(st.none(), st.text(min_size=1, max_size=10))),
            port=draw(st.integers(min_value=1, max_value=65535)),
            target_port=draw(st.integers(min_value=1, max_value=65535)),
            protocol=draw(st.sampled_from(["TCP", "UDP"]))
        )
        ports.append(port)
    
    return K8sService(
        name=name,
        namespace=namespace,
        service_type=service_type,
        ports=ports,
    )


# ============================================================================
# Property Test 14: Load balancer type translation
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    service_type=st.sampled_from(["ClusterIP", "LoadBalancer", "NodePort"]),
)
def test_property_14_load_balancer_type_translation(service_type):
    """
    Feature: strands-specctl-agent, Property 14: Load balancer type translation
    
    For any Kubernetes Service with type LoadBalancer, the generated ECS service
    should have load balancer configuration, and for any ECS service with load
    balancers, the generated Kubernetes Service should have type LoadBalancer.
    
    Validates: Requirements 2.10, 3.6
    """
    # For LoadBalancer services, we need containers with ports
    # For other service types, ports are optional
    require_ports = (service_type == "LoadBalancer")
    
    # Create a deployment with appropriate containers
    if require_ports:
        containers = [
            K8sContainer(
                name="web",
                image="nginx:latest",
                ports=[K8sPort(container_port=80, protocol="TCP")],
            )
        ]
    else:
        containers = [
            K8sContainer(
                name="app",
                image="myapp:latest",
                ports=[],
            )
        ]
    
    deployment = K8sDeployment(
        name="test-app",
        namespace="default",
        replicas=2,
        containers=containers,
        strategy=K8sDeploymentStrategy(
            type="RollingUpdate",
            rolling_update={"maxUnavailable": "25%", "maxSurge": "25%"}
        ),
    )
    
    service = K8sService(
        name="test-service",
        namespace="default",
        service_type=service_type,
        ports=[K8sServicePort(port=80, target_port=80)],
    )
    
    generator = ECSGenerator()
    
    # Test K8s to ECS direction
    target_group_arn = "arn:aws:elasticloadbalancing:us-west-2:123456789012:targetgroup/test/abc123"
    
    # Generate ECS service definition
    ecs_service = generator.generate_service_definition(
        deployment=deployment,
        service=service,
        cluster="test-cluster",
        subnets=["subnet-123", "subnet-456"],
        security_groups=["sg-123"],
        target_group_arn=target_group_arn if service_type == "LoadBalancer" else "",
    )
    
    # Verify the property
    if service_type == "LoadBalancer":
        # ECS service should have load balancer configuration
        assert "loadBalancers" in ecs_service, \
            "ECS service should have loadBalancers when K8s service type is LoadBalancer"
        assert len(ecs_service["loadBalancers"]) > 0, \
            "ECS service should have at least one load balancer"
        assert ecs_service["loadBalancers"][0]["targetGroupArn"] == target_group_arn, \
            "Target group ARN should match"
    else:
        # ECS service should not have load balancer configuration
        assert "loadBalancers" not in ecs_service or len(ecs_service.get("loadBalancers", [])) == 0, \
            "ECS service should not have loadBalancers when K8s service type is not LoadBalancer"
    
    # Verify reverse direction (conceptually)
    # If ECS service has load balancers, the corresponding K8s service should be LoadBalancer type
    has_load_balancers = "loadBalancers" in ecs_service and len(ecs_service.get("loadBalancers", [])) > 0
    if has_load_balancers:
        assert service_type == "LoadBalancer", \
            "K8s service type should be LoadBalancer when ECS service has load balancers"


# ============================================================================
# Property Test 26: Terraform file generation
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    deployment=k8s_deployment_strategy(),
    service=k8s_service_strategy(),
)
def test_property_26_terraform_file_generation(deployment, service):
    """
    Feature: strands-specctl-agent, Property 26: Terraform file generation
    
    For any transformation to ECS, Terraform tfvars files should be generated
    with extracted configuration values.
    
    Validates: Requirements 5.1
    """
    generator = ECSGenerator()
    
    # Generate Terraform tfvars
    cpu = "512"
    memory = "1024"
    namespace = deployment.namespace
    subnets = ["subnet-123", "subnet-456"]
    security_groups = ["sg-123", "sg-456"]
    target_group_arn = "arn:aws:elasticloadbalancing:us-west-2:123456789012:targetgroup/test/abc123"
    health_check_path = "/health"
    
    tfvars_content = generator.generate_terraform_tfvars(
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
    
    # Verify tfvars content is a non-empty string
    assert isinstance(tfvars_content, str), "Terraform tfvars should be a string"
    assert len(tfvars_content) > 0, "Terraform tfvars should not be empty"
    
    # Verify essential configuration values are present
    assert f'namespace = "{namespace}"' in tfvars_content, \
        "Terraform tfvars should contain namespace"
    assert f'service_name = "{deployment.name}"' in tfvars_content, \
        "Terraform tfvars should contain service name"
    assert f'task_family = "{deployment.name}"' in tfvars_content, \
        "Terraform tfvars should contain task family"
    assert f'desired_count = {deployment.replicas}' in tfvars_content, \
        "Terraform tfvars should contain desired count"
    assert f'cpu = "{cpu}"' in tfvars_content, \
        "Terraform tfvars should contain CPU"
    assert f'memory = "{memory}"' in tfvars_content, \
        "Terraform tfvars should contain memory"
    
    # Verify container configuration is present
    if deployment.containers:
        container = deployment.containers[0]
        assert f'container_name = "{container.name}"' in tfvars_content, \
            "Terraform tfvars should contain container name"
        assert f'container_image = "{container.image}"' in tfvars_content, \
            "Terraform tfvars should contain container image"
    
    # Verify network configuration is present
    assert 'subnets' in tfvars_content, \
        "Terraform tfvars should contain subnets"
    assert 'security_groups' in tfvars_content, \
        "Terraform tfvars should contain security groups"
    
    # Verify load balancer configuration if service type is LoadBalancer
    if service.service_type == "LoadBalancer":
        assert 'enable_load_balancer = true' in tfvars_content, \
            "Terraform tfvars should enable load balancer for LoadBalancer service type"
        assert f'health_check_path = "{health_check_path}"' in tfvars_content, \
            "Terraform tfvars should contain health check path"
    
    # Verify deployment configuration is present
    if deployment.strategy and deployment.strategy.rolling_update:
        assert 'maximum_percent' in tfvars_content, \
            "Terraform tfvars should contain maximum_percent"
        assert 'minimum_healthy_percent' in tfvars_content, \
            "Terraform tfvars should contain minimum_healthy_percent"


# ============================================================================
# Additional unit tests for specific scenarios
# ============================================================================

def test_task_definition_basic():
    """Test basic task definition generation."""
    deployment = K8sDeployment(
        name="test-app",
        namespace="default",
        replicas=2,
        containers=[
            K8sContainer(
                name="web",
                image="nginx:latest",
                ports=[K8sPort(container_port=80, protocol="TCP")],
            )
        ],
    )
    
    generator = ECSGenerator()
    task_def = generator.generate_task_definition(
        deployment=deployment,
        cpu="256",
        memory="512",
    )
    
    assert task_def["family"] == "test-app"
    assert task_def["cpu"] == "256"
    assert task_def["memory"] == "512"
    assert task_def["networkMode"] == "awsvpc"
    assert "FARGATE" in task_def["requiresCompatibilities"]
    assert len(task_def["containerDefinitions"]) == 1
    assert task_def["containerDefinitions"][0]["name"] == "web"
    assert task_def["containerDefinitions"][0]["image"] == "nginx:latest"


def test_service_definition_with_load_balancer():
    """Test service definition generation with load balancer."""
    deployment = K8sDeployment(
        name="test-app",
        namespace="default",
        replicas=3,
        containers=[
            K8sContainer(
                name="web",
                image="nginx:latest",
                ports=[K8sPort(container_port=80, protocol="TCP")],
            )
        ],
    )
    
    service = K8sService(
        name="test-service",
        namespace="default",
        service_type="LoadBalancer",
        ports=[K8sServicePort(port=80, target_port=80)],
    )
    
    generator = ECSGenerator()
    service_def = generator.generate_service_definition(
        deployment=deployment,
        service=service,
        cluster="test-cluster",
        subnets=["subnet-123"],
        security_groups=["sg-123"],
        target_group_arn="arn:aws:elasticloadbalancing:us-west-2:123456789012:targetgroup/test/abc123",
        health_check_grace_period=60,
    )
    
    assert service_def["serviceName"] == "test-app"
    assert service_def["desiredCount"] == 3
    assert "loadBalancers" in service_def
    assert len(service_def["loadBalancers"]) == 1
    assert service_def["loadBalancers"][0]["containerName"] == "web"
    assert service_def["loadBalancers"][0]["containerPort"] == 80
    assert service_def["healthCheckGracePeriodSeconds"] == 60


def test_service_definition_without_load_balancer():
    """Test service definition generation without load balancer."""
    deployment = K8sDeployment(
        name="test-app",
        namespace="default",
        replicas=2,
        containers=[
            K8sContainer(
                name="web",
                image="nginx:latest",
                ports=[K8sPort(container_port=80, protocol="TCP")],
            )
        ],
    )
    
    service = K8sService(
        name="test-service",
        namespace="default",
        service_type="ClusterIP",
        ports=[K8sServicePort(port=80, target_port=80)],
    )
    
    generator = ECSGenerator()
    service_def = generator.generate_service_definition(
        deployment=deployment,
        service=service,
        cluster="test-cluster",
        subnets=["subnet-123"],
        security_groups=["sg-123"],
    )
    
    assert service_def["serviceName"] == "test-app"
    assert "loadBalancers" not in service_def or len(service_def.get("loadBalancers", [])) == 0


def test_terraform_tfvars_format():
    """Test Terraform tfvars file format."""
    deployment = K8sDeployment(
        name="test-app",
        namespace="production",
        replicas=5,
        containers=[
            K8sContainer(
                name="web",
                image="nginx:1.21",
                ports=[K8sPort(container_port=8080, protocol="TCP")],
                environment=[
                    K8sEnvVar(name="ENV", value="production"),
                    K8sEnvVar(name="DEBUG", value="false"),
                ],
            )
        ],
        strategy=K8sDeploymentStrategy(
            type="RollingUpdate",
            rolling_update={"maxUnavailable": "25%", "maxSurge": "25%"}
        ),
    )
    
    generator = ECSGenerator()
    tfvars = generator.generate_terraform_tfvars(
        deployment=deployment,
        namespace="production",
        cpu="1024",
        memory="2048",
        subnets=["subnet-1", "subnet-2"],
        security_groups=["sg-1"],
    )
    
    # Verify it's valid Terraform syntax (basic check)
    assert 'namespace = "production"' in tfvars
    assert 'service_name = "test-app"' in tfvars
    assert 'desired_count = 5' in tfvars
    assert 'cpu = "1024"' in tfvars
    assert 'memory = "2048"' in tfvars
    assert 'container_name = "web"' in tfvars
    assert 'container_port = 8080' in tfvars
    assert 'maximum_percent = 125' in tfvars
    assert 'minimum_healthy_percent = 75' in tfvars


def test_container_with_secrets():
    """Test container conversion with secrets (SSM parameters)."""
    deployment = K8sDeployment(
        name="test-app",
        namespace="default",
        replicas=1,
        containers=[
            K8sContainer(
                name="app",
                image="myapp:latest",
                environment=[
                    K8sEnvVar(name="REGULAR_VAR", value="value1"),
                    K8sEnvVar(
                        name="SECRET_VAR",
                        value_from={
                            "secretKeyRef": {
                                "name": "my-secret",
                                "key": "password"
                            }
                        }
                    ),
                    K8sEnvVar(
                        name="CONFIG_VAR",
                        value_from={
                            "configMapKeyRef": {
                                "name": "my-config",
                                "key": "config-key"
                            }
                        }
                    ),
                ],
            )
        ],
    )
    
    generator = ECSGenerator()
    task_def = generator.generate_task_definition(deployment=deployment)
    
    container_def = task_def["containerDefinitions"][0]
    
    # Verify environment variables
    assert "environment" in container_def
    env_vars = {env["name"]: env["value"] for env in container_def["environment"]}
    assert "REGULAR_VAR" in env_vars
    assert env_vars["REGULAR_VAR"] == "value1"
    
    # Verify secrets
    assert "secrets" in container_def
    secrets = {secret["name"]: secret["valueFrom"] for secret in container_def["secrets"]}
    assert "SECRET_VAR" in secrets
    assert secrets["SECRET_VAR"] == "/my-secret/password"
    assert "CONFIG_VAR" in secrets
    assert secrets["CONFIG_VAR"] == "/my-config/config-key"


def test_init_containers():
    """Test that init containers are marked as non-essential."""
    deployment = K8sDeployment(
        name="test-app",
        namespace="default",
        replicas=1,
        init_containers=[
            K8sContainer(
                name="init-db",
                image="busybox:latest",
                command=["sh", "-c", "echo initializing"],
            )
        ],
        containers=[
            K8sContainer(
                name="app",
                image="myapp:latest",
            )
        ],
    )
    
    generator = ECSGenerator()
    task_def = generator.generate_task_definition(deployment=deployment)
    
    assert len(task_def["containerDefinitions"]) == 2
    
    # Init container should be first and non-essential
    init_container = task_def["containerDefinitions"][0]
    assert init_container["name"] == "init-db"
    assert init_container["essential"] == False
    
    # Main container should be essential
    main_container = task_def["containerDefinitions"][1]
    assert main_container["name"] == "app"
    assert main_container["essential"] == True
