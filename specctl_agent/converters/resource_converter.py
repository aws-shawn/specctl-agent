"""
Resource converter utilities for transforming between Kubernetes and ECS formats.

This module provides functions for converting CPU, memory, deployment strategies,
and name formats between Kubernetes and Amazon ECS.
"""

import re
import math
from decimal import Decimal, InvalidOperation
from typing import Dict, Any, Optional


# Fargate available SKU configurations
# Maps CPU values to their valid memory ranges
FARGATE_AVAILABLE_SKUS = {
    256: {"min": 1024, "max": 2048, "incr": 1024},
    512: {"min": 1024, "max": 4096, "incr": 1024},
    1024: {"min": 2048, "max": 8192, "incr": 1024},
    2048: {"min": 4096, "max": 16384, "incr": 1024},
    4096: {"min": 8192, "max": 30720, "incr": 1024},
    8192: {"min": 16384, "max": 61440, "incr": 4096},
    16384: {"min": 32768, "max": 122880, "incr": 8192}
}


def parse_quantity(quantity: Any) -> Decimal:
    """
    Parse Kubernetes canonical form quantity like 200Mi to a decimal number.
    
    Supported SI suffixes:
    - base1024: Ki | Mi | Gi | Ti | Pi | Ei
    - base1000: n | u | m | "" | k | M | G | T | P | E
    
    Args:
        quantity: Kubernetes canonical form quantity (string, int, float, or Decimal)
        
    Returns:
        Decimal representation of the quantity
        
    Raises:
        ValueError: On invalid or unknown input
    """
    if isinstance(quantity, (int, float, Decimal)):
        return Decimal(quantity)

    exponents = {
        "n": -3, "u": -2, "m": -1, 
        "K": 1, "k": 1, "M": 2,
        "G": 3, "T": 4, "P": 5, "E": 6
    }

    quantity = str(quantity)
    number = quantity
    suffix = None
    
    if len(quantity) >= 2 and quantity[-1] == "i":
        if quantity[-2] in exponents:
            number = quantity[:-2]
            suffix = quantity[-2:]
    elif len(quantity) >= 1 and quantity[-1] in exponents:
        number = quantity[:-1]
        suffix = quantity[-1:]

    try:
        number = Decimal(number)
    except InvalidOperation:
        raise ValueError(f"Invalid number format: {number}")

    if suffix is None:
        return number

    if suffix.endswith("i"):
        base = 1024
    elif len(suffix) == 1:
        base = 1000
    else:
        raise ValueError(f"{quantity} has unknown suffix")

    # Handle SI inconsistency
    if suffix == "ki":
        raise ValueError(f"{quantity} has unknown suffix")

    if suffix[0] not in exponents:
        raise ValueError(f"{quantity} has unknown suffix")

    exponent = Decimal(exponents[suffix[0]])
    return number * (base ** exponent)


def convert_cpu_k8s_to_ecs(k8s_cpu: Any) -> int:
    """
    Convert Kubernetes CPU units to ECS vCPU units.
    
    In Kubernetes, 1 CPU unit is equivalent to 1 physical CPU core or 1 virtual core.
    In ECS, 1024 units = 1 vCPU.
    
    Args:
        k8s_cpu: Kubernetes CPU value (e.g., "1", "500m", "0.5")
        
    Returns:
        ECS vCPU units as integer
        
    Example:
        >>> convert_cpu_k8s_to_ecs("1")
        1024
        >>> convert_cpu_k8s_to_ecs("500m")
        512
    """
    return int(parse_quantity(k8s_cpu) * 1024)


def convert_memory_k8s_to_ecs(k8s_memory: Any) -> int:
    """
    Convert Kubernetes memory to ECS MiB.
    
    Kubernetes memory can be specified in various formats (Ki, Mi, Gi, etc.).
    ECS memory is specified in MiB.
    
    Args:
        k8s_memory: Kubernetes memory value (e.g., "512Mi", "1Gi", "1024Ki")
        
    Returns:
        Memory in MiB as integer
        
    Example:
        >>> convert_memory_k8s_to_ecs("512Mi")
        512
        >>> convert_memory_k8s_to_ecs("1Gi")
        1024
    """
    # Parse quantity returns bytes, convert to MiB
    return int(parse_quantity(k8s_memory) / (1024 * 1024))


