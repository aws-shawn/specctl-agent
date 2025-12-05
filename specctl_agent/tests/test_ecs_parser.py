"""
Property-based tests for ECS parser.

These tests verify correctness properties for ECS to Kubernetes transformations
using the Hypothesis library for property-based testing.
"""

import pytest
import base64
from hypothesis import given, strategies as st, settings

from specctl_agent.parsers.ecs_parser import ECSParser
from specctl_agent.converters.resource_converter import k8s_conform_name


# ============================================================================
# Property Test 13: SSM parameter type mapping
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate SSM parameters with different types
    param_name=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-_/"),
        min_size=3,
        max_size=20
    ).map(lambda x: f"/{x.strip('/')}/key"),
    param_value=st.text(min_size=1, max_size=50),
    param_type=st.sampled_from(["String", "SecureString"])
)
def test_property_13_ssm_parameter_type_mapping(param_name, param_value, param_type):
    """
    Feature: strands-specctl-agent, Property 13: SSM parameter type mapping
    
    For any SSM parameter, if the type is SecureString then a Kubernetes Secret
    should be generated, and if the type is String then a Kubernetes ConfigMap
    should be generated.
    
    Validates: Requirements 3.10, 3.11
    """
    parser = ECSParser()
    
    # Create SSM parameter
    ssm_parameters = [{
        "Name": param_name,
        "Type": param_type,
        "Value": param_value
    }]
    
    # Parse SSM parameters
    resources = parser.ssm_secret_parser(ssm_parameters, namespace="default")
    
    # Verify at least one resource was created
    assert len(resources) > 0, "No resources created from SSM parameter"
    
    # Check resource type based on parameter type
    if param_type == "SecureString":
        # Should create a Secret
        secrets = [r for r in resources if hasattr(r, 'type') and r.type == "Opaque"]
        assert len(secrets) > 0, f"Expected Secret for SecureString parameter, got {[type(r).__name__ for r in resources]}"
        
        # Verify the secret has base64-encoded data
        secret = secrets[0]
        assert len(secret.data) > 0, "Secret should have data"
        
        # Verify data is base64 encoded
        for key, value in secret.data.items():
            try:
                decoded = base64.b64decode(value).decode()
                assert decoded == param_value, "Secret value should match original"
            except Exception as e:
                pytest.fail(f"Secret data should be base64 encoded: {e}")
    else:
        # Should create a ConfigMap
        configmaps = [r for r in resources if not hasattr(r, 'type') or r.type != "Opaque"]
        assert len(configmaps) > 0, f"Expected ConfigMap for String parameter, got {[type(r).__name__ for r in resources]}"
        
        # Verify the configmap has plain text data
        configmap = configmaps[0]
        assert len(configmap.data) > 0, "ConfigMap should have data"
        
        # Verify data is plain text
        for key, value in configmap.data.items():
            assert value == param_value, "ConfigMap value should match original"


# ============================================================================
# Property Test 15: IAM role preservation
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate valid IAM role ARNs
    account_id=st.integers(min_value=100000000000, max_value=999999999999).map(str),
    role_name=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-_"),
        min_size=3,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum() and x[-1].isalnum()),
    family=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-_"),
        min_size=3,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum())
)
def test_property_15_iam_role_preservation(account_id, role_name, family):
    """
    Feature: strands-specctl-agent, Property 15: IAM role preservation
    
    For any Kubernetes ServiceAccount with IAM role annotation, the generated
    ECS task should have the same IAM role ARN, and for any ECS task with
    task role ARN, the generated Kubernetes ServiceAccount should have the
    same IAM role annotation.
    
    Validates: Requirements 2.12, 3.4
    """
    parser = ECSParser()
    
    # Create ECS task definition with IAM role
    task_role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"
    task_def = {
        "family": family,
        "taskRoleArn": task_role_arn,
        "containerDefinitions": [],
        "tags": []
    }
    
    # Extract IAM role and create ServiceAccount
    service_account = parser.get_pod_iam(task_def)
    
    # Verify ServiceAccount was created
    assert service_account is not None, "ServiceAccount should be created when IAM role exists"
    
    # Verify IAM role ARN is preserved in annotations
    assert "eks.amazonaws.com/role-arn" in service_account.annotations, \
        "ServiceAccount should have IAM role annotation"
    assert service_account.annotations["eks.amazonaws.com/role-arn"] == task_role_arn, \
        f"IAM role ARN should be preserved: expected {task_role_arn}, got {service_account.annotations['eks.amazonaws.com/role-arn']}"
    
    # Verify service account name is derived from role name
    expected_sa_name = k8s_conform_name(role_name)
    assert service_account.name == expected_sa_name, \
        f"ServiceAccount name should be derived from role name: expected {expected_sa_name}, got {service_account.name}"


