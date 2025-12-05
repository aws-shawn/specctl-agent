"""
Property-based tests for resource converter utilities.

These tests verify correctness properties across many randomly generated inputs
using the Hypothesis library for property-based testing.
"""

import pytest
from hypothesis import given, strategies as st, settings
from decimal import Decimal

from specctl_agent.converters import (
    convert_cpu_k8s_to_ecs,
    convert_memory_k8s_to_ecs,
    calculate_fargate_sku,
    convert_deployment_strategy_k8s_to_ecs,
    convert_deployment_strategy_ecs_to_k8s,
    k8s_conform_name,
    parse_quantity,
    FARGATE_AVAILABLE_SKUS
)


# ============================================================================
# Property Test 1: CPU conversion consistency
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate valid Kubernetes CPU values
    # Can be integers (cores), decimals, or millicores (e.g., "500m")
    cpu_value=st.one_of(
        # Integer cores: 1, 2, 3, etc.
        st.integers(min_value=1, max_value=16).map(str),
        # Decimal cores: 0.5, 1.5, etc.
        st.floats(min_value=0.1, max_value=16.0, allow_nan=False, allow_infinity=False).map(str),
        # Millicores: 100m, 500m, 1000m, etc.
        st.integers(min_value=100, max_value=16000).map(lambda x: f"{x}m")
    )
)
def test_property_1_cpu_conversion_consistency(cpu_value):
    """
    Feature: strands-specctl-agent, Property 1: CPU conversion consistency
    
    For any Kubernetes CPU value, converting to ECS vCPU units and back
    should preserve the original value within rounding tolerance.
    
    Validates: Requirements 2.3
    """
    # Convert K8s CPU to ECS
    ecs_cpu = convert_cpu_k8s_to_ecs(cpu_value)
    
    # Verify ECS CPU is positive integer
    assert isinstance(ecs_cpu, int)
    assert ecs_cpu > 0
    
    # Convert back to K8s (ECS units / 1024)
    result_cpu = ecs_cpu / 1024
    
    # Parse original value
    original_cpu = float(parse_quantity(cpu_value))
    
    # Verify round-trip within tolerance (accounting for integer rounding)
    # Tolerance is 1 ECS unit = 1/1024 of a CPU
    tolerance = 1.0 / 1024
    assert abs(result_cpu - original_cpu) < tolerance, \
        f"CPU conversion round-trip failed: {cpu_value} -> {ecs_cpu} -> {result_cpu}"


# ============================================================================
# Property Test 2: Memory conversion consistency
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate valid Kubernetes memory values with different units
    memory_value=st.one_of(
        # Ki (kibibytes)
        st.integers(min_value=1024, max_value=1024*1024).map(lambda x: f"{x}Ki"),
        # Mi (mebibytes)
        st.integers(min_value=1, max_value=122880).map(lambda x: f"{x}Mi"),
        # Gi (gibibytes)
        st.integers(min_value=1, max_value=120).map(lambda x: f"{x}Gi"),
        # Plain numbers (bytes)
        st.integers(min_value=1024*1024, max_value=122880*1024*1024).map(str)
    )
)
def test_property_2_memory_conversion_consistency(memory_value):
    """
    Feature: strands-specctl-agent, Property 2: Memory conversion consistency
    
    For any Kubernetes memory value in any valid format (Ki, Mi, Gi),
    converting to ECS MiB and back should preserve the original value
    within rounding tolerance.
    
    Validates: Requirements 2.4
    """
    # Convert K8s memory to ECS MiB
    ecs_memory = convert_memory_k8s_to_ecs(memory_value)
    
    # Verify ECS memory is positive integer
    assert isinstance(ecs_memory, int)
    assert ecs_memory > 0
    
    # Convert back to bytes
    result_bytes = ecs_memory * 1024 * 1024
    
    # Parse original value to bytes
    original_bytes = float(parse_quantity(memory_value))
    
    # Verify round-trip within tolerance (1 MiB)
    # Since we're converting to integer MiB, we can lose up to 1 MiB of precision
    tolerance = 1024 * 1024  # 1 MiB in bytes
    assert abs(result_bytes - original_bytes) < tolerance, \
        f"Memory conversion round-trip failed: {memory_value} -> {ecs_memory} MiB -> {result_bytes} bytes"


# ============================================================================
# Property Test 3: Fargate SKU validity
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    # Generate valid CPU and memory values within Fargate limits
    cpu=st.sampled_from([256, 512, 1024, 2048, 4096, 8192, 16384]),
    # Memory will be generated based on CPU constraints
    memory_offset=st.integers(min_value=0, max_value=10)
)
def test_property_3_fargate_sku_validity(cpu, memory_offset):
    """
    Feature: strands-specctl-agent, Property 3: Fargate SKU validity
    
    For any CPU and memory values, the calculated Fargate SKU should be
    a valid combination according to AWS Fargate specifications.
    
    Validates: Requirements 2.5
    """
    # Get valid memory range for this CPU
    mem_config = FARGATE_AVAILABLE_SKUS[cpu]
    min_mem = mem_config["min"]
    max_mem = mem_config["max"]
    incr = mem_config["incr"]
    
    # Generate a valid memory value within range
    num_increments = (max_mem - min_mem) // incr
    if num_increments > 0:
        offset = memory_offset % (num_increments + 1)
        memory = min_mem + (offset * incr)
    else:
        memory = min_mem
    
    # Calculate Fargate SKU
    sku = calculate_fargate_sku(cpu, memory)
    
    # Verify SKU is valid
    assert "cpu" in sku
    assert "memory" in sku
    assert sku["cpu"] in FARGATE_AVAILABLE_SKUS
    assert sku["cpu"] >= cpu, "SKU CPU should be >= requested CPU"
    assert sku["memory"] >= memory, "SKU memory should be >= requested memory"
    
    # Verify the memory is valid for the CPU
    sku_mem_config = FARGATE_AVAILABLE_SKUS[sku["cpu"]]
    assert sku["memory"] >= sku_mem_config["min"]
    assert sku["memory"] <= sku_mem_config["max"]
    
    # Verify memory is aligned to increment
    mem_diff = sku["memory"] - sku_mem_config["min"]
    assert mem_diff % sku_mem_config["incr"] == 0, \
        f"Memory {sku['memory']} not aligned to increment {sku_mem_config['incr']}"


