"""
Property-based tests for Kubernetes generator.

These tests verify correctness properties for generating Kubernetes resources
using the Hypothesis library for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, settings, HealthCheck
from typing import Dict, Any

from specctl_agent.generators.k8s_generator import KubernetesGenerator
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
    K8sResourceRequirements,
    K8sDeploymentStrategy,
)


# ============================================================================
# Hypothesis Strategies for generating Kubernetes model objects
# ============================================================================

@st.composite
def k8s_port_strategy(draw):
    """Generate K8sPort object."""
    return K8sPort(
        name=draw(st.one_of(st.none(), st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))))),
        container_port=draw(st.integers(min_value=1, max_value=65535)),
        protocol=draw(st.sampled_from(["TCP", "UDP"])),
    )


@st.composite
def k8s_env_var_strategy(draw):
    """Generate K8sEnvVar object."""
    return K8sEnvVar(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Lu", "Nd"), whitelist_characters="_"))),
        value=draw(st.one_of(st.none(), st.text(max_size=50))),
    )


@st.composite
def k8s_container_strategy(draw):
    """Generate K8sContainer object."""
    return K8sContainer(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        image=draw(st.text(min_size=5, max_size=30, alphabet=st.characters(whitelist_categories=("Ll", "Nd"), whitelist_characters="/:.-"))),
        ports=draw(st.lists(k8s_port_strategy(), max_size=3)),
        environment=draw(st.lists(k8s_env_var_strategy(), max_size=5)),
        resources=K8sResourceRequirements(
            limits=draw(st.dictionaries(
                st.sampled_from(["cpu", "memory"]),
                st.sampled_from(["100m", "500m", "1", "2", "512Mi", "1Gi"]),
                max_size=2
            )),
            requests=draw(st.dictionaries(
                st.sampled_from(["cpu", "memory"]),
                st.sampled_from(["100m", "250m", "500m", "256Mi", "512Mi"]),
                max_size=2
            )),
        ),
        command=draw(st.lists(st.text(min_size=1, max_size=20), max_size=3)),
        args=draw(st.lists(st.text(min_size=1, max_size=20), max_size=3)),
    )


@st.composite
def k8s_deployment_strategy_obj(draw):
    """Generate K8sDeploymentStrategy object."""
    return K8sDeploymentStrategy(
        type="RollingUpdate",
        rolling_update=draw(st.one_of(
            st.none(),
            st.fixed_dictionaries({
                "maxUnavailable": st.sampled_from(["25%", "50%", "1"]),
                "maxSurge": st.sampled_from(["25%", "50%", "1"]),
            })
        ))
    )


@st.composite
def k8s_deployment_obj(draw):
    """Generate K8sDeployment object."""
    labels = draw(st.dictionaries(
        st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
        st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
        max_size=3
    ))
    
    return K8sDeployment(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        replicas=draw(st.integers(min_value=1, max_value=10)),
        containers=draw(st.lists(k8s_container_strategy(), min_size=1, max_size=3)),
        init_containers=draw(st.lists(k8s_container_strategy(), max_size=2)),
        labels=labels,
        pod_labels=labels.copy(),
        service_account_name=draw(st.one_of(st.just(""), st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-")))),
        strategy=draw(k8s_deployment_strategy_obj()),
        task_tags=labels.copy(),
    )


@st.composite
def k8s_service_port_strategy(draw):
    """Generate K8sServicePort object."""
    return K8sServicePort(
        name=draw(st.one_of(st.none(), st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))))),
        port=draw(st.integers(min_value=1, max_value=65535)),
        target_port=draw(st.one_of(
            st.integers(min_value=1, max_value=65535),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",)))
        )),
        protocol=draw(st.sampled_from(["TCP", "UDP"])),
    )


@st.composite
def k8s_service_obj(draw):
    """Generate K8sService object."""
    return K8sService(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        service_type=draw(st.sampled_from(["ClusterIP", "LoadBalancer", "NodePort"])),
        ports=draw(st.lists(k8s_service_port_strategy(), min_size=1, max_size=3)),
        selector=draw(st.dictionaries(
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            max_size=3
        )),
        labels=draw(st.dictionaries(
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            max_size=3
        )),
        annotations=draw(st.dictionaries(
            st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="./- ")),
            st.text(max_size=50),
            max_size=3
        )),
    )


@st.composite
def k8s_configmap_obj(draw):
    """Generate K8sConfigMap object."""
    return K8sConfigMap(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        data=draw(st.dictionaries(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters="_-")),
            st.text(max_size=100),
            min_size=1,
            max_size=5
        )),
        labels=draw(st.dictionaries(
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            max_size=3
        )),
    )


@st.composite
def k8s_secret_obj(draw):
    """Generate K8sSecret object."""
    return K8sSecret(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        data=draw(st.dictionaries(
            st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters="_-")),
            st.text(max_size=100),
            min_size=1,
            max_size=5
        )),
        type="Opaque",
        labels=draw(st.dictionaries(
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            max_size=3
        )),
    )


@st.composite
def k8s_ingress_rule_strategy(draw):
    """Generate K8sIngressRule object."""
    return K8sIngressRule(
        host=draw(st.one_of(st.none(), st.text(min_size=5, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters=".-")))),
        http={
            "paths": [{
                "path": draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="/-"))),
                "pathType": draw(st.sampled_from(["Prefix", "Exact"])),
                "backend": {
                    "service": {
                        "name": draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
                        "port": {
                            "number": draw(st.integers(min_value=1, max_value=65535)),
                        }
                    }
                }
            }]
        }
    )


@st.composite
def k8s_ingress_obj(draw):
    """Generate K8sIngress object."""
    return K8sIngress(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        annotations=draw(st.dictionaries(
            st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="./- ")),
            st.text(max_size=50),
            min_size=1,
            max_size=5
        )),
        rules=draw(st.lists(k8s_ingress_rule_strategy(), min_size=1, max_size=2)),
        labels=draw(st.dictionaries(
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            max_size=3
        )),
    )


@st.composite
def k8s_service_account_obj(draw):
    """Generate K8sServiceAccount object."""
    return K8sServiceAccount(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        annotations=draw(st.dictionaries(
            st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="./- ")),
            st.text(max_size=100),
            max_size=3
        )),
        labels=draw(st.dictionaries(
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
            max_size=3
        )),
    )


@st.composite
def k8s_security_group_policy_obj(draw):
    """Generate K8sSecurityGroupPolicy object."""
    return K8sSecurityGroupPolicy(
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"))),
        namespace=draw(st.sampled_from(["default", "kube-system", "test-ns"])),
        pod_selector={
            "matchLabels": draw(st.dictionaries(
                st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
                st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=("Ll",))),
                max_size=3
            ))
        },
        security_group_ids=draw(st.lists(
            st.text(min_size=10, max_size=30, alphabet=st.characters(whitelist_categories=("Ll", "Nd"), whitelist_characters="-")),
            min_size=1,
            max_size=3
        )),
    )


# ============================================================================
# Property Test 17: Ingress field extraction
# ============================================================================

@pytest.mark.property
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(ingress=k8s_ingress_obj())
def test_property_17_ingress_field_extraction(ingress):
    """
    Feature: strands-specctl-agent, Property 17: Ingress field extraction
    
    For any Kubernetes Ingress resource, all ALB configuration fields
    (listener rules, health check paths, target groups) should be extracted
    in the output.
    
    Validates: Requirements 2.11
    """
    generator = KubernetesGenerator()
    
    # Generate Ingress YAML
    ingress_yaml = generator.generate_ingress(ingress)
    
    # Verify all required fields are present
    assert "apiVersion" in ingress_yaml
    assert "kind" in ingress_yaml
    assert ingress_yaml["kind"] == "Ingress"
    assert "metadata" in ingress_yaml
    assert "spec" in ingress_yaml
    
    # Verify metadata fields
    assert ingress_yaml["metadata"]["name"] == ingress.name
    assert ingress_yaml["metadata"]["namespace"] == ingress.namespace
    
    # Verify annotations are extracted
    if ingress.annotations:
        assert "annotations" in ingress_yaml["metadata"]
        for key, value in ingress.annotations.items():
            assert key in ingress_yaml["metadata"]["annotations"]
            assert ingress_yaml["metadata"]["annotations"][key] == value
    
    # Verify labels are extracted
    if ingress.labels:
        assert "labels" in ingress_yaml["metadata"]
        for key, value in ingress.labels.items():
            assert key in ingress_yaml["metadata"]["labels"]
            assert ingress_yaml["metadata"]["labels"][key] == value
    
    # Verify rules are extracted
    assert "rules" in ingress_yaml["spec"]
    assert len(ingress_yaml["spec"]["rules"]) == len(ingress.rules)
    
    # Verify each rule's fields are extracted
    for i, rule in enumerate(ingress.rules):
        yaml_rule = ingress_yaml["spec"]["rules"][i]
        
        # Verify host if present
        if rule.host:
            assert "host" in yaml_rule
            assert yaml_rule["host"] == rule.host
        
        # Verify http paths
        if rule.http:
            assert "http" in yaml_rule
            assert yaml_rule["http"] == rule.http


# ============================================================================
# Property Test 18: Target group to Ingress translation
# ============================================================================

@st.composite
def valid_k8s_name(draw):
    """Generate a valid Kubernetes name (must start and end with alphanumeric, ASCII only)."""
    # Use ASCII lowercase letters and digits only
    alphanumeric = "abcdefghijklmnopqrstuvwxyz0123456789"
    alphanumeric_with_hyphen = alphanumeric + "-"
    
    # Start with alphanumeric
    first = draw(st.text(min_size=1, max_size=1, alphabet=alphanumeric))
    # Middle can have hyphens
    middle = draw(st.text(min_size=0, max_size=18, alphabet=alphanumeric_with_hyphen))
    # End with alphanumeric if middle is not empty
    if middle:
        last = draw(st.text(min_size=1, max_size=1, alphabet=alphanumeric))
        return first + middle + last
    return first


@pytest.mark.property
@settings(max_examples=100, suppress_health_check=[HealthCheck.too_slow])
@given(
    service_name=valid_k8s_name(),
    namespace=st.sampled_from(["default", "kube-system", "test-ns"]),
    target_group_data=st.fixed_dictionaries({
        "target_group_name": st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-")),
        "port": st.integers(min_value=1, max_value=65535),
        "protocol": st.sampled_from(["HTTP", "HTTPS"]),
        "health_check_path": st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="/-")),
        "health_check_interval_seconds": st.integers(min_value=5, max_value=300),
        "health_check_timeout_seconds": st.integers(min_value=2, max_value=60),
        "healthy_threshold_count": st.integers(min_value=2, max_value=10),
        "unhealthy_threshold_count": st.integers(min_value=2, max_value=10),
        "listener_protocol": st.sampled_from(["HTTP", "HTTPS"]),
        "certificate_arn": st.one_of(st.just(""), st.text(min_size=20, max_size=100, alphabet=st.characters(whitelist_categories=("Ll", "Nd"), whitelist_characters="/:- "))),
        "ssl_policy": st.one_of(st.just(""), st.text(min_size=5, max_size=30, alphabet=st.characters(whitelist_categories=("Lu", "Nd"), whitelist_characters="-"))),
    })
)
def test_property_18_target_group_to_ingress_translation(service_name, namespace, target_group_data):
    """
    Feature: strands-specctl-agent, Property 18: Target group to Ingress translation
    
    For any ECS service with target groups, a Kubernetes Ingress resource
    should be generated with ALB annotations.
    
    Validates: Requirements 3.12
    """
    from specctl_agent.parsers.ecs_parser import ECSParser
    
    parser = ECSParser()
    
    # Convert target group data to Ingress
    ingress = parser.ingress_parser(target_group_data, service_name, namespace)
    
    # Verify Ingress was created
    assert ingress is not None
    assert isinstance(ingress, K8sIngress)
    
    # Verify basic fields
    assert ingress.name == f"{service_name}-ingress"
    assert ingress.namespace == namespace
    
    # Verify ALB annotations are present
    assert ingress.annotations is not None
    assert "kubernetes.io/ingress.class" in ingress.annotations
    assert ingress.annotations["kubernetes.io/ingress.class"] == "alb"
    
    # Verify health check path annotation
    assert "alb.ingress.kubernetes.io/healthcheck-path" in ingress.annotations
    assert ingress.annotations["alb.ingress.kubernetes.io/healthcheck-path"] == target_group_data["health_check_path"]
    
    # Verify health check configuration annotations
    if "health_check_interval_seconds" in target_group_data:
        assert "alb.ingress.kubernetes.io/healthcheck-interval-seconds" in ingress.annotations
        assert ingress.annotations["alb.ingress.kubernetes.io/healthcheck-interval-seconds"] == str(target_group_data["health_check_interval_seconds"])
    
    if "health_check_timeout_seconds" in target_group_data:
        assert "alb.ingress.kubernetes.io/healthcheck-timeout-seconds" in ingress.annotations
        assert ingress.annotations["alb.ingress.kubernetes.io/healthcheck-timeout-seconds"] == str(target_group_data["health_check_timeout_seconds"])
    
    # Verify SSL/TLS annotations for HTTPS
    if target_group_data["listener_protocol"] == "HTTPS":
        if target_group_data["certificate_arn"]:
            assert "alb.ingress.kubernetes.io/certificate-arn" in ingress.annotations
            assert ingress.annotations["alb.ingress.kubernetes.io/certificate-arn"] == target_group_data["certificate_arn"]
        
        if target_group_data["ssl_policy"]:
            assert "alb.ingress.kubernetes.io/ssl-policy" in ingress.annotations
            assert ingress.annotations["alb.ingress.kubernetes.io/ssl-policy"] == target_group_data["ssl_policy"]
    
    # Verify rules are created
    assert len(ingress.rules) > 0
    
    # Verify rule points to the correct service
    rule = ingress.rules[0]
    assert rule.http is not None
    assert "paths" in rule.http
    assert len(rule.http["paths"]) > 0
    
    path = rule.http["paths"][0]
    assert path["backend"]["service"]["name"] == service_name
    assert path["backend"]["service"]["port"]["number"] == target_group_data["port"]


# ============================================================================
# Additional unit tests for generator methods
# ============================================================================

@pytest.mark.unit
@given(deployment=k8s_deployment_obj())
def test_generate_deployment_basic(deployment):
    """Test basic deployment generation."""
    generator = KubernetesGenerator()
    deployment_yaml = generator.generate_deployment(deployment)
    
    assert deployment_yaml["kind"] == "Deployment"
    assert deployment_yaml["metadata"]["name"] == deployment.name
    assert deployment_yaml["spec"]["replicas"] == deployment.replicas


@pytest.mark.unit
@given(service=k8s_service_obj())
def test_generate_service_basic(service):
    """Test basic service generation."""
    generator = KubernetesGenerator()
    service_yaml = generator.generate_service(service)
    
    assert service_yaml["kind"] == "Service"
    assert service_yaml["metadata"]["name"] == service.name
    assert service_yaml["spec"]["type"] == service.service_type


@pytest.mark.unit
@given(configmap=k8s_configmap_obj())
def test_generate_configmap_basic(configmap):
    """Test basic configmap generation."""
    generator = KubernetesGenerator()
    configmap_yaml = generator.generate_configmap(configmap)
    
    assert configmap_yaml["kind"] == "ConfigMap"
    assert configmap_yaml["metadata"]["name"] == configmap.name
    assert configmap_yaml["data"] == configmap.data


@pytest.mark.unit
@given(secret=k8s_secret_obj())
def test_generate_secret_basic(secret):
    """Test basic secret generation."""
    generator = KubernetesGenerator()
    secret_yaml = generator.generate_secret(secret)
    
    assert secret_yaml["kind"] == "Secret"
    assert secret_yaml["metadata"]["name"] == secret.name
    assert secret_yaml["data"] == secret.data


@pytest.mark.unit
@given(service_account=k8s_service_account_obj())
def test_generate_service_account_basic(service_account):
    """Test basic service account generation."""
    generator = KubernetesGenerator()
    sa_yaml = generator.generate_service_account(service_account)
    
    assert sa_yaml["kind"] == "ServiceAccount"
    assert sa_yaml["metadata"]["name"] == service_account.name


@pytest.mark.unit
@given(sgp=k8s_security_group_policy_obj())
def test_generate_security_group_policy_basic(sgp):
    """Test basic security group policy generation."""
    generator = KubernetesGenerator()
    sgp_yaml = generator.generate_security_group_policy(sgp)
    
    assert sgp_yaml["kind"] == "SecurityGroupPolicy"
    assert sgp_yaml["metadata"]["name"] == sgp.name
    assert sgp_yaml["spec"]["securityGroups"]["groupIds"] == sgp.security_group_ids
