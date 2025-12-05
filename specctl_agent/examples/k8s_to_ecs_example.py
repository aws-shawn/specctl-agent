#!/usr/bin/env python3
"""
Example: Kubernetes to ECS Transformation

This example demonstrates how to use the Specctl Agent to convert Kubernetes
specifications to Amazon ECS format. It shows both programmatic tool usage
and interactive agent usage.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from specctl_agent import SpecctlAgent
from specctl_agent.tools import k8s_to_ecs_transform


def example_direct_tool_usage():
    """
    Example 1: Direct tool usage without the agent.
    
    This approach directly calls the transformation tool, which is useful
    when you know exactly what parameters you need.
    """
    print("=" * 70)
    print("Example 1: Direct Tool Usage")
    print("=" * 70)
    print()
    
    # Define parameters
    source_path = "./k8s/deployment.yaml"  # Path to your Kubernetes YAML
    output_directory = "./output/k8s-to-ecs"
    tf_modules_directory = "./terraform"
    
    print(f"Converting Kubernetes specs from: {source_path}")
    print(f"Output directory: {output_directory}")
    print()
    
    # Call the transformation tool directly
    result = k8s_to_ecs_transform(
        source_path=source_path,
        output_directory=output_directory,
        tf_modules_directory=tf_modules_directory,
        namespaces=None  # Process all namespaces
    )
    
    # Check results
    if result["status"] == "success":
        print("✓ Transformation successful!")
        print()
        print("Results:")
        for key, value in result["results"].items():
            print(f"  • {key}: {value}")
        print()
        print(f"Generated {len(result['files_generated'])} files:")
        for file_path in result["files_generated"][:5]:  # Show first 5
            print(f"  • {file_path}")
        if len(result["files_generated"]) > 5:
            print(f"  ... and {len(result['files_generated']) - 5} more")
    else:
        print("✗ Transformation failed!")
        print()
        print("Errors:")
        for error in result["errors"]:
            print(f"  • {error}")
    
    print()


def example_agent_usage():
    """
    Example 2: Using the Specctl Agent with natural language.
    
    This approach uses the AI agent to understand your intent and
    orchestrate the transformation. It's more flexible and user-friendly.
    """
    print("=" * 70)
    print("Example 2: Agent Usage with Natural Language")
    print("=" * 70)
    print()
    
    # Initialize the agent
    print("Initializing Specctl Agent...")
    agent = SpecctlAgent()
    print("✓ Agent initialized")
    print()
    
    # Example request 1: Simple conversion
    print("Request 1: Simple conversion")
    print("-" * 70)
    request = """
    Convert my Kubernetes deployment in ./k8s/nginx.yaml to ECS format.
    Put the output in ./output/nginx-ecs directory.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Example request 2: With specific namespaces
    print("Request 2: Filter by namespace")
    print("-" * 70)
    request = """
    Transform the Kubernetes specs in ./k8s directory to ECS.
    Only process the 'production' namespace.
    Use terraform modules from ./terraform.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_multi_step_workflow():
    """
    Example 3: Multi-step workflow with validation.
    
    This example shows how to validate configuration before transformation
    and handle the workflow step by step.
    """
    print("=" * 70)
    print("Example 3: Multi-Step Workflow with Validation")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    # Step 1: Validate configuration
    print("Step 1: Validate configuration")
    print("-" * 70)
    request = """
    Validate my configuration for Kubernetes to ECS transformation.
    Source path: ./k8s/deployment.yaml
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Step 2: Read specifications
    print("Step 2: Read and analyze specifications")
    print("-" * 70)
    request = "Read the specifications from ./k8s/deployment.yaml and tell me what resources are defined."
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Step 3: Perform transformation
    print("Step 3: Perform transformation")
    print("-" * 70)
    request = """
    Now convert those Kubernetes specs to ECS format.
    Output to ./output/validated-conversion.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_with_custom_configuration():
    """
    Example 4: Custom configuration and advanced options.
    
    This example shows how to use advanced options like filtering namespaces,
    custom Terraform module directories, and specific output locations.
    """
    print("=" * 70)
    print("Example 4: Custom Configuration")
    print("=" * 70)
    print()
    
    # Custom parameters
    config = {
        "source_path": "./k8s",
        "output_directory": "./output/custom-ecs",
        "tf_modules_directory": "./terraform",
        "namespaces": ["production", "staging"]  # Only these namespaces
    }
    
    print("Configuration:")
    for key, value in config.items():
        print(f"  • {key}: {value}")
    print()
    
    # Call transformation with custom config
    result = k8s_to_ecs_transform(**config)
    
    if result["status"] == "success":
        print("✓ Transformation successful!")
        print()
        print("Summary:")
        print(f"  • Processed {result['results']['deployments_processed']} deployments")
        print(f"  • Processed {result['results']['services_processed']} services")
        print(f"  • Generated files for namespaces: {', '.join(result['results']['namespaces'])}")
        print(f"  • Total files generated: {result['results']['files_generated_count']}")
    else:
        print("✗ Transformation failed!")
        for error in result["errors"]:
            print(f"  • {error}")
    
    print()


def main():
    """Run all examples."""
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "Kubernetes to ECS Transformation Examples" + " " * 12 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    print("This script demonstrates various ways to use the Specctl Agent")
    print("to convert Kubernetes specifications to Amazon ECS format.")
    print()
    
    # Check if strands_agents is available
    try:
        from strands_agents import Agent
        strands_available = True
    except ImportError:
        strands_available = False
        print("⚠ Warning: strands_agents package not installed.")
        print("  Agent examples will be skipped.")
        print("  Install with: pip install strands-agents")
        print()
    
    # Run examples
    try:
        # Example 1: Direct tool usage (doesn't require strands_agents)
        example_direct_tool_usage()
        
        if strands_available:
            # Example 2: Agent usage
            example_agent_usage()
            
            # Example 3: Multi-step workflow
            example_multi_step_workflow()
        
        # Example 4: Custom configuration (doesn't require strands_agents)
        example_with_custom_configuration()
        
        print("=" * 70)
        print("All examples completed!")
        print("=" * 70)
        print()
        print("Next steps:")
        print("  1. Review the generated files in the output directories")
        print("  2. Customize the Terraform configurations as needed")
        print("  3. Deploy to AWS using Terraform")
        print()
        
    except Exception as e:
        print(f"Error running examples: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
