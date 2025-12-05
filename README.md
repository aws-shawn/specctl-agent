# Specctl Agent

An AI-powered agent for transforming container orchestration specifications between Kubernetes, Amazon ECS, and Docker Compose formats.

## Overview

Specctl Agent is built with the [Strands Agent SDK](https://github.com/strands-agents) and leverages Large Language Models to provide intelligent, natural language-driven transformations of container orchestration resources. It replaces the original CLI-based `specctl` tool with a modern, AI-powered approach.

## Features

### Transformation Modes

- **Kubernetes to ECS (k2e)**: Convert K8s Deployments, Services, ConfigMaps, Secrets, and Ingress resources to ECS Task Definitions, Service Definitions, and Terraform configurations
- **ECS to Kubernetes (e2k)**: Convert ECS resources to Kubernetes manifests with proper resource mappings
- **Docker Compose to Kubernetes (d2k)**: Transform Docker Compose files to Kubernetes Deployments and Services

### Key Capabilities

- **Natural Language Interface**: Interact using plain English instead of complex CLI flags
- **Intelligent Transformations**: LLM understands context and makes smart conversion decisions
- **AWS Integration**: Retrieves live ECS resources directly from AWS for conversion
- **Terraform Generation**: Produces infrastructure-as-code for ECS deployments
- **Comprehensive Testing**: Property-based tests ensure correctness across many inputs
- **Validation**: Built-in validation for configurations, file paths, and AWS credentials

### Supported Resources

**Kubernetes → ECS:**
- ✅ Deployments and ReplicaSets
- ✅ Services (ClusterIP, LoadBalancer)
- ✅ Ingress (AWS ALB with HTTP/HTTPS)
- ✅ ConfigMaps → SSM Parameters
- ✅ Secrets → SSM SecureString Parameters
- ✅ ServiceAccounts → IAM Roles
- ✅ SecurityGroupPolicies → Security Groups
- ✅ Init Containers
- ✅ Named Ports
- ✅ Resource Limits/Requests → Fargate SKU

**ECS → Kubernetes:**
- ✅ Task Definitions → Deployments
- ✅ Service Definitions → Services
- ✅ Load Balancers → Ingress
- ✅ SSM Parameters → ConfigMaps/Secrets
- ✅ Task IAM Roles → ServiceAccounts
- ✅ Security Groups → SecurityGroupPolicies
- ✅ CloudMap Namespaces → K8s Namespaces

**Docker Compose → Kubernetes:**
- ✅ Services → Deployments + Services
- ✅ Environment Variables
- ✅ Build Configurations
- ✅ Port Mappings
- ✅ Dependencies

## Installation

### Prerequisites

- Python 3.10 or higher (required by strands-agents)
- AWS credentials (for ECS transformations)
- Terraform (for deploying generated infrastructure)

### Setup

```bash
# Clone the repository
git clone https://github.com/aws-shawn/specctl-agent.git
cd specctl-agent

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install the agent
cd specctl-agent
pip install -e .
```

### AWS Configuration

For ECS to Kubernetes transformations, configure AWS credentials:

```bash
export AWS_ACCESS_KEY_ID=your_access_key
export AWS_SECRET_ACCESS_KEY=your_secret_key
export AWS_REGION=us-west-2
```

Or use AWS CLI configuration:
```bash
aws configure
```

## Usage

### Python API

```python
from specctl_agent import SpecctlAgent

# Initialize the agent
agent = SpecctlAgent()

# Kubernetes to ECS transformation
response = agent.process_request(
    "Convert my Kubernetes deployment in ./k8s/deployment.yaml to ECS format"
)
print(response)

# ECS to Kubernetes transformation
response = agent.process_request(
    "Convert services from my ECS cluster 'production' in us-west-2 to Kubernetes"
)
print(response)

# Docker Compose to Kubernetes
response = agent.process_request(
    "Transform my docker-compose.yml to Kubernetes manifests"
)
print(response)
```

### Interactive Mode

```python
from specctl_agent import SpecctlAgent

agent = SpecctlAgent()

# Multi-turn conversation
agent.process_request("I want to migrate my app from Kubernetes to ECS")
agent.process_request("The deployment is in ./k8s/app.yaml")
agent.process_request("Generate the Terraform files too")
```

## Project Structure

```
specctl/
├── specctl_agent/              # Main agent package
│   ├── agent.py                # Strands agent implementation
│   ├── tools.py                # Agent tool definitions
│   ├── models.py               # Data models
│   ├── validation.py           # Validation utilities
│   ├── file_handler.py         # File I/O operations
│   ├── aws_client.py           # AWS integration
│   ├── parsers/                # Format parsers
│   │   ├── k8s_parser.py       # Kubernetes parser
│   │   ├── ecs_parser.py       # ECS parser
│   │   └── docker_compose_parser.py
│   ├── converters/             # Resource converters
│   │   └── resource_converter.py
│   ├── generators/             # Output generators
│   │   ├── ecs_generator.py    # ECS JSON generator
│   │   ├── k8s_generator.py    # Kubernetes YAML generator
│   │   └── terraform_generator.py
│   └── tests/                  # Comprehensive test suite
├── terraform/                  # Terraform modules
│   ├── core-infra/            # ECS cluster infrastructure
│   ├── ecs-lb-service/        # Load-balanced service module
│   ├── ecs-backend-service/   # Backend service module
│   └── namespaces/            # CloudMap namespace module
├── archive/                    # Legacy CLI tool (archived)
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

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

# Run property-based tests
pytest -k "property"
```

### Test Coverage

The project maintains high test coverage with:
- **Unit tests** for individual components
- **Property-based tests** using Hypothesis for correctness verification
- **Integration tests** for end-to-end workflows

Current coverage: **81%** overall, **91%** on validation module

### Adding New Features

1. Update requirements in `.kiro/specs/strands-specctl-agent/requirements.md`
2. Update design in `.kiro/specs/strands-specctl-agent/design.md`
3. Add tasks to `.kiro/specs/strands-specctl-agent/tasks.md`
4. Implement the feature with tests
5. Run the test suite to ensure correctness

## Architecture

### Design Principles

1. **Correctness First**: Property-based testing ensures transformations are correct
2. **Modular Design**: Clear separation between parsing, conversion, and generation
3. **Validation**: Comprehensive input validation before transformation
4. **Error Handling**: Graceful error handling with informative messages
5. **Extensibility**: Easy to add new resource types and transformation modes

### Transformation Pipeline

```
Input → Validation → Parsing → Conversion → Generation → Output
  ↓         ↓           ↓          ↓            ↓          ↓
Files   Config      Models    Transform    Format     Files
        Check       Extract   Resources    Output     Write
```

## Examples

### Example 1: Simple Kubernetes to ECS

```python
agent = SpecctlAgent()
agent.process_request("""
Convert the nginx deployment in ./k8s/nginx.yaml to ECS.
Output to ./output directory.
Use terraform modules from ./terraform.
""")
```

### Example 2: ECS Cluster to Kubernetes

```python
agent = SpecctlAgent()
agent.process_request("""
Convert all services from ECS cluster 'production' in us-west-2 to Kubernetes.
Create security group policies for the pods.
""")
```

### Example 3: Docker Compose Migration

```python
agent = SpecctlAgent()
agent.process_request("""
Transform my docker-compose.yml to Kubernetes.
Use the .env file for environment variable substitution.
""")
```

## Terraform Deployment

After generating ECS resources, deploy using Terraform:

```bash
# Create ECS cluster infrastructure
cd terraform/core-infra
terraform init
terraform apply

# Deploy generated services
cd ../../output/namespaces
terraform init && terraform apply

cd ../default/my-service
terraform init && terraform apply
```

## Troubleshooting

### Common Issues

**AWS Credentials Not Found**
```bash
# Set environment variables
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-west-2
```

**File Not Found**
- Ensure file paths are relative to current working directory
- Use absolute paths if needed
- Check file permissions

**Invalid Transformation Mode**
- Valid modes: `k2e`, `e2k`, `d2k`
- Mode is automatically detected from context in natural language

**Terraform Module Not Found**
- Ensure terraform modules are in `./terraform` directory
- Check module names match expected structure

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Areas for Contribution

- Additional resource type support
- New transformation modes
- Performance optimizations
- Documentation improvements
- Bug fixes and testing

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- Built with [Strands Agent SDK](https://github.com/strands-agents)
- Original `specctl` CLI tool (now archived) provided the foundation
- AWS Labs for supporting open source infrastructure tools

## Support

- **Issues**: [GitHub Issues](https://github.com/awslabs/specctl/issues)
- **Discussions**: [GitHub Discussions](https://github.com/awslabs/specctl/discussions)
- **Documentation**: See `specctl_agent/README.md` for detailed API docs

## Legacy Tool

The original CLI-based `specctl` tool has been archived to `archive/` directory. See `archive/README.md` for details on the legacy implementation.

---

**Note**: This is an AI-powered tool that automates much of the container orchestration migration process. However, inherent differences between platforms may require manual adjustments. Always test in non-production environments first.
