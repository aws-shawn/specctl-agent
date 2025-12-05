#!/usr/bin/env python3
"""
Example: ECS to Kubernetes Transformation

This example demonstrates how to use the Specctl Agent to convert Amazon ECS
resources to Kubernetes specifications. It retrieves live ECS resources from
AWS and generates Kubernetes YAML manifests.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from specctl_agent import SpecctlAgent
from specctl_agent.tools import ecs_to_k8s_transform


def example_direct_tool_usage():
    """
    Example 1: Direct tool usage without the agent.
    
    This approach directly calls the transformation tool. Requires AWS
    credentials to be configured.
    """
    print("=" * 70)
    print("Example 1: Direct Tool Usage")
    print("=" * 70)
    print()
    
    # Define parameters
    cluster_name = "my-ecs-cluster"  # Your ECS cluster name
    region_name = "us-west-2"  # AWS region
    output_directory = "./output/ecs-to-k8s"
    create_security_group_policies = True  # Generate SecurityGroupPolicy resources
    
    print(f"Converting ECS resources from cluster: {cluster_name}")
    print(f"Region: {region_name}")
    print(f"Output directory: {output_directory}")
    print(f"Create SecurityGroupPolicies: {create_security_group_policies}")
    print()
    
    # Call the transformation tool directly
    result = ecs_to_k8s_transform(
        cluster_name=cluster_name,
        region_name=region_name,
        output_directory=output_directory,
        create_security_group_policies=create_security_group_policies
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
    orchestrate the transformation.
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
    Convert all services from my ECS cluster 'production' in us-west-2 to Kubernetes.
    Put the output in ./output/production-k8s directory.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Example request 2: With security group policies
    print("Request 2: Include security group policies")
    print("-" * 70)
    request = """
    Transform ECS cluster 'staging' in us-east-1 to Kubernetes.
    Create SecurityGroupPolicy resources for the pods.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_with_aws_configuration():
    """
    Example 3: Handling AWS configuration and credentials.
    
    This example shows how to check AWS credentials and handle
    authentication before transformation.
    """
    print("=" * 70)
    print("Example 3: AWS Configuration Check")
    print("=" * 70)
    print()
    
    # Check AWS credentials
    print("Checking AWS credentials...")
    
    # Check environment variables
    aws_access_key = os.environ.get("AWS_ACCESS_KEY_ID")
    aws_secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")
    aws_region = os.environ.get("AWS_REGION", "us-west-2")
    
    if aws_access_key and aws_secret_key:
        print("✓ AWS credentials found in environment variables")
        print(f"  Region: {aws_region}")
    else:
        print("⚠ AWS credentials not found in environment variables")
        print("  Checking AWS CLI configuration...")
        
        # Try to use boto3 default session
        try:
            import boto3
            session = boto3.Session()
            credentials = session.get_credentials()
            
            if credentials:
                print("✓ AWS credentials found in AWS CLI configuration")
                print(f"  Region: {session.region_name or 'default'}")
            else:
                print("✗ No AWS credentials found!")
                print()
                print("Please configure AWS credentials:")
                print("  Option 1: Environment variables")
                print("    export AWS_ACCESS_KEY_ID=your_key")
                print("    export AWS_SECRET_ACCESS_KEY=your_secret")
                print("    export AWS_REGION=us-west-2")
                print()
                print("  Option 2: AWS CLI")
                print("    aws configure")
                print()
                return
        except Exception as e:
            print(f"✗ Error checking AWS credentials: {e}")
            return
    
    print()
    
    # Initialize agent
    agent = SpecctlAgent()
    
    # Validate configuration
    print("Validating ECS to Kubernetes configuration...")
    request = f"""
    Validate my configuration for ECS to Kubernetes transformation.
    Cluster name: production
    Region: {aws_region}
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_multi_cluster_transformation():
    """
    Example 4: Transform multiple ECS clusters.
    
    This example shows how to transform multiple clusters in a loop,
    organizing output by cluster name.
    """
    print("=" * 70)
    print("Example 4: Multi-Cluster Transformation")
    print("=" * 70)
    print()
    
    # Define clusters to transform
    clusters = [
        {"name": "production", "region": "us-west-2"},
        {"name": "staging", "region": "us-west-2"},
        {"name": "development", "region": "us-east-1"},
    ]
    
    print(f"Transforming {len(clusters)} ECS clusters:")
    for cluster in clusters:
        print(f"  • {cluster['name']} ({cluster['region']})")
    print()
    
    results_summary = []
    
    for cluster in clusters:
        print(f"Processing cluster: {cluster['name']}")
        print("-" * 70)
        
        # Define output directory for this cluster
        output_dir = f"./output/k8s/{cluster['name']}"
        
        # Transform cluster
        result = ecs_to_k8s_transform(
            cluster_name=cluster["name"],
            region_name=cluster["region"],
            output_directory=output_dir,
            create_security_group_policies=True
        )
        
        if result["status"] == "success":
            print(f"✓ {cluster['name']}: Success")
            print(f"  • Services: {result['results'].get('services_processed', 0)}")
            print(f"  • Files: {result['results'].get('files_generated_count', 0)}")
            results_summary.append({
                "cluster": cluster["name"],
                "status": "success",
                "services": result['results'].get('services_processed', 0)
            })
        else:
            print(f"✗ {cluster['name']}: Failed")
            for error in result["errors"]:
                print(f"  • {error}")
            results_summary.append({
                "cluster": cluster["name"],
                "status": "failed",
                "services": 0
            })
        
        print()
    
    # Print summary
    print("=" * 70)
    print("Transformation Summary")
    print("=" * 70)
    print()
    
    total_services = 0
    successful_clusters = 0
    
    for summary in results_summary:
        status_icon = "✓" if summary["status"] == "success" else "✗"
        print(f"{status_icon} {summary['cluster']}: {summary['services']} services")
        
        if summary["status"] == "success":
            successful_clusters += 1
            total_services += summary["services"]
    
    print()
    print(f"Total: {successful_clusters}/{len(clusters)} clusters successful")
    print(f"Total services transformed: {total_services}")
    print()


def main():
    """Run all examples."""
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "ECS to Kubernetes Transformation Examples" + " " * 13 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    print("This script demonstrates various ways to use the Specctl Agent")
    print("to convert Amazon ECS resources to Kubernetes specifications.")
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
    
    # Check AWS credentials
    print("Prerequisites:")
    print("  • AWS credentials must be configured")
    print("  • ECS cluster must exist in the specified region")
    print("  • IAM permissions for ECS, ELB, and SSM")
    print()
    
    # Run examples
    try:
        # Example 1: Direct tool usage
        # Uncomment to run (requires valid AWS credentials and cluster)
        # example_direct_tool_usage()
        
        if strands_available:
            # Example 2: Agent usage
            # Uncomment to run
            # example_agent_usage()
            
            # Example 3: AWS configuration
            example_with_aws_configuration()
        
        # Example 4: Multi-cluster transformation
        # Uncomment to run (requires valid AWS credentials and clusters)
        # example_multi_cluster_transformation()
        
        print("=" * 70)
        print("Examples completed!")
        print("=" * 70)
        print()
        print("Note: Some examples are commented out to avoid AWS API calls.")
        print("Uncomment them to run with your actual ECS clusters.")
        print()
        print("Next steps:")
        print("  1. Review the generated Kubernetes YAML files")
        print("  2. Customize resource limits and requests as needed")
        print("  3. Apply to your Kubernetes cluster with kubectl")
        print()
        
    except Exception as e:
        print(f"Error running examples: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
