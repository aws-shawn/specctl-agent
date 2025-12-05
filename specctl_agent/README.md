# Specctl Agent

An AI Agent built with Strands SDK for transforming container orchestration specifications between Kubernetes, Amazon ECS, and Docker Compose formats.

## Overview

The Specctl Agent leverages Large Language Models to understand user intent and perform intelligent transformations of container orchestration specifications. It provides natural language interaction for complex infrastructure-as-code conversions.

## Features

- **Kubernetes to ECS**: Convert K8s Deployments, Services, ConfigMaps, Secrets, and Ingress to ECS Task Definitions, Service Definitions, and Terraform configurations
- **ECS to Kubernetes**: Convert ECS resources to Kubernetes manifests with proper resource mappings
- **Docker Compose to Kubernetes**: Transform Docker Compose files to Kubernetes Deployments and Services
- **Intelligent Transformations**: Uses LLM to understand context and make smart conversion decisions
- **AWS Integration**: Retrieves live ECS resources for conversion
- **Terraform Generation**: Produces infrastructure-as-code for ECS deployments

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager
- AWS credentials (for ECS transformations)
- Terraform (optional, for deploying generated infrastructure)

### Install from Source

```bash
# Clone the repository
git clone https://github.com/awslabs/specctl.git
cd specctl

# Create and activate virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install the package in development mode
cd specctl_agent
pip install -e .
```

### Install Dependencies Only

```bash
pip install strands-agents boto3 pyyaml hypothesis pytest
```

## Configuration

### AWS Credentials

For ECS to Kubernetes transformations, configure AWS credentials:

**Option 1: Environment Variables**
```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=us-west-2
```

**Option 2: AWS CLI Configuration**
```bash
aws configure
```

**Option 3: IAM Role (when running on EC2/ECS)**
The agent will automatically use the instance IAM role.

### Environment Variables

- `AWS_ACCESS_KEY_ID`: AWS access key for authentication
- `AWS_SECRET_ACCESS_KEY`: AWS secret key for authentication
- `AWS_REGION`: Default AWS region (e.g., us-west-2)
- `AWS_PROFILE`: AWS CLI profile to use
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)

## Usage

### Quick Start

```python
from specctl_agent import SpecctlAgent

# Initialize the agent
agent = SpecctlAgent()

# Process a transformation request
response = agent.process_request(
    "Convert my Kubernetes deployment in ./k8s/deployment.yaml to ECS format"
)
print(response)
```

### Kubernetes to ECS Transformation

```python
from specctl_agent.tools import k8s_to_ecs_transform

# Direct tool usage
result = k8s_to_ecs_transform(
    source_path="./k8s/deployment.yaml",
    output_directory="./output/ecs",
    tf_modules_directory="./terraform",
    namespaces=["production", "staging"]  # Optional: filter namespaces
)

if result["status"] == "success":
    print(f"Generated {result['results']['files_generated_count']} files")
    for file_path in result["files_generated"]:
        print(f"  • {file_path}")
```

### ECS to Kubernetes Transformation

```python
from specctl_agent.tools import ecs_to_k8s_transform

# Requires AWS credentials
result = ecs_to_k8s_transform(
    cluster_name="my-ecs-cluster",
    region_name="us-west-2",
    output_directory="./output/k8s",
    create_security_group_policies=True  # Optional
)

if result["status"] == "success":
    print(f"Processed {result['results']['services_processed']} services")
```

### Docker Compose to Kubernetes Transformation

```python
from specctl_agent.tools import docker_compose_to_k8s_transform

result = docker_compose_to_k8s_transform(
    source_path="./docker-compose.yml",
    output_directory="./output/k8s",
    env_file="./.env"  # Optional: for variable substitution
)

if result["status"] == "success":
    print(f"Generated {result['results']['deployments_generated']} deployments")
```

### Interactive Agent Usage

```python
from specctl_agent import SpecctlAgent

agent = SpecctlAgent()

# Multi-turn conversation
agent.process_request("I want to migrate my app from Kubernetes to ECS")
agent.process_request("The deployment is in ./k8s/app.yaml")
agent.process_request("Generate the Terraform files too")
```

### Command Line Interface

```bash
# Start interactive CLI
python -m specctl_agent.agent

# Or if installed
specctl-agent
```

## Examples

The `examples/` directory contains comprehensive examples:

- **k8s_to_ecs_example.py**: Kubernetes to ECS transformation examples
- **ecs_to_k8s_example.py**: ECS to Kubernetes transformation examples
- **docker_compose_to_k8s_example.py**: Docker Compose to Kubernetes examples
- **interactive_agent_example.py**: Interactive agent usage examples

Run an example:
```bash
cd specctl_agent/examples
python k8s_to_ecs_example.py
```

## API Reference

### SpecctlAgent

Main agent class for orchestrating transformations.

```python
class SpecctlAgent:
    def __init__(
        self,
        model: Optional[BedrockModel] = None,
        tools: Optional[List[Callable]] = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT
    ):
        """Initialize the Specctl Agent."""
        
    def process_request(self, user_input: str) -> str:
        """Process a user request and return response."""
```

### Transformation Tools

#### k8s_to_ecs_transform

```python
def k8s_to_ecs_transform(
    source_path: str,
    output_directory: str = "./output",
    tf_modules_directory: str = "./terraform",
    namespaces: Optional[List[str]] = None
) -> dict:
    """Transform Kubernetes specifications to ECS format."""
```

**Parameters:**
- `source_path`: Path to Kubernetes YAML file or directory
- `output_directory`: Directory for output files (default: "./output")
- `tf_modules_directory`: Path to Terraform modules (default: "./terraform")
- `namespaces`: Optional list of namespaces to filter

