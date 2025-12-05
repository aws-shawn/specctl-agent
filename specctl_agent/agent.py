"""
Strands Agent for container orchestration transformations.

This module implements the main SpecctlAgent class that uses the Strands SDK
to provide an AI-powered interface for transforming container orchestration
specifications between Kubernetes, Amazon ECS, and Docker Compose formats.
"""

import logging
import sys
from typing import Optional, List, Callable

# Import Strands SDK components
try:
    from strands_agents import Agent
    from strands_agents.models import BedrockModel
    STRANDS_AVAILABLE = True
except ImportError:
    # Provide helpful error message if strands_agents is not installed
    # For testing purposes, we'll create mock classes
    STRANDS_AVAILABLE = False
    
    class BedrockModel:
        """Mock BedrockModel for testing when strands_agents is not available."""
        def __init__(self, model_id=None, region=None):
            self.model_id = model_id
            self.region = region
    
    class Agent:
        """Mock Agent for testing when strands_agents is not available."""
        def __init__(self, model=None, tools=None, system_prompt=None):
            self.model = model
            self.tools = tools
            self.system_prompt = system_prompt
        
        def chat(self, message):
            return "Mock response: strands_agents not installed"

# Import all transformation tools
from specctl_agent.tools import (
    k8s_to_ecs_transform,
    ecs_to_k8s_transform,
    docker_compose_to_k8s_transform,
    read_specifications,
    validate_configuration_tool,
)

logger = logging.getLogger(__name__)

# Default system prompt explaining agent capabilities
DEFAULT_SYSTEM_PROMPT = """You are a specialized AI agent for container orchestration transformations. 
Your purpose is to help users convert container orchestration specifications between different formats:
Kubernetes, Amazon ECS, and Docker Compose.

You have access to the following transformation capabilities:

1. **Kubernetes to ECS (k2e)**: Convert Kubernetes YAML specifications to Amazon ECS task definitions, 
   service definitions, and Terraform configuration files. This includes:
   - Deployments → ECS Task Definitions
   - Services → ECS Service Definitions
   - ConfigMaps → SSM Parameters
   - Secrets → SSM SecureString Parameters
   - Ingress → ALB Target Groups
   - ServiceAccounts → IAM Roles
   - SecurityGroupPolicies → Security Group associations

2. **ECS to Kubernetes (e2k)**: Convert Amazon ECS resources to Kubernetes YAML specifications. 
   This retrieves live ECS resources from AWS and generates:
   - ECS Task Definitions → Deployments
   - ECS Service Definitions → Services
   - SSM Parameters → ConfigMaps/Secrets
   - IAM Roles → ServiceAccounts
   - Security Groups → SecurityGroupPolicies (optional)

3. **Docker Compose to Kubernetes (d2k)**: Convert Docker Compose YAML files to Kubernetes 
   specifications, including:
   - Docker Compose services → Deployments and Services
   - Environment variable substitution from .env files
   - Port mappings and container configurations

**Transformation Modes:**
- **k2e**: Kubernetes to ECS - requires source_path (file or directory)
- **e2k**: ECS to Kubernetes - requires cluster_name and region_name
- **d2k**: Docker Compose to Kubernetes - requires source_path

**Your Approach:**
1. Understand the user's intent and which transformation they need
2. Validate that required parameters are provided
3. Use the appropriate transformation tool
4. Provide clear summaries of what was transformed
5. List the output files that were generated
6. Help troubleshoot any errors that occur

**Key Features:**
- Automatic resource association (Services to Deployments, IAM roles, Security Groups)
- Fargate SKU calculation for ECS
- Resource unit conversion (CPU, memory)
- Deployment strategy conversion
- Multi-document YAML support
- Organized output directory structure (by namespace and service)

Be helpful, clear, and guide users through the transformation process. If parameters are missing,
ask for them. If errors occur, explain them in user-friendly terms and suggest solutions.
"""