# ============================================================================
# Property Test 7 & 8: Deployment strategy conversions
# ============================================================================

@pytest.mark.property
@settings(max_examples=100)
@given(
    max_unavailable=st.integers(min_value=0, max_value=100),
    max_surge=st.integers(min_value=0, max_value=100)
)
def test_property_7_deployment_strategy_k8s_to_ecs(max_unavailable, max_surge):
    """
    Feature: strands-specctl-agent, Property 7: Deployment strategy conversion K8s to ECS
    
    For any Kubernetes maxUnavailable percentage X, the ECS minimum healthy percent
    should equal 100 - X, and for any maxSurge percentage Y, the ECS maximum percent
    should equal 100 + Y.
    
    Validates: Requirements 2.16, 2.17
    """
    # Create K8s deployment strategy
    k8s_strategy = {
        "type": "RollingUpdate",
        "rollingUpdate": {
            "maxUnavailable": f"{max_unavailable}%",
            "maxSurge": f"{max_surge}%"
        }
    }
    
    # Convert to ECS
    ecs_config = convert_deployment_strategy_k8s_to_ecs(k8s_strategy)
    
    # Verify conversion
    expected_min_healthy = max(0, 100 - max_unavailable)
    expected_max_percent = min(200, 100 + max_surge)
    
    assert ecs_config["minimum_healthy_percent"] == expected_min_healthy, \
        f"Expected minimum_healthy_percent={expected_min_healthy}, got {ecs_config['minimum_healthy_percent']}"
    assert ecs_config["maximum_percent"] == expected_max_percent, \
        f"Expected maximum_percent={expected_max_percent}, got {ecs_config['maximum_percent']}"


@pytest.mark.property
@settings(max_examples=100)
@given(
    minimum_healthy_percent=st.integers(min_value=0, max_value=100),
    maximum_percent=st.integers(min_value=100, max_value=200)
)
def test_property_8_deployment_strategy_ecs_to_k8s(minimum_healthy_percent, maximum_percent):
    """
    Feature: strands-specctl-agent, Property 8: Deployment strategy conversion ECS to K8s
    
    For any ECS maximum percent X, the Kubernetes maxSurge should equal X - 100,
    and for any minimum healthy percent Y, the Kubernetes maxUnavailable should
    equal 100 - Y.
    
    Validates: Requirements 3.7, 3.8
    """
    # Create ECS deployment configuration
    ecs_config = {
        "minimumHealthyPercent": minimum_healthy_percent,
        "maximumPercent": maximum_percent
    }
    
    # Convert to K8s
    k8s_strategy = convert_deployment_strategy_ecs_to_k8s(ecs_config)
    
    # Verify conversion
    expected_max_surge = max(0, maximum_percent - 100)
    expected_max_unavailable = max(0, 100 - minimum_healthy_percent)
    
    assert k8s_strategy["type"] == "RollingUpdate"
    assert "rollingUpdate" in k8s_strategy
    
    rolling_update = k8s_strategy["rollingUpdate"]
    assert rolling_update["maxSurge"] == f"{expected_max_surge}%", \
        f"Expected maxSurge={expected_max_surge}%, got {rolling_update['maxSurge']}"
    assert rolling_update["maxUnavailable"] == f"{expected_max_unavailable}%", \
        f"Expected maxUnavailable={expected_max_unavailable}%, got {rolling_update['maxUnavailable']}"


# ============================================================================
# Additional unit tests for edge cases and name conformance
# ============================================================================

def test_k8s_conform_name_basic():
    """Test basic name conformance."""
    assert k8s_conform_name("My_Service.Name") == "my-service-name"
    assert k8s_conform_name("service@123") == "service-123"
    assert k8s_conform_name("UPPERCASE") == "uppercase"
    assert k8s_conform_name("with-hyphens") == "with-hyphens"


def test_k8s_conform_name_trailing_hyphens():
    """Test that trailing hyphens are removed."""
    assert k8s_conform_name("service-") == "service"
    assert k8s_conform_name("service--") == "service"
    assert k8s_conform_name("service___") == "service"


def test_fargate_sku_minimum():
    """Test minimum Fargate SKU."""
    sku = calculate_fargate_sku(256, 512)
    assert sku == {"cpu": 256, "memory": 512}


def test_fargate_sku_invalid():
    """Test that invalid requirements raise ValueError."""
    with pytest.raises(ValueError):
        calculate_fargate_sku(20000, 200000)


def test_deployment_strategy_empty():
    """Test deployment strategy conversion with empty input."""
    result = convert_deployment_strategy_k8s_to_ecs({})
    assert result["minimum_healthy_percent"] == 100
    assert result["maximum_percent"] == 200


def test_parse_quantity_edge_cases():
    """Test parse_quantity with various formats."""
    assert parse_quantity(1) == Decimal(1)
    assert parse_quantity(1.5) == Decimal(1.5)
    assert parse_quantity("1000m") == Decimal(1)
    assert parse_quantity("1Ki") == Decimal(1024)
    assert parse_quantity("1Mi") == Decimal(1024 * 1024)
    assert parse_quantity("1Gi") == Decimal(1024 * 1024 * 1024)
