#!/usr/bin/env python3
"""
Example: Docker Compose to Kubernetes Transformation

This example demonstrates how to use the Specctl Agent to convert Docker Compose
specifications to Kubernetes format. It shows environment variable substitution
and various configuration options.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from specctl_agent import SpecctlAgent
from specctl_agent.tools import docker_compose_to_k8s_transform


def example_direct_tool_usage():
    """
    Example 1: Direct tool usage without the agent.
    
    This approach directly calls the transformation tool for simple
    Docker Compose to Kubernetes conversions.
    """
    print("=" * 70)
    print("Example 1: Direct Tool Usage")
    print("=" * 70)
    print()
    
    # Define parameters
    source_path = "./docker-compose.yml"  # Path to your Docker Compose file
    output_directory = "./output/docker-to-k8s"
    env_file = None  # Optional: path to .env file
    
    print(f"Converting Docker Compose from: {source_path}")
    print(f"Output directory: {output_directory}")
    print(f"Environment file: {env_file or 'None'}")
    print()
    
    # Call the transformation tool directly
    result = docker_compose_to_k8s_transform(
        source_path=source_path,
        output_directory=output_directory,
        env_file=env_file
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
        for file_path in result["files_generated"]:
            print(f"  • {file_path}")
    else:
        print("✗ Transformation failed!")
        print()
        print("Errors:")
        for error in result["errors"]:
            print(f"  • {error}")
    
    print()


def example_with_env_file():
    """
    Example 2: Using environment file for variable substitution.
    
    This example shows how to use a .env file to substitute environment
    variables in the Docker Compose file.
    """
    print("=" * 70)
    print("Example 2: With Environment File")
    print("=" * 70)
    print()
    
    # Create a sample .env file
    env_content = """
# Sample environment variables
APP_VERSION=1.2.3
DATABASE_HOST=postgres.example.com
DATABASE_PORT=5432
REDIS_HOST=redis.example.com
API_KEY=secret-api-key-12345
"""
    
    env_file_path = "./example.env"
    
    print("Creating sample .env file...")
    print(env_content)
    
    # In a real scenario, you would have this file already
    # with open(env_file_path, 'w') as f:
    #     f.write(env_content)
    
    # Define parameters
    source_path = "./docker-compose.yml"
    output_directory = "./output/docker-with-env"
    
    print(f"Converting Docker Compose from: {source_path}")
    print(f"Using environment file: {env_file_path}")
    print(f"Output directory: {output_directory}")
    print()
    
    # Call transformation with env file
    result = docker_compose_to_k8s_transform(
        source_path=source_path,
        output_directory=output_directory,
        env_file=env_file_path
    )
    
    if result["status"] == "success":
        print("✓ Transformation successful!")
        print()
        print("Environment variables were substituted in the output.")
        print(f"Generated {result['results']['files_generated_count']} files")
    else:
        print("✗ Transformation failed!")
        for error in result["errors"]:
            print(f"  • {error}")
    
    print()


def example_agent_usage():
    """
    Example 3: Using the Specctl Agent with natural language.
    
    This approach uses the AI agent to understand your intent and
    orchestrate the transformation.
    """
    print("=" * 70)
    print("Example 3: Agent Usage with Natural Language")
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
    Convert my docker-compose.yml file to Kubernetes manifests.
    Put the output in ./output/my-app-k8s directory.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Example request 2: With environment file
    print("Request 2: With environment file")
    print("-" * 70)
    request = """
    Transform my docker-compose.yml to Kubernetes.
    Use the .env file for environment variable substitution.
    Output to ./output/app-with-env.
    """
    print(f"User: {request.strip()}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_sample_docker_compose():
    """
    Example 4: Complete workflow with sample Docker Compose file.
    
    This example creates a sample Docker Compose file and transforms it,
    showing the complete workflow.
    """
    print("=" * 70)
    print("Example 4: Complete Workflow with Sample File")
    print("=" * 70)
    print()
    
    # Sample Docker Compose content
    docker_compose_content = """version: '3.8'

