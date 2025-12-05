"""
Property-based tests for Strands tools.

These tests verify correctness properties for tool parameter handling
and output structure using the Hypothesis library for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, settings, assume
from typing import Dict, Any, List, Optional
import inspect

from specctl_agent.tools import (
    k8s_to_ecs_transform,
    ecs_to_k8s_transform,
    docker_compose_to_k8s_transform,
    read_specifications,
    validate_configuration_tool
)


# ============================================================================
# Helper functions for parameter validation
# ============================================================================

def get_tool_signature(tool_func):
    """Get the signature of a tool function."""
    return inspect.signature(tool_func)


def validate_parameters_match_signature(tool_func, params: Dict[str, Any]) -> bool:
    """
    Validate that provided parameters match the tool's function signature.
    
    Returns True if:
    - All required parameters are present
    - All provided parameters are in the signature
    - Parameter types match (where type hints are available)
    """
    sig = get_tool_signature(tool_func)
    
    # Get required and optional parameters
    required_params = set()
    optional_params = set()
    param_types = {}
    
    for param_name, param in sig.parameters.items():
        if param.default == inspect.Parameter.empty:
            required_params.add(param_name)
        else:
            optional_params.add(param_name)
        
        # Store type annotation if available
        if param.annotation != inspect.Parameter.empty:
            param_types[param_name] = param.annotation
    
    # Check all required parameters are present
    provided_params = set(params.keys())
    if not required_params.issubset(provided_params):
        return False
    
    # Check no extra parameters are provided
    all_valid_params = required_params | optional_params
    if not provided_params.issubset(all_valid_params):
        return False
    
    # Check parameter types match (basic type checking)
    for param_name, param_value in params.items():
        if param_name in param_types:
            expected_type = param_types[param_name]
            
            # Handle generic types (Optional, List, etc.)
            if hasattr(expected_type, '__origin__'):
                origin = expected_type.__origin__
                
                # For Union types (which includes Optional)
                if origin is type(None) or (hasattr(origin, '__name__') and origin.__name__ == 'Union'):
                    # Optional[X] is Union[X, None]
                    # Get all the types in the union
                    union_types = expected_type.__args__
                    
                    # Check if value matches any of the union types
                    type_match = False
                    for union_type in union_types:
                        if union_type is type(None):
                            if param_value is None:
                                type_match = True
                                break
                        elif hasattr(union_type, '__origin__'):
                            # Handle nested generic types like List[str]
                            if union_type.__origin__ is list:
                                if isinstance(param_value, list):
                                    type_match = True
                                    break
                        else:
                            if isinstance(param_value, union_type):
                                type_match = True
                                break
                    
                    if not type_match:
                        return False
                        
                # For List[X], check if value is a list
                elif origin is list:
                    if not isinstance(param_value, list):
                        return False
            else:
                # Direct type check
                if not isinstance(param_value, expected_type):
                    return False
    
    return True


# ============================================================================
# Property Test 41: Tool parameter structure
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    tf_modules_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    namespaces=st.one_of(
        st.none(),
        st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Ll', 'Nd'),
            whitelist_characters='-'
        )), min_size=0, max_size=5)
    )
)
def test_property_41_k8s_to_ecs_parameter_structure(
    source_path, output_directory, tf_modules_directory, namespaces
):
    """
    Feature: strands-specctl-agent, Property 41: Tool parameter structure
    
    For any tool invocation, the tool should receive structured input parameters
    matching the tool's signature.
    
    This test verifies that k8s_to_ecs_transform accepts parameters that match
    its function signature.
    
    Validates: Requirements 10.2
    """
    # Build parameter dictionary
    params = {
        "source_path": source_path,
        "output_directory": output_directory,
        "tf_modules_directory": tf_modules_directory,
        "namespaces": namespaces
    }
    
    # Verify parameters match the tool signature
    assert validate_parameters_match_signature(k8s_to_ecs_transform, params), \
        f"Parameters do not match k8s_to_ecs_transform signature: {params}"


@pytest.mark.property
@settings(max_examples=100)
@given(
    cluster_name=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='-_'
    )),
    region_name=st.sampled_from([
        'us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'
    ]),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    create_security_group_policies=st.booleans()
)
def test_property_41_ecs_to_k8s_parameter_structure(
    cluster_name, region_name, output_directory, create_security_group_policies
):
    """
    Feature: strands-specctl-agent, Property 41: Tool parameter structure
    
    For any tool invocation, the tool should receive structured input parameters
    matching the tool's signature.
    
    This test verifies that ecs_to_k8s_transform accepts parameters that match
    its function signature.
    
    Validates: Requirements 10.2
    """
    # Build parameter dictionary
    params = {
        "cluster_name": cluster_name,
        "region_name": region_name,
        "output_directory": output_directory,
        "create_security_group_policies": create_security_group_policies
    }
    
    # Verify parameters match the tool signature
    assert validate_parameters_match_signature(ecs_to_k8s_transform, params), \
        f"Parameters do not match ecs_to_k8s_transform signature: {params}"


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    env_file=st.one_of(
        st.none(),
        st.text(min_size=1, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='/-_.'
        ))
    )
)
def test_property_41_docker_compose_to_k8s_parameter_structure(
    source_path, output_directory, env_file
):
    """
    Feature: strands-specctl-agent, Property 41: Tool parameter structure
    
    For any tool invocation, the tool should receive structured input parameters
    matching the tool's signature.
    
    This test verifies that docker_compose_to_k8s_transform accepts parameters
    that match its function signature.
    
    Validates: Requirements 10.2
    """
    # Build parameter dictionary
    params = {
        "source_path": source_path,
        "output_directory": output_directory,
        "env_file": env_file
    }
    
    # Verify parameters match the tool signature
    assert validate_parameters_match_signature(docker_compose_to_k8s_transform, params), \
        f"Parameters do not match docker_compose_to_k8s_transform signature: {params}"


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    ))
)
def test_property_41_read_specifications_parameter_structure(source_path):
    """
    Feature: strands-specctl-agent, Property 41: Tool parameter structure
    
    For any tool invocation, the tool should receive structured input parameters
    matching the tool's signature.
    
    This test verifies that read_specifications accepts parameters that match
    its function signature.
    
    Validates: Requirements 10.2
    """
    # Build parameter dictionary
    params = {
        "source_path": source_path
    }
    
    # Verify parameters match the tool signature
    assert validate_parameters_match_signature(read_specifications, params), \
        f"Parameters do not match read_specifications signature: {params}"


@pytest.mark.property
@settings(max_examples=100)
@given(
    mode=st.sampled_from(['k2e', 'e2k', 'd2k']),
    source_path=st.one_of(
        st.none(),
        st.text(min_size=1, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='/-_.'
        ))
    ),
    cluster_name=st.one_of(
        st.none(),
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='-_'
        ))
    ),
    region_name=st.one_of(
        st.none(),
        st.sampled_from(['us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'])
    )
)
def test_property_41_validate_configuration_parameter_structure(
    mode, source_path, cluster_name, region_name
):
    """
    Feature: strands-specctl-agent, Property 41: Tool parameter structure
    
    For any tool invocation, the tool should receive structured input parameters
    matching the tool's signature.
    
    This test verifies that validate_configuration_tool accepts parameters that
    match its function signature.
    
    Validates: Requirements 10.2
    """
    # Build parameter dictionary
    params = {
        "mode": mode,
        "source_path": source_path,
        "cluster_name": cluster_name,
        "region_name": region_name
    }
    
    # Verify parameters match the tool signature
    assert validate_parameters_match_signature(validate_configuration_tool, params), \
        f"Parameters do not match validate_configuration_tool signature: {params}"


# ============================================================================
# Unit tests for parameter validation edge cases
# ============================================================================

def test_parameter_validation_missing_required():
    """Test that missing required parameters are detected."""
    # k8s_to_ecs_transform requires source_path
    params = {
        "output_directory": "./output"
    }
    assert not validate_parameters_match_signature(k8s_to_ecs_transform, params)


def test_parameter_validation_extra_parameters():
    """Test that extra parameters are detected."""
    params = {
        "source_path": "./test",
        "output_directory": "./output",
        "tf_modules_directory": "./terraform",
        "extra_param": "should_not_be_here"
    }
    assert not validate_parameters_match_signature(k8s_to_ecs_transform, params)


def test_parameter_validation_correct_types():
    """Test that correct parameter types pass validation."""
    params = {
        "source_path": "./test",
        "output_directory": "./output",
        "tf_modules_directory": "./terraform",
        "namespaces": ["default", "kube-system"]
    }
    assert validate_parameters_match_signature(k8s_to_ecs_transform, params)


def test_parameter_validation_optional_none():
    """Test that optional parameters can be None."""
    params = {
        "source_path": "./test",
        "output_directory": "./output",
        "tf_modules_directory": "./terraform",
        "namespaces": None
    }
    assert validate_parameters_match_signature(k8s_to_ecs_transform, params)


def test_parameter_validation_wrong_type():
    """Test that wrong parameter types are detected."""
    params = {
        "source_path": "./test",
        "output_directory": "./output",
        "tf_modules_directory": "./terraform",
        "namespaces": "should_be_list_not_string"  # Wrong type
    }
    # This should fail type checking
    assert not validate_parameters_match_signature(k8s_to_ecs_transform, params)


# ============================================================================
# Property Test 42: Tool output structure
# ============================================================================

def validate_tool_output_structure(output: Any) -> bool:
    """
    Validate that tool output has the required structure.
    
    All tools should return a dictionary with:
    - status: "success" or "error"
    - results: Dictionary with results and status information
    - files_generated: List of file paths
    - errors: List of error messages
    
    Returns True if the output structure is valid.
    """
    # Must be a dictionary
    if not isinstance(output, dict):
        return False
    
    # Must have all required keys
    required_keys = {"status", "results", "files_generated", "errors"}
    if not required_keys.issubset(output.keys()):
        return False
    
    # Validate status field
    if output["status"] not in ["success", "error"]:
        return False
    
    # Validate results field (must be a dict)
    if not isinstance(output["results"], dict):
        return False
    
    # Validate files_generated field (must be a list)
    if not isinstance(output["files_generated"], list):
        return False
    
    # Validate errors field (must be a list)
    if not isinstance(output["errors"], list):
        return False
    
    # All items in files_generated should be strings
    if not all(isinstance(f, str) for f in output["files_generated"]):
        return False
    
    # All items in errors should be strings
    if not all(isinstance(e, str) for e in output["errors"]):
        return False
    
    return True


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    ))
)
def test_property_42_read_specifications_output_structure(source_path):
    """
    Feature: strands-specctl-agent, Property 42: Tool output structure
    
    For any tool completion, the tool should return a structured dictionary
    with results and status information.
    
    This test verifies that read_specifications returns output with the
    required structure regardless of whether it succeeds or fails.
    
    Validates: Requirements 10.3
    """
    # Call the tool (it will fail for non-existent paths, but that's ok)
    output = read_specifications(source_path)
    
    # Verify output structure
    assert validate_tool_output_structure(output), \
        f"Tool output does not match required structure: {output}"
    
    # Additional validation based on status
    if output["status"] == "success":
        # Success should have empty errors list
        assert len(output["errors"]) == 0, \
            "Success status should have no errors"
        # Results should contain expected keys for this tool
        assert "documents_count" in output["results"] or "message" in output["results"], \
            "Success results should contain expected keys"
    elif output["status"] == "error":
        # Error should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"


@pytest.mark.property
@settings(max_examples=100, deadline=None)
@given(
    mode=st.sampled_from(['k2e', 'e2k', 'd2k']),
    source_path=st.one_of(
        st.none(),
        st.text(min_size=1, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='/-_.'
        ))
    ),
    cluster_name=st.one_of(
        st.none(),
        st.text(min_size=1, max_size=50, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='-_'
        ))
    ),
    region_name=st.one_of(
        st.none(),
        st.sampled_from(['us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'])
    )
)
def test_property_42_validate_configuration_output_structure(
    mode, source_path, cluster_name, region_name
):
    """
    Feature: strands-specctl-agent, Property 42: Tool output structure
    
    For any tool completion, the tool should return a structured dictionary
    with results and status information.
    
    This test verifies that validate_configuration_tool returns output with
    the required structure regardless of whether validation succeeds or fails.
    
    Validates: Requirements 10.3
    """
    # Call the tool
    output = validate_configuration_tool(
        mode=mode,
        source_path=source_path,
        cluster_name=cluster_name,
        region_name=region_name
    )
    
    # Verify output structure
    assert validate_tool_output_structure(output), \
        f"Tool output does not match required structure: {output}"
    
    # Additional validation based on status
    if output["status"] == "success":
        # Success should have empty errors list
        assert len(output["errors"]) == 0, \
            "Success status should have no errors"
        # Results should indicate validation passed
        assert output["results"].get("valid") == True, \
            "Success status should have valid=True in results"
    elif output["status"] == "error":
        # Error should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"
        # Results should indicate validation failed
        assert output["results"].get("valid") == False, \
            "Error status should have valid=False in results"


# ============================================================================
# Unit tests for output structure validation
# ============================================================================

def test_output_structure_valid():
    """Test that a valid output structure passes validation."""
    output = {
        "status": "success",
        "results": {"key": "value"},
        "files_generated": ["/path/to/file.yaml"],
        "errors": []
    }
    assert validate_tool_output_structure(output)


def test_output_structure_missing_key():
    """Test that missing required keys fail validation."""
    output = {
        "status": "success",
        "results": {},
        "files_generated": []
        # Missing "errors" key
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_invalid_status():
    """Test that invalid status values fail validation."""
    output = {
        "status": "invalid_status",
        "results": {},
        "files_generated": [],
        "errors": []
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_wrong_type_results():
    """Test that wrong type for results fails validation."""
    output = {
        "status": "success",
        "results": "should_be_dict",  # Wrong type
        "files_generated": [],
        "errors": []
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_wrong_type_files():
    """Test that wrong type for files_generated fails validation."""
    output = {
        "status": "success",
        "results": {},
        "files_generated": "should_be_list",  # Wrong type
        "errors": []
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_wrong_type_errors():
    """Test that wrong type for errors fails validation."""
    output = {
        "status": "success",
        "results": {},
        "files_generated": [],
        "errors": "should_be_list"  # Wrong type
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_non_string_files():
    """Test that non-string items in files_generated fail validation."""
    output = {
        "status": "success",
        "results": {},
        "files_generated": ["/path/file.yaml", 123],  # Non-string item
        "errors": []
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_non_string_errors():
    """Test that non-string items in errors fail validation."""
    output = {
        "status": "error",
        "results": {},
        "files_generated": [],
        "errors": ["Error message", 456]  # Non-string item
    }
    assert not validate_tool_output_structure(output)


def test_output_structure_error_with_errors():
    """Test that error status with errors passes validation."""
    output = {
        "status": "error",
        "results": {},
        "files_generated": [],
        "errors": ["Something went wrong"]
    }
    assert validate_tool_output_structure(output)


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    tf_modules_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    namespaces=st.one_of(
        st.none(),
        st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=('Ll', 'Nd'),
            whitelist_characters='-'
        )), min_size=0, max_size=5)
    )
)
def test_property_42_k8s_to_ecs_output_structure(
    source_path, output_directory, tf_modules_directory, namespaces
):
    """
    Feature: strands-specctl-agent, Property 42: Tool output structure
    
    For any tool completion, the tool should return a structured dictionary
    with results and status information.
    
    This test verifies that k8s_to_ecs_transform returns output with the
    required structure regardless of whether it succeeds or fails.
    
    Validates: Requirements 10.3
    """
    # Call the tool (it will fail for non-existent paths, but that's ok)
    output = k8s_to_ecs_transform(
        source_path=source_path,
        output_directory=output_directory,
        tf_modules_directory=tf_modules_directory,
        namespaces=namespaces
    )
    
    # Verify output structure
    assert validate_tool_output_structure(output), \
        f"Tool output does not match required structure: {output}"
    
    # Additional validation based on status
    if output["status"] == "success":
        # Success should have empty errors list
        assert len(output["errors"]) == 0, \
            "Success status should have no errors"
        # Results should contain expected keys for this tool
        assert "deployments_processed" in output["results"] or "message" in output["results"], \
            "Success results should contain expected keys"
    elif output["status"] == "error":
        # Error should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"


@pytest.mark.property
@settings(max_examples=100)
@given(
    cluster_name=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='-_'
    )),
    region_name=st.sampled_from([
        'us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'
    ]),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    create_security_group_policies=st.booleans()
)
def test_property_42_ecs_to_k8s_output_structure(
    cluster_name, region_name, output_directory, create_security_group_policies
):
    """
    Feature: strands-specctl-agent, Property 42: Tool output structure
    
    For any tool completion, the tool should return a structured dictionary
    with results and status information.
    
    This test verifies that ecs_to_k8s_transform returns output with the
    required structure regardless of whether it succeeds or fails.
    
    Validates: Requirements 10.3
    """
    # Call the tool (it will fail for AWS connection issues, but that's ok)
    output = ecs_to_k8s_transform(
        cluster_name=cluster_name,
        region_name=region_name,
        output_directory=output_directory,
        create_security_group_policies=create_security_group_policies
    )
    
    # Verify output structure
    assert validate_tool_output_structure(output), \
        f"Tool output does not match required structure: {output}"
    
    # Additional validation based on status
    if output["status"] == "success":
        # Success should have empty errors list
        assert len(output["errors"]) == 0, \
            "Success status should have no errors"
        # Results should contain expected keys for this tool
        assert "services_processed" in output["results"] or "message" in output["results"], \
            "Success results should contain expected keys"
    elif output["status"] == "error":
        # Error should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    env_file=st.one_of(
        st.none(),
        st.text(min_size=1, max_size=100, alphabet=st.characters(
            whitelist_categories=('Lu', 'Ll', 'Nd'),
            whitelist_characters='/-_.'
        ))
    )
)
def test_property_42_docker_compose_to_k8s_output_structure(
    source_path, output_directory, env_file
):
    """
    Feature: strands-specctl-agent, Property 42: Tool output structure
    
    For any tool completion, the tool should return a structured dictionary
    with results and status information.
    
    This test verifies that docker_compose_to_k8s_transform returns output
    with the required structure regardless of whether it succeeds or fails.
    
    Validates: Requirements 10.3
    """
    # Call the tool (it will fail for non-existent paths, but that's ok)
    output = docker_compose_to_k8s_transform(
        source_path=source_path,
        output_directory=output_directory,
        env_file=env_file
    )
    
    # Verify output structure
    assert validate_tool_output_structure(output), \
        f"Tool output does not match required structure: {output}"
    
    # Additional validation based on status
    if output["status"] == "success":
        # Success should have empty errors list
        assert len(output["errors"]) == 0, \
            "Success status should have no errors"
        # Results should contain expected keys for this tool
        assert "services_processed" in output["results"] or "message" in output["results"], \
            "Success results should contain expected keys"
    elif output["status"] == "error":
        # Error should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"


# ============================================================================
# Property Test 44: Tool error propagation
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )).filter(lambda x: not x.endswith('.yaml') and not x.endswith('.yml'))
)
def test_property_44_read_specifications_error_propagation(source_path):
    """
    Feature: strands-specctl-agent, Property 44: Tool error propagation
    
    For any tool that encounters an error, the error information should be
    returned to the LLM in a structured format.
    
    This test verifies that when read_specifications encounters an error
    (e.g., file not found), it returns error information in the structured
    output format with status="error" and populated errors list.
    
    Validates: Requirements 10.6
    """
    # Call the tool with a path that likely doesn't exist
    output = read_specifications(source_path)
    
    # The tool should return structured output even on error
    assert isinstance(output, dict), \
        "Tool should return a dictionary even on error"
    
    assert "status" in output, \
        "Tool output should contain 'status' field on error"
    
    assert "errors" in output, \
        "Tool output should contain 'errors' field on error"
    
    # If the file doesn't exist, we expect an error
    # (Some random paths might accidentally exist, so we check conditionally)
    if output["status"] == "error":
        # Error status should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"
        
        # Error messages should be strings
        assert all(isinstance(e, str) for e in output["errors"]), \
            "All error messages should be strings"
        
        # Error messages should be non-empty
        assert all(len(e) > 0 for e in output["errors"]), \
            "Error messages should be non-empty strings"
        
        # The structured output should still be valid
        assert validate_tool_output_structure(output), \
            "Tool output should maintain valid structure even on error"


@pytest.mark.property
@settings(max_examples=100, deadline=None)
@given(
    mode=st.sampled_from(['k2e', 'e2k', 'd2k']),
    # Generate invalid configurations by omitting required parameters
    include_source=st.booleans(),
    include_cluster=st.booleans(),
    include_region=st.booleans()
)
def test_property_44_validate_configuration_error_propagation(
    mode, include_source, include_cluster, include_region
):
    """
    Feature: strands-specctl-agent, Property 44: Tool error propagation
    
    For any tool that encounters an error, the error information should be
    returned to the LLM in a structured format.
    
    This test verifies that when validate_configuration_tool encounters
    validation errors (e.g., missing required parameters), it returns error
    information in the structured output format.
    
    Validates: Requirements 10.6
    """
    # Build potentially invalid configuration
    source_path = "/nonexistent/path.yaml" if include_source else None
    cluster_name = "test-cluster" if include_cluster else None
    region_name = "us-west-2" if include_region else None
    
    # Call the tool
    output = validate_configuration_tool(
        mode=mode,
        source_path=source_path,
        cluster_name=cluster_name,
        region_name=region_name
    )
    
    # The tool should return structured output even on validation failure
    assert isinstance(output, dict), \
        "Tool should return a dictionary even on validation error"
    
    assert "status" in output, \
        "Tool output should contain 'status' field"
    
    assert "errors" in output, \
        "Tool output should contain 'errors' field"
    
    assert "results" in output, \
        "Tool output should contain 'results' field"
    
    # If validation fails, check error propagation
    if output["status"] == "error":
        # Error status should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"
        
        # Error messages should be strings
        assert all(isinstance(e, str) for e in output["errors"]), \
            "All error messages should be strings"
        
        # Error messages should be non-empty
        assert all(len(e) > 0 for e in output["errors"]), \
            "Error messages should be non-empty strings"
        
        # Results should indicate validation failed
        assert output["results"].get("valid") == False, \
            "Results should indicate validation failed"
        
        # The structured output should still be valid
        assert validate_tool_output_structure(output), \
            "Tool output should maintain valid structure even on error"


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )).filter(lambda x: not x.endswith('.yaml') and not x.endswith('.yml')),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )),
    tf_modules_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    ))
)
def test_property_44_k8s_to_ecs_error_propagation(
    source_path, output_directory, tf_modules_directory
):
    """
    Feature: strands-specctl-agent, Property 44: Tool error propagation
    
    For any tool that encounters an error, the error information should be
    returned to the LLM in a structured format.
    
    This test verifies that when k8s_to_ecs_transform encounters an error
    (e.g., file not found, invalid YAML), it returns error information in
    the structured output format.
    
    Validates: Requirements 10.6
    """
    # Call the tool with a path that likely doesn't exist or isn't valid YAML
    output = k8s_to_ecs_transform(
        source_path=source_path,
        output_directory=output_directory,
        tf_modules_directory=tf_modules_directory
    )
    
    # The tool should return structured output even on error
    assert isinstance(output, dict), \
        "Tool should return a dictionary even on error"
    
    assert "status" in output, \
        "Tool output should contain 'status' field on error"
    
    assert "errors" in output, \
        "Tool output should contain 'errors' field on error"
    
    # If the transformation fails, check error propagation
    if output["status"] == "error":
        # Error status should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"
        
        # Error messages should be strings
        assert all(isinstance(e, str) for e in output["errors"]), \
            "All error messages should be strings"
        
        # Error messages should be non-empty
        assert all(len(e) > 0 for e in output["errors"]), \
            "Error messages should be non-empty strings"
        
        # The structured output should still be valid
        assert validate_tool_output_structure(output), \
            "Tool output should maintain valid structure even on error"


@pytest.mark.property
@settings(max_examples=100)
@given(
    cluster_name=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='-_'
    )),
    region_name=st.sampled_from([
        'us-east-1', 'us-west-2', 'eu-west-1', 'ap-southeast-1'
    ]),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    ))
)
def test_property_44_ecs_to_k8s_error_propagation(
    cluster_name, region_name, output_directory
):
    """
    Feature: strands-specctl-agent, Property 44: Tool error propagation
    
    For any tool that encounters an error, the error information should be
    returned to the LLM in a structured format.
    
    This test verifies that when ecs_to_k8s_transform encounters an error
    (e.g., AWS connection failure, cluster not found), it returns error
    information in the structured output format.
    
    Validates: Requirements 10.6
    """
    # Call the tool (will likely fail due to AWS connection issues)
    output = ecs_to_k8s_transform(
        cluster_name=cluster_name,
        region_name=region_name,
        output_directory=output_directory
    )
    
    # The tool should return structured output even on error
    assert isinstance(output, dict), \
        "Tool should return a dictionary even on error"
    
    assert "status" in output, \
        "Tool output should contain 'status' field on error"
    
    assert "errors" in output, \
        "Tool output should contain 'errors' field on error"
    
    # If the transformation fails, check error propagation
    if output["status"] == "error":
        # Error status should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"
        
        # Error messages should be strings
        assert all(isinstance(e, str) for e in output["errors"]), \
            "All error messages should be strings"
        
        # Error messages should be non-empty
        assert all(len(e) > 0 for e in output["errors"]), \
            "Error messages should be non-empty strings"
        
        # The structured output should still be valid
        assert validate_tool_output_structure(output), \
            "Tool output should maintain valid structure even on error"


@pytest.mark.property
@settings(max_examples=100)
@given(
    source_path=st.text(min_size=1, max_size=100, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    )).filter(lambda x: not x.endswith('.yaml') and not x.endswith('.yml')),
    output_directory=st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=('Lu', 'Ll', 'Nd'),
        whitelist_characters='/-_.'
    ))
)
def test_property_44_docker_compose_to_k8s_error_propagation(
    source_path, output_directory
):
    """
    Feature: strands-specctl-agent, Property 44: Tool error propagation
    
    For any tool that encounters an error, the error information should be
    returned to the LLM in a structured format.
    
    This test verifies that when docker_compose_to_k8s_transform encounters
    an error (e.g., file not found, invalid Docker Compose format), it returns
    error information in the structured output format.
    
    Validates: Requirements 10.6
    """
    # Call the tool with a path that likely doesn't exist or isn't valid
    output = docker_compose_to_k8s_transform(
        source_path=source_path,
        output_directory=output_directory
    )
    
    # The tool should return structured output even on error
    assert isinstance(output, dict), \
        "Tool should return a dictionary even on error"
    
    assert "status" in output, \
        "Tool output should contain 'status' field on error"
    
    assert "errors" in output, \
        "Tool output should contain 'errors' field on error"
    
    # If the transformation fails, check error propagation
    if output["status"] == "error":
        # Error status should have non-empty errors list
        assert len(output["errors"]) > 0, \
            "Error status should have at least one error message"
        
        # Error messages should be strings
        assert all(isinstance(e, str) for e in output["errors"]), \
            "All error messages should be strings"
        
        # Error messages should be non-empty
        assert all(len(e) > 0 for e in output["errors"]), \
            "Error messages should be non-empty strings"
        
        # The structured output should still be valid
        assert validate_tool_output_structure(output), \
            "Tool output should maintain valid structure even on error"


# ============================================================================
# Unit tests for error propagation edge cases
# ============================================================================

def test_error_propagation_maintains_structure():
    """Test that error responses maintain the required output structure."""
    # Test with a definitely non-existent path
    output = read_specifications("/this/path/definitely/does/not/exist/file.yaml")
    
    # Should be an error
    assert output["status"] == "error"
    
    # Should have error messages
    assert len(output["errors"]) > 0
    
    # Should maintain valid structure
    assert validate_tool_output_structure(output)


def test_error_messages_are_informative():
    """Test that error messages contain useful information."""
    # Test with a non-existent path
    output = read_specifications("/nonexistent/path/to/file.yaml")
    
    if output["status"] == "error":
        # Error messages should mention the path or indicate what went wrong
        error_text = " ".join(output["errors"]).lower()
        assert "not exist" in error_text or "error" in error_text or "path" in error_text, \
            f"Error message should be informative: {output['errors']}"


def test_validation_error_propagation():
    """Test that validation errors are properly propagated."""
    # Test k2e mode without source_path (should fail validation)
    output = validate_configuration_tool(
        mode="k2e",
        source_path=None,
        cluster_name=None,
        region_name=None
    )
    
    # Should be an error
    assert output["status"] == "error"
    
    # Should have error messages
    assert len(output["errors"]) > 0
    
    # Should indicate validation failed
    assert output["results"].get("valid") == False
    
    # Should maintain valid structure
    assert validate_tool_output_structure(output)