def calculate_fargate_sku(cpu: int, memory: int) -> Dict[str, int]:
    """
    Calculate the appropriate Fargate SKU for given CPU and memory requirements.
    
    Fargate has specific valid combinations of CPU and memory. This function
    finds the smallest valid SKU that satisfies the requirements.
    
    Args:
        cpu: CPU in ECS units (256, 512, 1024, etc.)
        memory: Memory in MiB
        
    Returns:
        Dictionary with 'cpu' and 'memory' keys containing the valid Fargate SKU
        
    Raises:
        ValueError: If no valid Fargate SKU can accommodate the requirements
        
    Example:
        >>> calculate_fargate_sku(256, 512)
        {'cpu': 256, 'memory': 512}
        >>> calculate_fargate_sku(1024, 3072)
        {'cpu': 1024, 'memory': 3072}
    """
    # Handle minimum case
    if cpu <= 256 and memory <= 512:
        return {"cpu": 256, "memory": 512}
    
    fg_sku = {}
    fg_cpus = sorted(FARGATE_AVAILABLE_SKUS.keys())
    
    for c in fg_cpus:
        if c >= cpu:
            fg_mem = FARGATE_AVAILABLE_SKUS[c]
            fg_mem_min = fg_mem["min"]
            fg_mem_max = fg_mem["max"]
            fg_mem_incr = fg_mem["incr"]
            
            # Calculate the memory needed
            diff = memory - fg_mem_min
            if diff <= 0:
                diff = 0
            diff = math.ceil(diff / fg_mem_incr)
            m = fg_mem_min + diff * fg_mem_incr
            
            if m <= fg_mem_max:
                fg_sku = {"cpu": c, "memory": m}
                break
    
    if not fg_sku:
        raise ValueError(
            f"No valid Fargate SKU found for cpu={cpu}, memory={memory}. "
            f"Maximum supported is cpu=16384, memory=122880"
        )
    
    return fg_sku


def convert_deployment_strategy_k8s_to_ecs(strategy: Dict[str, Any]) -> Dict[str, int]:
    """
    Convert Kubernetes deployment strategy to ECS deployment configuration.
    
    Kubernetes uses maxUnavailable and maxSurge for rolling updates.
    ECS uses minimum_healthy_percent and maximum_percent.
    
    Conversion:
    - K8s maxUnavailable: 25% == ECS minimum_healthy_percent: 75% (100 - 25)
    - K8s maxSurge: 25% == ECS maximum_percent: 125% (100 + 25)
    
    Args:
        strategy: Kubernetes deployment strategy dict with rollingUpdate configuration
        
    Returns:
        Dictionary with 'minimum_healthy_percent' and 'maximum_percent' keys
        
    Example:
        >>> convert_deployment_strategy_k8s_to_ecs({
        ...     "type": "RollingUpdate",
        ...     "rollingUpdate": {"maxUnavailable": "25%", "maxSurge": "25%"}
        ... })
        {'minimum_healthy_percent': 75, 'maximum_percent': 125}
    """
    output_dict = {
        "minimum_healthy_percent": 100,
        "maximum_percent": 200
    }
    
    if not strategy or not isinstance(strategy, dict):
        return output_dict
    
    rolling_update = strategy.get("rollingUpdate", {})
    if not rolling_update:
        return output_dict
    
    max_unavailable = rolling_update.get("maxUnavailable", "25%")
    max_surge = rolling_update.get("maxSurge", "25%")
    
    # ECS only supports percent values, not absolutes
    # Handle percentage values
    if "%" in str(max_unavailable):
        lower_limit = int(str(max_unavailable).strip("%"))
        output_dict["minimum_healthy_percent"] = max(0, 100 - lower_limit)
    
    if "%" in str(max_surge):
        upper_limit = int(str(max_surge).strip("%"))
        output_dict["maximum_percent"] = min(200, 100 + upper_limit)
    
    return output_dict


def convert_deployment_strategy_ecs_to_k8s(config: Dict[str, int]) -> Dict[str, Any]:
    """
    Convert ECS deployment configuration to Kubernetes deployment strategy.
    
    ECS uses minimum_healthy_percent and maximum_percent.
    Kubernetes uses maxUnavailable and maxSurge for rolling updates.
    
    Conversion:
    - ECS maximum_percent: 125% == K8s maxSurge: 25% (125 - 100)
    - ECS minimum_healthy_percent: 75% == K8s maxUnavailable: 25% (100 - 75)
    
    Args:
        config: ECS deployment configuration dict
        
    Returns:
        Kubernetes deployment strategy dict
        
    Example:
        >>> convert_deployment_strategy_ecs_to_k8s({
        ...     "minimumHealthyPercent": 75,
        ...     "maximumPercent": 125
        ... })
        {'type': 'RollingUpdate', 'rollingUpdate': {'maxSurge': '25%', 'maxUnavailable': '25%'}}
    """
    maximum_percent = config.get("maximumPercent", 200)
    minimum_healthy_percent = config.get("minimumHealthyPercent", 100)
    
    max_surge = max(0, maximum_percent - 100)
    max_unavailable = max(0, 100 - minimum_healthy_percent)
    
    return {
        "type": "RollingUpdate",
        "rollingUpdate": {
            "maxSurge": f"{max_surge}%",
            "maxUnavailable": f"{max_unavailable}%"
        }
    }


def k8s_conform_name(name: str) -> str:
    """
    Convert a name to Kubernetes-compliant format.
    
    Kubernetes names must consist of lowercase alphanumeric characters or '-',
    and must start and end with an alphanumeric character.
    
    Args:
        name: Input name string
        
    Returns:
        Kubernetes-compliant name (lowercase, alphanumeric and hyphens only)
        
    Example:
        >>> k8s_conform_name("My_Service.Name")
        'my-service-name'
        >>> k8s_conform_name("service@123")
        'service-123'
    """
    # Replace non-alphanumeric characters with hyphens, convert to lowercase
    # Remove trailing hyphens
    return re.sub(r"[^a-zA-Z0-9]+", "-", name).lower().rstrip("-")