services:
  web:
    image: nginx:latest
    ports:
      - "80:80"
      - "443:443"
    environment:
      - NGINX_HOST=example.com
      - NGINX_PORT=80
    depends_on:
      - api
  
  api:
    image: myapp/api:${APP_VERSION:-latest}
    ports:
      - "8080:8080"
    environment:
      - DATABASE_URL=postgresql://${DB_USER}:${DB_PASSWORD}@${DB_HOST}:${DB_PORT}/${DB_NAME}
      - REDIS_URL=redis://${REDIS_HOST}:6379
      - API_KEY=${API_KEY}
    depends_on:
      - database
      - redis
  
  database:
    image: postgres:14
    ports:
      - "5432:5432"
    environment:
      - POSTGRES_USER=${DB_USER:-postgres}
      - POSTGRES_PASSWORD=${DB_PASSWORD:-password}
      - POSTGRES_DB=${DB_NAME:-myapp}
  
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
"""
    
    # Sample .env file content
    env_content = """APP_VERSION=1.0.0
DB_USER=appuser
DB_PASSWORD=secure-password
DB_HOST=database
DB_PORT=5432
DB_NAME=myapp_production
REDIS_HOST=redis
API_KEY=my-secret-api-key
"""
    
    print("Sample Docker Compose file:")
    print("-" * 70)
    print(docker_compose_content[:300] + "...")
    print()
    
    print("Sample .env file:")
    print("-" * 70)
    print(env_content)
    print()
    
    # In a real scenario, you would write these files
    # docker_compose_path = "./sample-docker-compose.yml"
    # env_file_path = "./sample.env"
    # 
    # with open(docker_compose_path, 'w') as f:
    #     f.write(docker_compose_content)
    # 
    # with open(env_file_path, 'w') as f:
    #     f.write(env_content)
    
    print("Transformation would generate:")
    print("  • Kubernetes Deployment for each service")
    print("  • Kubernetes Service for services with exposed ports")
    print("  • Environment variables substituted from .env file")
    print()
    
    print("Expected output structure:")
    print("  output/")
    print("  └── default/")
    print("      ├── web/")
    print("      │   ├── deployment.yaml")
    print("      │   └── service.yaml")
    print("      ├── api/")
    print("      │   ├── deployment.yaml")
    print("      │   └── service.yaml")
    print("      ├── database/")
    print("      │   ├── deployment.yaml")
    print("      │   └── service.yaml")
    print("      └── redis/")
    print("          ├── deployment.yaml")
    print("          └── service.yaml")
    print()


def example_interactive_workflow():
    """
    Example 5: Interactive workflow with the agent.
    
    This example shows a multi-turn conversation with the agent
    for a more natural interaction.
    """
    print("=" * 70)
    print("Example 5: Interactive Workflow")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    # Conversation flow
    conversation = [
        "I have a Docker Compose file that I want to migrate to Kubernetes.",
        "The file is at ./docker-compose.yml",
        "I also have environment variables in a .env file",
        "Please transform it and put the output in ./output/k8s-migration"
    ]
    
    print("Interactive conversation:")
    print("-" * 70)
    
    for i, message in enumerate(conversation, 1):
        print(f"\nTurn {i}")
        print(f"User: {message}")
        print()
        
        response = agent.process_request(message)
        print(f"Agent: {response}")
    
    print()


def main():
    """Run all examples."""
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 10 + "Docker Compose to Kubernetes Transformation Examples" + " " * 5 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    print("This script demonstrates various ways to use the Specctl Agent")
    print("to convert Docker Compose files to Kubernetes specifications.")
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
        # Example 1: Direct tool usage
        # Uncomment to run with your docker-compose.yml
        # example_direct_tool_usage()
        
        # Example 2: With environment file
        # Uncomment to run
        # example_with_env_file()
        
        if strands_available:
            # Example 3: Agent usage
            # Uncomment to run
            # example_agent_usage()
            
            # Example 5: Interactive workflow
            # Uncomment to run
            # example_interactive_workflow()
            pass
        
        # Example 4: Sample workflow (informational)
        example_sample_docker_compose()
        
        print("=" * 70)
        print("Examples completed!")
        print("=" * 70)
        print()
        print("Note: Most examples are commented out to avoid file operations.")
        print("Uncomment them to run with your actual Docker Compose files.")
        print()
        print("Next steps:")
        print("  1. Review the generated Kubernetes YAML files")
        print("  2. Adjust resource limits and requests")
        print("  3. Add ConfigMaps and Secrets for sensitive data")
        print("  4. Apply to your cluster with kubectl apply -f")
        print()
        
    except Exception as e:
        print(f"Error running examples: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