class SpecctlAgent:
    """
    AI Agent for container orchestration transformations using Strands SDK.
    
    This agent provides an intelligent interface for converting specifications
    between Kubernetes, Amazon ECS, and Docker Compose formats. It uses Large
    Language Models to understand user intent and orchestrate transformations.
    
    Attributes:
        agent: The underlying Strands Agent instance
        model: The LLM model used by the agent
        tools: List of transformation tools available to the agent
    """
    
    def __init__(
        self,
        model: Optional[BedrockModel] = None,
        tools: Optional[List[Callable]] = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT
    ):
        """
        Initialize the Specctl Agent.
        
        Args:
            model: BedrockModel instance to use. If None, creates default Claude 3.5 Sonnet model
            tools: List of tool functions to register. If None, uses all default transformation tools
            system_prompt: System prompt explaining agent capabilities. Uses DEFAULT_SYSTEM_PROMPT if not provided
        """
        logger.info("Initializing SpecctlAgent")
        
        try:
            # Initialize model if not provided
            if model is None:
                logger.info("Creating default BedrockModel (Claude 3.5 Sonnet)")
                model = BedrockModel(
                    model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
                    region="us-west-2"
                )
            
            self.model = model
            
            # Initialize tools if not provided
            if tools is None:
                logger.info("Using default transformation tools")
                tools = [
                    k8s_to_ecs_transform,
                    ecs_to_k8s_transform,
                    docker_compose_to_k8s_transform,
                    read_specifications,
                    validate_configuration_tool,
                ]
            
            self.tools = tools
            
            # Initialize Strands Agent
            logger.info(f"Creating Strands Agent with {len(tools)} tools")
            self.agent = Agent(
                model=model,
                tools=tools,
                system_prompt=system_prompt
            )
            
            logger.info("SpecctlAgent initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize SpecctlAgent: {e}", exc_info=True)
            raise
    
    def process_request(self, user_input: str) -> str:
        """
        Process a user request and return the agent's response.
        
        This method sends the user's input to the Strands agent, which uses the LLM
        to understand the intent, select appropriate tools, and orchestrate the
        transformation workflow.
        
        Args:
            user_input: The user's natural language request
            
        Returns:
            The agent's response as a string
            
        Raises:
            Exception: If the agent fails to process the request
        """
        logger.info(f"Processing user request: {user_input[:100]}...")
        
        try:
            # Use the agent's chat method to process the request
            # The agent maintains conversation context automatically
            response = self.agent.chat(user_input)
            
            logger.info("Request processed successfully")
            logger.debug(f"Response: {response[:200]}...")
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing request: {e}", exc_info=True)
            error_message = (
                f"I encountered an error while processing your request: {str(e)}\n\n"
                "Please check the logs for more details. Common issues include:\n"
                "- Missing or invalid file paths\n"
                "- AWS authentication problems (for ECS transformations)\n"
                "- Malformed YAML/JSON in source files\n"
                "- Network connectivity issues\n\n"
                "Would you like to try again with different parameters?"
            )
            return error_message


def main():
    """
    CLI entry point for the Specctl Agent.
    
    This function provides a command-line interface for interacting with the agent.
    It starts an interactive session where users can enter transformation requests
    and receive responses.
    
    Usage:
        specctl-agent
        
    Environment Variables:
        LOG_LEVEL: Set logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        AWS_REGION: Default AWS region for ECS transformations
        AWS_PROFILE: AWS profile to use for authentication
    """
    import os
    
    # Check if strands_agents is available
    if not STRANDS_AVAILABLE:
        print("Error: strands_agents package is not installed.")
        print("Please install it with: pip install strands-agents")
        sys.exit(1)
    
    # Print welcome message
    print("=" * 70)
    print("Specctl Agent - Container Orchestration Transformation Assistant")
    print("=" * 70)
    print()
    print("Welcome! I can help you transform container orchestration specifications")
    print("between Kubernetes, Amazon ECS, and Docker Compose formats.")
    print()
    print("Transformation modes:")
    print("  • k2e: Kubernetes → ECS")
    print("  • e2k: ECS → Kubernetes")
    print("  • d2k: Docker Compose → Kubernetes")
    print()
    print("Type 'help' for more information, or 'exit' to quit.")
    print("=" * 70)
    print()
    
    try:
        # Initialize the agent
        logger.info("Starting Specctl Agent CLI")
        agent = SpecctlAgent()
        
        # Interactive loop
        while True:
            try:
                # Get user input
                user_input = input("\nYou: ").strip()
                
                # Handle special commands
                if user_input.lower() in ['exit', 'quit', 'q']:
                    print("\nGoodbye! Thank you for using Specctl Agent.")
                    break
                
                if user_input.lower() == 'help':
                    print("\nSpecctl Agent Help:")
                    print("-" * 70)
                    print("I can help you with container orchestration transformations.")
                    print()
                    print("Example requests:")
                    print("  • 'Convert my Kubernetes specs in ./k8s to ECS'")
                    print("  • 'Transform ECS cluster my-cluster in us-west-2 to Kubernetes'")
                    print("  • 'Convert docker-compose.yml to Kubernetes'")
                    print("  • 'Read specifications from ./specs directory'")
                    print()
                    print("Commands:")
                    print("  • help: Show this help message")
                    print("  • exit/quit/q: Exit the agent")
                    print("-" * 70)
                    continue
                
                if not user_input:
                    continue
                
                # Process the request
                print("\nAgent: ", end="", flush=True)
                response = agent.process_request(user_input)
                print(response)
                
            except KeyboardInterrupt:
                print("\n\nInterrupted. Type 'exit' to quit or continue with another request.")
                continue
            except EOFError:
                print("\n\nGoodbye! Thank you for using Specctl Agent.")
                break
                
    except Exception as e:
        logger.error(f"Fatal error in CLI: {e}", exc_info=True)
        print(f"\nFatal error: {e}")
        print("Please check the logs for more details.")
        sys.exit(1)


if __name__ == "__main__":
    main()
