"""
Generators for creating output specifications in various formats.

This module provides generators for ECS, Kubernetes, and Terraform outputs.
"""

from specctl_agent.generators.ecs_generator import (
    ECSGenerator,
    generate_task_definition,
    generate_service_definition,
    generate_terraform_tfvars,
)

__all__ = [
    "ECSGenerator",
    "generate_task_definition",
    "generate_service_definition",
    "generate_terraform_tfvars",
]