**Returns:**
Dictionary with:
- `status`: "success" or "error"
- `results`: Summary of transformation
- `files_generated`: List of generated file paths
- `errors`: List of error messages

#### ecs_to_k8s_transform

```python
def ecs_to_k8s_transform(
    cluster_name: str,
    region_name: str,
    output_directory: str = "./output",
    create_security_group_policies: bool = False
) -> dict:
    """Transform ECS specifications to Kubernetes format."""
```

**Parameters:**
- `cluster_name`: ECS cluster name
- `region_name`: AWS region (e.g., "us-west-2")
- `output_directory`: Directory for output files (default: "./output")
- `create_security_group_policies`: Generate SecurityGroupPolicy resources (default: False)

#### docker_compose_to_k8s_transform

```python
def docker_compose_to_k8s_transform(
    source_path: str,
    output_directory: str = "./output",
    env_file: Optional[str] = None
) -> dict:
    """Transform Docker Compose specifications to Kubernetes format."""
```

**Parameters:**
- `source_path`: Path to Docker Compose YAML file
- `output_directory`: Directory for output files (default: "./output")
- `env_file`: Optional path to environment file for variable substitution

## Development

### Running Tests

```bash
# Activate virtual environment
source venv/bin/activate

# Run all tests
pytest

# Run with coverage
pytest --cov=specctl_agent

# Run specific test file
pytest specctl_agent/tests/test_validation.py

# Run property-based tests only
pytest -k "property"

# Generate HTML coverage report
pytest --cov=specctl_agent --cov-report=html
```

### Test Coverage

The project maintains high test coverage with:
- **Unit tests** for individual components
- **Property-based tests** using Hypothesis for correctness verification
- **Integration tests** for end-to-end workflows

Current coverage: **81%** overall

### Project Structure

```
specctl_agent/
├── __init__.py           # Package initialization
├── agent.py              # Main Strands agent
├── tools.py              # Strands tool definitions
├── models.py             # Data models
├── validation.py         # Validation utilities
├── file_handler.py       # File I/O operations
├── aws_client.py         # AWS integration
├── setup.py              # Setup configuration
├── parsers/              # Format parsers
│   ├── __init__.py
│   ├── k8s_parser.py     # Kubernetes parser
│   ├── ecs_parser.py     # ECS parser
│   └── docker_compose_parser.py
├── converters/           # Resource converters
│   ├── __init__.py
│   └── resource_converter.py
├── generators/           # Output generators
│   ├── __init__.py
│   ├── ecs_generator.py  # ECS JSON generator
│   ├── k8s_generator.py  # Kubernetes YAML generator
│   └── terraform_generator.py
├── examples/             # Example scripts
│   ├── __init__.py
│   ├── k8s_to_ecs_example.py
│   ├── ecs_to_k8s_example.py
│   ├── docker_compose_to_k8s_example.py
│   └── interactive_agent_example.py
└── tests/                # Test suite
    ├── __init__.py
    ├── test_agent.py
    ├── test_agent_property.py
    ├── test_tools.py
    ├── test_validation.py
    └── ...
```

## Troubleshooting

### Common Issues

#### AWS Credentials Not Found

**Problem:** `NoCredentialsError` or `Unable to locate credentials`

**Solution:**
```bash
# Set environment variables
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-west-2

# Or configure AWS CLI
aws configure
```

#### File Not Found

**Problem:** `FileNotFoundError` when reading specifications

**Solution:**
- Ensure file paths are relative to current working directory
- Use absolute paths if needed: `/full/path/to/file.yaml`
- Check file permissions: `ls -la path/to/file.yaml`

#### Invalid Transformation Mode

**Problem:** Validation error for transformation mode

**Solution:**
- Valid modes: `k2e` (Kubernetes to ECS), `e2k` (ECS to Kubernetes), `d2k` (Docker Compose to Kubernetes)
- Mode is automatically detected from context in natural language

#### Terraform Module Not Found

**Problem:** Cannot find Terraform modules

**Solution:**
- Ensure terraform modules are in `./terraform` directory
- Check module names match expected structure:
  - `terraform/ecs-lb-service/` for load-balanced services
  - `terraform/ecs-backend-service/` for backend services
  - `terraform/namespaces/` for namespace resources

#### Strands Agents Not Installed

**Problem:** `ImportError: No module named 'strands_agents'`

**Solution:**
```bash
pip install strands-agents
```

#### AWS API Rate Limiting

**Problem:** `ThrottlingException` or rate limit errors

**Solution:**
- The agent implements exponential backoff automatically
- Wait a few minutes and retry
- Consider requesting a rate limit increase from AWS

#### Invalid Fargate SKU

**Problem:** CPU/memory combination not valid for Fargate

**Solution:**
- The agent automatically calculates valid Fargate SKUs
- If you see this error, check the source specifications for extremely large or small resource values
- Valid Fargate SKUs: https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task-cpu-memory-error.html

### Debug Mode

Enable debug logging for detailed information:

```bash
export LOG_LEVEL=DEBUG
python your_script.py
```

Or in code:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Getting Help

- **Issues**: [GitHub Issues](https://github.com/awslabs/specctl/issues)
- **Discussions**: [GitHub Discussions](https://github.com/awslabs/specctl/discussions)
- **Documentation**: See main README.md for project overview

## Requirements

- Python 3.8+
- AWS credentials (for ECS to K8s transformations)
- Strands SDK (`strands-agents`)
- boto3 for AWS integration
- PyYAML for YAML parsing
- Hypothesis for property-based testing (development)

## License

Apache 2.0 - See LICENSE file for details
