# Specctl Agent Project Structure

This document describes the directory structure and organization of the Specctl Agent project.

## Directory Layout

```
specctl_agent/
├── __init__.py                    # Package initialization with version
├── README.md                      # Project documentation
├── setup.py                       # Package installation configuration
├── STRUCTURE.md                   # This file
│
├── agent.py                       # Main Strands agent implementation (Task 16)
├── tools.py                       # Strands tool definitions (Task 15)
├── models.py                      # Data models for resources (Task 2)
├── file_handler.py                # File I/O operations (Task 11)
├── aws_client.py                  # AWS integration (Task 12)
├── validation.py                  # Validation utilities (Task 14)
│
├── parsers/                       # Format parsers
│   ├── __init__.py
│   ├── k8s_parser.py             # Kubernetes parser (Task 4)
│   ├── ecs_parser.py             # ECS parser (Task 5)
│   └── docker_compose_parser.py  # Docker Compose parser (Task 6)
│
├── converters/                    # Resource converters
│   ├── __init__.py
│   └── resource_converter.py     # Resource conversion utilities (Task 3)
│
├── generators/                    # Output generators
│   ├── __init__.py
│   ├── ecs_generator.py          # ECS output generator (Task 8)
│   ├── k8s_generator.py          # Kubernetes output generator (Task 9)
│   └── terraform_generator.py    # Terraform generator (Task 10)
│
└── tests/                         # Test suite
    ├── __init__.py
    ├── test_setup.py              # Basic setup verification tests
    ├── test_converters.py         # Converter tests (Tasks 3.1-3.4)
    ├── test_parsers.py            # Parser tests (Tasks 4.1-6.3)
    ├── test_generators.py         # Generator tests (Tasks 8.1-10.1)
    ├── test_file_handler.py       # File handler tests (Tasks 11.1-11.6)
    ├── test_validation.py         # Validation tests (Tasks 14.1-14.2)
    ├── test_logging.py            # Logging tests (Tasks 13.1-13.2)
    ├── test_tools.py              # Tool tests (Tasks 15.1-15.3)
    ├── test_agent.py              # Agent tests (Task 16.1)
    └── integration/               # Integration tests (Task 18)
```

## Root Level Files

```
.
├── requirements.txt               # Python dependencies
├── pytest.ini                     # Pytest configuration
├── .gitignore                     # Git ignore patterns
└── specctl_agent/                 # Main package directory
```

## Dependencies

### Core Dependencies
- **strands-agents**: Strands SDK for building AI agents
- **strands-agents-tools**: Additional tools for Strands agents
- **boto3**: AWS SDK for Python
- **PyYAML**: YAML parsing and generation

### Testing Dependencies
- **pytest**: Testing framework
- **pytest-cov**: Coverage reporting
- **hypothesis**: Property-based testing
- **moto**: AWS service mocking

## Module Responsibilities

### Core Modules
- **agent.py**: Orchestrates transformations using Strands SDK and LLM
- **tools.py**: Defines Strands tools for transformation operations
- **models.py**: Data structures for K8s, ECS, and Docker Compose resources

### Parsers
- **k8s_parser.py**: Parses Kubernetes YAML specifications
- **ecs_parser.py**: Parses ECS task/service definitions from AWS
- **docker_compose_parser.py**: Parses Docker Compose YAML files

### Converters
- **resource_converter.py**: Converts resources between formats (CPU, memory, strategies)

### Generators
- **ecs_generator.py**: Generates ECS JSON task/service definitions
- **k8s_generator.py**: Generates Kubernetes YAML manifests
- **terraform_generator.py**: Generates Terraform configuration files

### Utilities
- **file_handler.py**: Reads/writes YAML, JSON, and Terraform files
- **aws_client.py**: Interacts with AWS APIs (ECS, ELB, SSM)
- **validation.py**: Validates inputs and configurations

## Testing Strategy

The test suite includes:
- **Unit tests**: Test individual functions and classes
- **Property-based tests**: Use Hypothesis to test properties across many inputs
- **Integration tests**: Test end-to-end transformation workflows

Tests are organized by module and marked with pytest markers:
- `@pytest.mark.unit`: Unit tests
- `@pytest.mark.property`: Property-based tests
- `@pytest.mark.integration`: Integration tests

## Next Steps

With the project structure in place, the next tasks involve:
1. Implementing data models (Task 2)
2. Building resource converters (Task 3)
3. Creating parsers for each format (Tasks 4-6)
4. Implementing generators (Tasks 8-10)
5. Building the Strands agent and tools (Tasks 15-16)