# ============================================================================
# Property Test 21: CloudMap namespace extraction
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate CloudMap namespace in format: namespace.cluster.local
    # Use ASCII alphanumeric to ensure k8s_conform_name produces valid output
    namespace_part=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-",
        min_size=3,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum() and x[-1].isalnum() and k8s_conform_name(x)),
    cluster_part=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-",
        min_size=3,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum()),
    domain_part=st.sampled_from(["local", "internal", "svc"])
)
def test_property_21_cloudmap_namespace_extraction(namespace_part, cluster_part, domain_part):
    """
    Feature: strands-specctl-agent, Property 21: CloudMap namespace extraction
    
    For any CloudMap namespace containing a dot delimiter, the Kubernetes
    namespace should be the substring before the first dot.
    
    Validates: Requirements 3.17
    """
    parser = ECSParser()
    
    # Create CloudMap namespace
    cloudmap_namespace = f"{namespace_part}.{cluster_part}.{domain_part}"
    
    # Extract Kubernetes namespace
    k8s_namespace = parser.namespace_parser(cloudmap_namespace)
    
    # Verify namespace is extracted correctly (first part before dot)
    expected_namespace = k8s_conform_name(namespace_part)
    assert k8s_namespace == expected_namespace, \
        f"Expected namespace {expected_namespace}, got {k8s_namespace}"
    
    # Verify namespace is Kubernetes-compliant
    # Check that all alphabetic characters are lowercase
    assert all(c.islower() or not c.isalpha() for c in k8s_namespace), \
        "Namespace alphabetic characters should be lowercase"
    assert k8s_namespace.replace("-", "").isalnum(), "Namespace should be alphanumeric with hyphens"


# ============================================================================
# Property Test 19: HTTPS listener certificate inclusion
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate certificate ARN
    account_id=st.integers(min_value=100000000000, max_value=999999999999).map(str),
    cert_id=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-"),
        min_size=10,
        max_size=30
    ),
    ssl_policy=st.sampled_from([
        "ELBSecurityPolicy-2016-08",
        "ELBSecurityPolicy-TLS-1-2-2017-01",
        "ELBSecurityPolicy-TLS-1-2-Ext-2018-06"
    ]),
    service_name=st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd"), whitelist_characters="-"),
        min_size=3,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum())
)
def test_property_19_https_listener_certificate_inclusion(account_id, cert_id, ssl_policy, service_name):
    """
    Feature: strands-specctl-agent, Property 19: HTTPS listener certificate inclusion
    
    For any target group listener using HTTPS protocol, the generated Ingress
    annotations should include certificate ARN and SSL policy.
    
    Validates: Requirements 3.14
    """
    parser = ECSParser()
    
    # Create target group data with HTTPS listener
    certificate_arn = f"arn:aws:acm:us-west-2:{account_id}:certificate/{cert_id}"
    target_group_data = {
        "target_group_name": f"{service_name}-tg",
        "port": 443,
        "protocol": "HTTPS",
        "health_check_path": "/health",
        "listener_protocol": "HTTPS",
        "certificate_arn": certificate_arn,
        "ssl_policy": ssl_policy
    }
    
    # Parse to Ingress
    ingress = parser.ingress_parser(target_group_data, service_name, namespace="default")
    
    # Verify Ingress was created
    assert ingress is not None, "Ingress should be created"
    
    # Verify certificate ARN is in annotations
    assert "alb.ingress.kubernetes.io/certificate-arn" in ingress.annotations, \
        "Ingress should have certificate ARN annotation for HTTPS"
    assert ingress.annotations["alb.ingress.kubernetes.io/certificate-arn"] == certificate_arn, \
        f"Certificate ARN should match: expected {certificate_arn}, got {ingress.annotations.get('alb.ingress.kubernetes.io/certificate-arn')}"
    
    # Verify SSL policy is in annotations
    assert "alb.ingress.kubernetes.io/ssl-policy" in ingress.annotations, \
        "Ingress should have SSL policy annotation for HTTPS"
    assert ingress.annotations["alb.ingress.kubernetes.io/ssl-policy"] == ssl_policy, \
        f"SSL policy should match: expected {ssl_policy}, got {ingress.annotations.get('alb.ingress.kubernetes.io/ssl-policy')}"


