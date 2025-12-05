#!/usr/bin/env python3
"""
Example: Interactive Agent Usage

This example demonstrates interactive usage of the Specctl Agent, showing
how to have multi-turn conversations and build complex workflows through
natural language interaction.
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from specctl_agent import SpecctlAgent


def example_simple_interaction():
    """
    Example 1: Simple single-turn interaction.
    
    This shows the most basic usage of the agent for a single transformation.
    """
    print("=" * 70)
    print("Example 1: Simple Single-Turn Interaction")
    print("=" * 70)
    print()
    
    # Initialize the agent
    print("Initializing agent...")
    agent = SpecctlAgent()
    print("✓ Agent ready")
    print()
    
    # Single request
    request = "Convert my Kubernetes deployment in ./k8s/app.yaml to ECS format"
    
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    
    print(f"Agent: {response}")
    print()


def example_multi_turn_conversation():
    """
    Example 2: Multi-turn conversation.
    
    This demonstrates how the agent maintains context across multiple
    turns of conversation.
    """
    print("=" * 70)
    print("Example 2: Multi-Turn Conversation")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    # Turn 1: Initial request
    print("Turn 1:")
    print("-" * 70)
    request = "I want to migrate my application from Kubernetes to ECS"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Turn 2: Provide source path
    print("Turn 2:")
    print("-" * 70)
    request = "The Kubernetes specs are in ./k8s directory"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Turn 3: Specify output location
    print("Turn 3:")
    print("-" * 70)
    request = "Put the output in ./output/my-app-ecs"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Turn 4: Request Terraform generation
    print("Turn 4:")
    print("-" * 70)
    request = "Also generate Terraform files using modules from ./terraform"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_exploratory_workflow():
    """
    Example 3: Exploratory workflow.
    
    This shows how to use the agent to explore and understand specifications
    before transforming them.
    """
    print("=" * 70)
    print("Example 3: Exploratory Workflow")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    # Step 1: Read and analyze
    print("Step 1: Analyze specifications")
    print("-" * 70)
    request = "Read the Kubernetes specifications from ./k8s directory and tell me what's in there"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Step 2: Ask about specific resources
    print("Step 2: Ask about specific resources")
    print("-" * 70)
    request = "What deployments are defined?"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Step 3: Validate before transformation
    print("Step 3: Validate configuration")
    print("-" * 70)
    request = "Validate that I can convert these to ECS"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Step 4: Perform transformation
    print("Step 4: Perform transformation")
    print("-" * 70)
    request = "OK, convert them to ECS now"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_error_handling():
    """
    Example 4: Error handling and recovery.
    
    This demonstrates how the agent handles errors and helps users
    recover from mistakes.
    """
    print("=" * 70)
    print("Example 4: Error Handling and Recovery")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    # Attempt 1: Invalid path
    print("Attempt 1: Invalid path")
    print("-" * 70)
    request = "Convert Kubernetes specs from ./nonexistent/path to ECS"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Attempt 2: Correct the path
    print("Attempt 2: Correct the path")
    print("-" * 70)
    request = "Sorry, I meant ./k8s directory"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def example_complex_workflow():
    """
    Example 5: Complex multi-step workflow.
    
    This shows a realistic workflow with multiple transformations,
    validations, and configurations.
    """
    print("=" * 70)
    print("Example 5: Complex Multi-Step Workflow")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    workflow_steps = [
        ("Validate K8s specs", "Validate the Kubernetes specifications in ./k8s/production"),
        ("Transform to ECS", "Convert those specs to ECS format, output to ./output/prod-ecs"),
        ("Check namespaces", "What namespaces were processed?"),
        ("Generate Terraform", "Generate Terraform configurations for the ECS resources"),
        ("Validate ECS config", "Validate the generated ECS configuration"),
    ]
    
    for i, (step_name, request) in enumerate(workflow_steps, 1):
        print(f"Step {i}: {step_name}")
        print("-" * 70)
        print(f"User: {request}")
        print()
        
        response = agent.process_request(request)
        print(f"Agent: {response}")
        print()


def example_help_and_guidance():
    """
    Example 6: Getting help and guidance from the agent.
    
    This shows how to ask the agent for help and guidance on
    using the transformation tools.
    """
    print("=" * 70)
    print("Example 6: Help and Guidance")
    print("=" * 70)
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    # Ask for help
    print("Request 1: General help")
    print("-" * 70)
    request = "What can you help me with?"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Ask about specific transformation
    print("Request 2: Specific transformation help")
    print("-" * 70)
    request = "How do I convert Kubernetes to ECS?"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()
    
    # Ask about requirements
    print("Request 3: Requirements")
    print("-" * 70)
    request = "What do I need to convert ECS to Kubernetes?"
    print(f"User: {request}")
    print()
    
    response = agent.process_request(request)
    print(f"Agent: {response}")
    print()


def interactive_mode():
    """
    Example 7: True interactive mode.
    
    This provides a REPL-style interface for interacting with the agent.
    """
    print("=" * 70)
    print("Example 7: Interactive Mode (REPL)")
    print("=" * 70)
    print()
    
    print("Starting interactive session...")
    print("Type 'exit' to quit, 'help' for assistance")
    print()
    
    # Initialize the agent
    agent = SpecctlAgent()
    
    print("Agent ready! How can I help you?")
    print()
    
    # Interactive loop
    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()
            
            # Handle exit
            if user_input.lower() in ['exit', 'quit', 'q']:
                print("\nGoodbye!")
                break
            
            # Handle help
            if user_input.lower() == 'help':
                print("\nI can help you with:")
                print("  • Converting Kubernetes to ECS")
                print("  • Converting ECS to Kubernetes")
                print("  • Converting Docker Compose to Kubernetes")
                print("  • Reading and analyzing specifications")
                print("  • Validating configurations")
                print("\nJust tell me what you'd like to do!")
                print()
                continue
            
            if not user_input:
                continue
            
            # Process request
            print()
            response = agent.process_request(user_input)
            print(f"Agent: {response}")
            print()
            
        except KeyboardInterrupt:
            print("\n\nInterrupted. Type 'exit' to quit.")
            continue
        except EOFError:
            print("\n\nGoodbye!")
            break


def main():
    """Run all examples."""
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 18 + "Interactive Agent Usage Examples" + " " * 18 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    
    print("This script demonstrates interactive usage of the Specctl Agent.")
    print("The agent maintains conversation context and can handle complex")
    print("multi-turn workflows through natural language interaction.")
    print()
    
    # Check if strands_agents is available
    try:
        from strands_agents import Agent
        strands_available = True
    except ImportError:
        strands_available = False
        print("✗ Error: strands_agents package not installed.")
        print("  Install with: pip install strands-agents")
        print()
        sys.exit(1)
    
    # Menu
    print("Available examples:")
    print("  1. Simple single-turn interaction")
    print("  2. Multi-turn conversation")
    print("  3. Exploratory workflow")
    print("  4. Error handling and recovery")
    print("  5. Complex multi-step workflow")
    print("  6. Help and guidance")
    print("  7. Interactive mode (REPL)")
    print("  8. Run all examples (1-6)")
    print("  0. Exit")
    print()
    
    try:
        choice = input("Select an example (0-8): ").strip()
        print()
        
        if choice == "1":
            example_simple_interaction()
        elif choice == "2":
            example_multi_turn_conversation()
        elif choice == "3":
            example_exploratory_workflow()
        elif choice == "4":
            example_error_handling()
        elif choice == "5":
            example_complex_workflow()
        elif choice == "6":
            example_help_and_guidance()
        elif choice == "7":
            interactive_mode()
        elif choice == "8":
            example_simple_interaction()
            example_multi_turn_conversation()
            example_exploratory_workflow()
            example_error_handling()
            example_complex_workflow()
            example_help_and_guidance()
        elif choice == "0":
            print("Goodbye!")
            sys.exit(0)
        else:
            print("Invalid choice. Please select 0-8.")
            sys.exit(1)
        
        print()
        print("=" * 70)
        print("Example completed!")
        print("=" * 70)
        print()
        
    except KeyboardInterrupt:
        print("\n\nInterrupted. Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"Error running example: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
