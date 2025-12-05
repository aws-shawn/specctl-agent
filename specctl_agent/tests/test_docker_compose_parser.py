"""
Property-based tests for Docker Compose parser.

These tests verify correctness properties for parsing Docker Compose services
using the Hypothesis library for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume, HealthCheck
from typing import Dict, Any

from specctl_agent.parsers import DockerComposeParser
from specctl_agent.models import DockerComposeService


# ============================================================================
# Hypothesis Strategies for generating Docker Compose services
# ============================================================================

@st.composite
def docker_compose_service_spec(draw):
    """Generate Docker Compose service specification."""
    # Generate image or build (or both)
    has_image = draw(st.booleans())
    has_build = draw(st.booleans())
    
    # Ensure at least one is present
    if not has_image and not has_build:
        has_image = True
    
    spec = {}
    
    if has_image:
        spec["image"] = draw(st.text(
            min_size=5,
            max_size=50,
            alphabet=st.characters(whitelist_categories=("Ll", "Nd"), whitelist_characters="/:.-_")
        ))
    
    if has_build:
        build_type = draw(st.sampled_from(["string", "dict"]))
        if build_type == "string":
            spec["build"] = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="./-")))
        else:
            spec["build"] = {
                "context": draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="./-"))),
                "dockerfile": draw(st.sampled_from(["Dockerfile", "Dockerfile.prod", "Dockerfile.dev"])),
            }
    
    # Generate ports
    spec["ports"] = draw(st.lists(
        st.one_of(
            st.text(min_size=1, max_size=15, alphabet=st.characters(whitelist_categories=("Nd",), whitelist_characters=":")),
            st.fixed_dictionaries({
                "target": st.integers(min_value=1, max_value=65535),
                "published": st.integers(min_value=1, max_value=65535),
            })
        ),
        max_size=5
    ))
    
    # Generate environment variables (dict format)
    spec["environment"] = draw(st.dictionaries(
        st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Lu", "Nd"), whitelist_characters="_")),
        st.one_of(
            st.none(),
            st.text(max_size=50, alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters="/:.-_ "))
        ),
        max_size=5
    ))
    
    # Generate depends_on
    spec["depends_on"] = draw(st.lists(
        st.text(min_size=1, max_size=15, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-")),
        max_size=3
    ))
    
    # Generate command
    has_command = draw(st.booleans())
    if has_command:
        spec["command"] = draw(st.one_of(
            st.text(min_size=1, max_size=50),
            st.lists(st.text(min_size=1, max_size=20), min_size=1, max_size=5)
        ))
    
    # Generate volumes
    spec["volumes"] = draw(st.lists(
        st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll", "Nd"), whitelist_characters="/:.-_")),
        max_size=3
    ))
    
    # Generate labels (dict format)
    spec["labels"] = draw(st.dictionaries(
        st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters=".-")),
        st.text(min_size=1, max_size=30),
        max_size=3
    ))
    
    return spec


# ============================================================================
# Property-Based Tests
# ============================================================================

@settings(max_examples=100, deadline=None)
@given(
    service_name=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-")),
    service_spec=docker_compose_service_spec()
)
def test_property_22_docker_compose_field_parsing(service_name, service_spec):
    """
    Feature: strands-specctl-agent, Property 22: Docker Compose field parsing
    
    For any Docker Compose service definition, all fields (image, ports, environment, build)
    should be parsed and present in the output.
    
    Validates: Requirements 4.1
    """
    # Create parser
    parser = DockerComposeParser()
    
    # Parse service
    parsed_service = parser.parse_service(service_name, service_spec)
    
    # Verify service name is preserved
    assert parsed_service.name == service_name
    
    # Verify image field
    if "image" in service_spec:
        assert parsed_service.image is not None
        # Image should be present (may be substituted but should exist)
        assert isinstance(parsed_service.image, str)
    
    # Verify build field
    if "build" in service_spec:
        assert parsed_service.build is not None
        assert parsed_service.build.context is not None
    
    # Verify ports field
    assert parsed_service.ports is not None
    assert isinstance(parsed_service.ports, list)
    # Number of parsed ports should match or be close to input
    # (some invalid ports might be filtered)
    assert len(parsed_service.ports) <= len(service_spec.get("ports", []))
    
    # Verify environment field
    assert parsed_service.environment is not None
    assert isinstance(parsed_service.environment, dict)
    # All environment keys from spec should be in parsed output
    for key in service_spec.get("environment", {}).keys():
        assert key in parsed_service.environment
    
    # Verify depends_on field
    assert parsed_service.depends_on is not None
    assert isinstance(parsed_service.depends_on, list)
    assert set(parsed_service.depends_on) == set(service_spec.get("depends_on", []))
    
    # Verify command field
    if "command" in service_spec:
        assert parsed_service.command is not None
    
    # Verify volumes field
    assert parsed_service.volumes is not None
    assert isinstance(parsed_service.volumes, list)
    assert parsed_service.volumes == service_spec.get("volumes", [])
    
    # Verify labels field
    assert parsed_service.labels is not None
    assert isinstance(parsed_service.labels, dict)
    # All label keys from spec should be in parsed output
    for key in service_spec.get("labels", {}).keys():
        assert key in parsed_service.labels


# ============================================================================
# Unit Tests for specific scenarios
# ============================================================================

def test_parse_service_with_image():
    """Test parsing service with image."""
    parser = DockerComposeParser()
    spec = {
        "image": "nginx:latest",
        "ports": ["80:80"],
        "environment": {"ENV": "prod"},
    }
    
    service = parser.parse_service("web", spec)
    
    assert service.name == "web"
    assert service.image == "nginx:latest"
    assert len(service.ports) == 1
    assert service.environment["ENV"] == "prod"


def test_parse_service_with_build_string():
    """Test parsing service with build as string."""
    parser = DockerComposeParser()
    spec = {
        "build": "./app",
        "ports": ["8080:8080"],
    }
    
    service = parser.parse_service("app", spec)
    
    assert service.name == "app"
    assert service.build is not None
    assert service.build.context == "./app"


def test_parse_service_with_build_dict():
    """Test parsing service with build as dictionary."""
    parser = DockerComposeParser()
    spec = {
        "build": {
            "context": "./app",
            "dockerfile": "Dockerfile.prod",
        },
        "ports": ["8080:8080"],
    }
    
    service = parser.parse_service("app", spec)
    
    assert service.name == "app"
    assert service.build is not None
    assert service.build.context == "./app"
    assert service.build.dockerfile == "Dockerfile.prod"


def test_parse_service_missing_image_and_build():
    """Test parsing service without image or build logs error."""
    parser = DockerComposeParser()
    spec = {
        "ports": ["8080:8080"],
    }
    
    # Should not raise exception, but should log error
    service = parser.parse_service("app", spec)
    
    assert service.name == "app"
    assert service.image is None
    assert service.build is None


def test_parse_service_with_env_list():
    """Test parsing service with environment as list."""
    parser = DockerComposeParser(env_vars={"EXTERNAL_VAR": "external_value"})
    spec = {
        "image": "nginx:latest",
        "environment": [
            "KEY1=value1",
            "KEY2=value2",
            "EXTERNAL_VAR",
        ],
    }
    
    service = parser.parse_service("web", spec)
    
    assert service.environment["KEY1"] == "value1"
    assert service.environment["KEY2"] == "value2"
    assert service.environment["EXTERNAL_VAR"] == "external_value"


def test_parse_service_with_depends_on_dict():
    """Test parsing service with depends_on as dictionary."""
    parser = DockerComposeParser()
    spec = {
        "image": "nginx:latest",
        "depends_on": {
            "db": {"condition": "service_healthy"},
            "redis": {"condition": "service_started"},
        },
    }
    
    service = parser.parse_service("web", spec)
    
    assert set(service.depends_on) == {"db", "redis"}


def test_parse_service_with_labels_list():
    """Test parsing service with labels as list."""
    parser = DockerComposeParser()
    spec = {
        "image": "nginx:latest",
        "labels": [
            "com.example.description=Web service",
            "com.example.version=1.0",
        ],
    }
    
    service = parser.parse_service("web", spec)
    
    assert service.labels["com.example.description"] == "Web service"
    assert service.labels["com.example.version"] == "1.0"



@st.composite
def valid_env_var_name(draw):
    """Generate valid environment variable name (starts with letter or underscore)."""
    # First character must be ASCII letter or underscore
    first_char = draw(st.sampled_from(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ_")))
    # Remaining characters can be ASCII letters, digits, or underscores
    rest = draw(st.text(
        min_size=0,
        max_size=19,
        alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_"
    ))
    return first_char + rest


@settings(max_examples=100, deadline=None)
@given(
    env_vars=st.dictionaries(
        valid_env_var_name(),
        st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters="/:.-_ ")),
        min_size=1,
        max_size=5
    ),
    var_name=valid_env_var_name()
)
def test_property_23_environment_variable_substitution(env_vars, var_name):
    """
    Feature: strands-specctl-agent, Property 23: Environment variable substitution
    
    For any Docker Compose environment variable referencing an external value,
    if the value exists in the environment file, it should be substituted in the output.
    
    Validates: Requirements 4.3
    """
    # Ensure var_name is in env_vars
    if var_name not in env_vars:
        env_vars[var_name] = "test_value"
    
    # Create parser with environment variables
    parser = DockerComposeParser(env_vars=env_vars)
    
    # Test ${VAR} syntax
    value_with_braces = f"prefix-${{{var_name}}}-suffix"
    result_braces = parser.substitute_env_vars(value_with_braces)
    expected_braces = f"prefix-{env_vars[var_name]}-suffix"
    assert result_braces == expected_braces, f"Expected {expected_braces}, got {result_braces}"
    
    # Test $VAR syntax
    value_simple = f"prefix-${var_name}-suffix"
    result_simple = parser.substitute_env_vars(value_simple)
    expected_simple = f"prefix-{env_vars[var_name]}-suffix"
    assert result_simple == expected_simple, f"Expected {expected_simple}, got {result_simple}"
    
    # Test multiple substitutions
    if len(env_vars) >= 2:
        var_names = list(env_vars.keys())[:2]
        value_multiple = f"${{{var_names[0]}}}-${{{var_names[1]}}}"
        result_multiple = parser.substitute_env_vars(value_multiple)
        expected_multiple = f"{env_vars[var_names[0]]}-{env_vars[var_names[1]]}"
        assert result_multiple == expected_multiple
    
    # Test that substitution happens in service parsing
    spec = {
        "image": f"myapp:${{{var_name}}}",
        "environment": {
            "KEY": f"value-${{{var_name}}}"
        }
    }
    
    service = parser.parse_service("test", spec)
    
    # Verify image substitution
    assert env_vars[var_name] in service.image
    
    # Verify environment variable substitution
    assert env_vars[var_name] in service.environment["KEY"]


def test_substitute_env_vars_with_default():
    """Test environment variable substitution with default values."""
    parser = DockerComposeParser(env_vars={"EXISTING": "exists"})
    
    # Test with existing variable
    result = parser.substitute_env_vars("${EXISTING:-default}")
    assert result == "exists"
    
    # Test with missing variable and default
    result = parser.substitute_env_vars("${MISSING:-default_value}")
    assert result == "default_value"
    
    # Test with missing variable and empty default
    result = parser.substitute_env_vars("${MISSING:-}")
    assert result == ""


def test_substitute_env_vars_missing_variable():
    """Test environment variable substitution with missing variables."""
    parser = DockerComposeParser(env_vars={})
    
    # Test ${VAR} syntax - should return empty string and log warning
    result = parser.substitute_env_vars("${MISSING}")
    assert result == ""
    
    # Test $VAR syntax - should keep original and log warning
    result = parser.substitute_env_vars("$MISSING")
    assert result == "$MISSING"



@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    missing_var_name=valid_env_var_name(),
    env_vars=st.dictionaries(
        valid_env_var_name(),
        st.text(min_size=1, max_size=50),
        min_size=0,
        max_size=5
    )
)
def test_property_24_missing_environment_variable_warnings(missing_var_name, env_vars, caplog):
    """
    Feature: strands-specctl-agent, Property 24: Missing environment variable warnings
    
    For any Docker Compose environment variable referencing a missing external value,
    a warning should be logged indicating the missing key.
    
    Validates: Requirements 4.4
    """
    import logging
    
    # Ensure missing_var_name is NOT in env_vars
    if missing_var_name in env_vars:
        del env_vars[missing_var_name]
    
    # Create parser with environment variables (not including missing_var_name)
    parser = DockerComposeParser(env_vars=env_vars)
    
    # Test 1: Missing variable in substitute_env_vars should log warning
    with caplog.at_level(logging.WARNING):
        result = parser.substitute_env_vars(f"${{{missing_var_name}}}")
        
        # Should log a warning about missing variable
        assert any(
            missing_var_name in record.message and "not found" in record.message.lower()
            for record in caplog.records
        ), f"Expected warning about missing variable '{missing_var_name}'"
    
    caplog.clear()
    
    # Test 2: Missing variable in service environment (dict format with None value)
    spec = {
        "image": "test:latest",
        "environment": {
            missing_var_name: None  # This means look up from environment
        }
    }
    
    with caplog.at_level(logging.WARNING):
        service = parser.parse_service("test", spec)
        
        # Should log a warning about missing variable
        assert any(
            missing_var_name in record.message and "not found" in record.message.lower()
            for record in caplog.records
        ), f"Expected warning about missing variable '{missing_var_name}' in service environment"
        
        # Variable should still be in environment but with empty value
        assert missing_var_name in service.environment
        assert service.environment[missing_var_name] == ""
    
    caplog.clear()
    
    # Test 3: Missing variable in service environment (list format)
    spec = {
        "image": "test:latest",
        "environment": [
            missing_var_name  # This means look up from environment
        ]
    }
    
    with caplog.at_level(logging.WARNING):
        service = parser.parse_service("test", spec)
        
        # Should log a warning about missing variable
        assert any(
            missing_var_name in record.message and "not found" in record.message.lower()
            for record in caplog.records
        ), f"Expected warning about missing variable '{missing_var_name}' in service environment list"
        
        # Variable should still be in environment but with empty value
        assert missing_var_name in service.environment
        assert service.environment[missing_var_name] == ""


def test_missing_env_var_warning_logged(caplog):
    """Test that missing environment variables log warnings."""
    import logging
    
    parser = DockerComposeParser(env_vars={})
    
    with caplog.at_level(logging.WARNING):
        # Test substitute_env_vars
        parser.substitute_env_vars("${MISSING_VAR}")
        
        # Check that warning was logged
        assert any("MISSING_VAR" in record.message for record in caplog.records)
        assert any("not found" in record.message.lower() for record in caplog.records)


def test_missing_env_var_in_service_environment(caplog):
    """Test that missing environment variables in service spec log warnings."""
    import logging
    
    parser = DockerComposeParser(env_vars={"EXISTING": "value"})
    
    spec = {
        "image": "test:latest",
        "environment": {
            "EXISTING": None,  # Should be found
            "MISSING": None,   # Should log warning
        }
    }
    
    with caplog.at_level(logging.WARNING):
        service = parser.parse_service("test", spec)
        
        # Check that warning was logged for MISSING but not EXISTING
        assert any("MISSING" in record.message for record in caplog.records)
        assert not any("EXISTING" in record.message for record in caplog.records)
        
        # Both should be in environment
        assert "EXISTING" in service.environment
        assert "MISSING" in service.environment
        assert service.environment["EXISTING"] == "value"
        assert service.environment["MISSING"] == ""