# ============================================================================
# Property Test 20: Tag to label conversion conformance
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate ECS tags with various characters, using ASCII to ensure valid output
    tag_key=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.@:/",
        min_size=1,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum() and k8s_conform_name(x)),
    tag_value=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.@:/",
        min_size=1,
        max_size=20
    ).filter(lambda x: x and k8s_conform_name(x)),
    family=st.text(
        alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_",
        min_size=3,
        max_size=20
    ).filter(lambda x: x and x[0].isalnum())
)
def test_property_20_tag_to_label_conversion_conformance(tag_key, tag_value, family):
    """
    Feature: strands-specctl-agent, Property 20: Tag to label conversion conformance
    
    For any ECS service tag, the generated Kubernetes label should conform to
    Kubernetes naming requirements (alphanumeric and hyphens only).
    
    Validates: Requirements 3.16
    """
    parser = ECSParser()
    
    # Create ECS task definition with tags
    task_def = {
        "family": family,
        "containerDefinitions": [],
        "tags": [
            {"key": tag_key, "value": tag_value}
        ]
    }
    
    # Parse task definition
    deployment = parser.parse_task_definition(task_def)
    
    # Verify labels were created
    assert len(deployment.labels) > 0, "Labels should be created from tags"
    
    # Verify all label keys and values are Kubernetes-compliant
    for key, value in deployment.labels.items():
        # Keys should be lowercase alphanumeric with hyphens
        # Check that all alphabetic characters are lowercase
        assert all(c.islower() or not c.isalpha() for c in key), \
            f"Label key alphabetic characters should be lowercase: {key}"
        assert key.replace("-", "").isalnum(), \
            f"Label key should be alphanumeric with hyphens only: {key}"
        
        # Values should be lowercase alphanumeric with hyphens
        assert all(c.islower() or not c.isalpha() for c in value), \
            f"Label value alphabetic characters should be lowercase: {value}"
        assert value.replace("-", "").isalnum(), \
            f"Label value should be alphanumeric with hyphens only: {value}"
        
        # Verify no special characters from original tags remain
        assert "@" not in key and "@" not in value, "Special characters should be removed"
        assert ":" not in key and ":" not in value, "Special characters should be removed"
        assert "/" not in key and "/" not in value, "Special characters should be removed"
        assert "." not in key and "." not in value, "Special characters should be removed"


# ============================================================================
# Additional unit tests for edge cases
# ============================================================================

def test_ecs_parser_no_iam_role():
    """Test that no ServiceAccount is created when IAM role is missing."""
    parser = ECSParser()
    task_def = {
        "family": "test-task",
        "containerDefinitions": [],
        "tags": []
    }
    
    service_account = parser.get_pod_iam(task_def)
    assert service_account is None, "No ServiceAccount should be created without IAM role"


def test_ecs_parser_no_security_groups():
    """Test that no SecurityGroupPolicy is created when security groups are missing."""
    parser = ECSParser()
    service_def = {
        "serviceName": "test-service",
        "networkConfiguration": {},
        "tags": []
    }
    
    sgp = parser.get_pod_sgp(service_def)
    assert sgp is None, "No SecurityGroupPolicy should be created without security groups"


def test_namespace_parser_empty():
    """Test namespace parser with empty input."""
    parser = ECSParser()
    namespace = parser.namespace_parser("")
    assert namespace == "default", "Empty CloudMap namespace should return 'default'"


def test_namespace_parser_no_dots():
    """Test namespace parser with no dots."""
    parser = ECSParser()
    namespace = parser.namespace_parser("myapp")
    assert namespace == k8s_conform_name("myapp"), "Single part namespace should be returned as-is"


def test_ssm_parser_invalid_format():
    """Test SSM parser with invalid parameter name format."""
    parser = ECSParser()
    ssm_parameters = [{
        "Name": "invalid-format",  # Missing leading slash and key
        "Type": "String",
        "Value": "test"
    }]
    
    resources = parser.ssm_secret_parser(ssm_parameters)
    # Should log warning and skip invalid parameter
    assert len(resources) == 0, "Invalid parameter format should be skipped"
