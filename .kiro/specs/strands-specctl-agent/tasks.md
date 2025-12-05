# Implementation Plan

## Current Status

**Completed (Tasks 1-10):**
- ✅ Project structure and dependencies
- ✅ Core data models (models.py)
- ✅ Resource converter utilities with property tests
- ✅ Kubernetes parser with property tests
- ✅ ECS parser with property tests
- ✅ Docker Compose parser with property tests
- ✅ Service-deployment association logic with property tests
- ✅ ECS generators with property tests
- ✅ Kubernetes generators with property tests
- ✅ Terraform generator with property tests

**Remaining (Tasks 11-20):**
- ⏳ File I/O handler (task 11)
- ⏳ AWS client integration (task 12)
- ⏳ Logging configuration (task 13)
- ⏳ Validation utilities (task 14)
- ⏳ Strands tools (task 15)
- ⏳ Main agent (task 16)
- ⏳ Checkpoints and integration tests (tasks 17-18)
- ⏳ Examples and documentation (tasks 19-20)

**Test Coverage:** 68/68 tests passing, ~80% code coverage on implemented modules

---

- [x] 1. Set up project structure and dependencies
  - Create directory structure for the agent project
  - Set up Python package with __init__.py files
  - Create requirements.txt with core dependencies (strands-agents, strands-agents-tools, boto3, pyyaml)
  - Create setup.py for package installation
  - Set up testing dependencies (pytest, hypothesis, pytest-cov, moto)
  - _Requirements: 1.1, 1.2_

- [x] 2. Implement core data models
  - Create models.py with dataclasses for Kubernetes resources (K8sDeployment, K8sService, K8sContainer, etc.)
  - Create dataclasses for ECS resources (ECSTaskDefinition, ECSServiceDefinition, ECSContainer, etc.)
  - Create dataclasses for Docker Compose resources (DockerComposeService)
  - Create TransformationContext dataclass for configuration
  - _Requirements: All requirements (data foundation)_

- [x] 3. Implement resource converter utilities
  - Create converters/resource_converter.py
  - Implement convert_cpu_k8s_to_ecs() function
  - Implement convert_memory_k8s_to_ecs() function
  - Implement calculate_fargate_sku() function with SKU validation
  - Implement convert_deployment_strategy_k8s_to_ecs() function
  - Implement convert_deployment_strategy_ecs_to_k8s() function
  - Implement k8s_conform_name() function for name sanitization
  - _Requirements: 2.3, 2.4, 2.5, 2.16, 2.17, 3.7, 3.8, 3.16_


- [x] 3.1 Write property test for CPU conversion
  - **Property 1: CPU conversion consistency**
  - **Validates: Requirements 2.3**

- [x] 3.2 Write property test for memory conversion
  - **Property 2: Memory conversion consistency**
  - **Validates: Requirements 2.4**

- [x] 3.3 Write property test for Fargate SKU validity
  - **Property 3: Fargate SKU validity**
  - **Validates: Requirements 2.5**

- [x] 3.4 Write property test for deployment strategy conversions
  - **Property 7: Deployment strategy conversion K8s to ECS**
  - **Property 8: Deployment strategy conversion ECS to K8s**
  - **Validates: Requirements 2.16, 2.17, 3.7, 3.8**

- [x] 4. Implement Kubernetes parser
  - Create parsers/k8s_parser.py
  - Implement parse_deployment() method
  - Implement parse_service() method
  - Implement parse_configmap() method with SSM path formatting
  - Implement parse_secret() method with base64 handling
  - Implement parse_ingress() method
  - Implement parse_service_account() method
  - Implement parse_security_group_policy() method
  - Implement parse_pod() method
  - Implement container resource handler
  - Implement container spec handler with port mappings
  - Implement deployment strategy handler
  - _Requirements: 2.1, 2.2, 2.6, 2.8, 2.9, 2.11, 2.12, 2.13, 2.14, 2.15, 2.16, 2.17, 2.18, 2.19_

- [x] 4.1 Write property test for resource type preservation
  - **Property 11: Resource type preservation**
  - **Validates: Requirements 2.1**

- [x] 4.2 Write property test for container field completeness
  - **Property 12: Container field completeness**
  - **Validates: Requirements 2.2**

- [x] 4.3 Write property test for ConfigMap to SSM path format
  - **Property 5: ConfigMap to SSM path format**
  - **Validates: Requirements 2.8**

- [x] 4.4 Write property test for Secret encoding round-trip
  - **Property 6: Secret encoding round-trip**
  - **Validates: Requirements 2.9**

- [x] 4.5 Write property test for environment variable expansion
  - **Property 9: Environment variable expansion completeness**
  - **Validates: Requirements 2.19**

- [x] 4.6 Write property test for named port resolution
  - **Property 10: Named port resolution**
  - **Validates: Requirements 2.14**

- [x] 5. Implement ECS parser
  - Create parsers/ecs_parser.py
  - Implement parse_task_definition() method
  - Implement parse_service_definition() method
  - Implement parse_target_group() method
  - Implement get_pod_iam() helper for IAM role extraction
  - Implement get_pod_sgp() helper for security group extraction
  - Implement get_pod_containers() helper for container conversion
  - Implement ingress_parser() for target group to Ingress conversion
  - Implement ssm_secret_parser() for parameter to ConfigMap/Secret conversion
  - Implement namespace_parser() for CloudMap namespace extraction
  - _Requirements: 3.2, 3.3, 3.4, 3.5, 3.6, 3.9, 3.10, 3.11, 3.12, 3.13, 3.14, 3.15, 3.16, 3.17_

- [x] 5.1 Write property test for SSM parameter type mapping
  - **Property 13: SSM parameter type mapping**
  - **Validates: Requirements 3.10, 3.11**

- [x] 5.2 Write property test for IAM role preservation
  - **Property 15: IAM role preservation**
  - **Validates: Requirements 2.12, 3.4**

- [x] 5.3 Write property test for CloudMap namespace extraction
  - **Property 21: CloudMap namespace extraction**
  - **Validates: Requirements 3.17**

- [x] 5.4 Write property test for HTTPS listener certificate inclusion
  - **Property 19: HTTPS listener certificate inclusion**
  - **Validates: Requirements 3.14**

- [x] 5.5 Write property test for tag to label conversion
  - **Property 20: Tag to label conversion conformance**
  - **Validates: Requirements 3.16**

- [x] 6. Implement Docker Compose parser
  - Create parsers/docker_compose_parser.py
  - Implement parse_service() method
  - Implement substitute_env_vars() method for variable substitution
  - Implement build reference lookup logic
  - Implement environment file loading
  - Add validation for missing images and build references
  - Add warning logging for missing environment variables
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7_

- [x] 6.1 Write property test for Docker Compose field parsing
  - **Property 22: Docker Compose field parsing**
  - **Validates: Requirements 4.1**

- [x] 6.2 Write property test for environment variable substitution
  - **Property 23: Environment variable substitution**
  - **Validates: Requirements 4.3**

- [x] 6.3 Write property test for missing environment variable warnings
  - **Property 24: Missing environment variable warnings**
  - **Validates: Requirements 4.4**

- [x] 7. Implement service-deployment association logic
  - Add associate_svc_to_dep() function to k8s_parser.py
  - Implement label selector matching with check_subset() helper
  - Implement merge_services() function for duplicate service handling
  - Implement associate_task_iam_role() function
  - Implement associate_sgp_to_pod() function for security group association
  - Implement handle_named_ports() function
  - Implement configure_lb_health_check() function
  - _Requirements: 2.6, 2.7, 2.12, 2.13, 2.14, 2.15_

- [x] 7.1 Write property test for service-deployment association
  - **Property 4: Service-Deployment association correctness**
  - **Validates: Requirements 2.6**

- [x] 7.2 Write property test for security group association
  - **Property 16: Security group association**
  - **Validates: Requirements 2.13**

- [x] 8. Implement ECS generators
  - Create generators/ecs_generator.py
  - Implement generate_task_definition() method
  - Implement generate_service_definition() method
  - Implement generate_terraform_tfvars() method
  - Add JSON formatting and validation
  - _Requirements: 2.10, 5.1, 5.2, 5.7_

- [x] 8.1 Write property test for load balancer type translation
  - **Property 14: Load balancer type translation**
  - **Validates: Requirements 2.10, 3.6**

- [x] 8.2 Write property test for Terraform file generation
  - **Property 26: Terraform file generation**
  - **Validates: Requirements 5.1**

- [x] 9. Implement Kubernetes generators
  - Create generators/k8s_generator.py
  - Implement generate_deployment() method
  - Implement generate_service() method
  - Implement generate_configmap() method
  - Implement generate_secret() method
  - Implement generate_ingress() method
  - Implement generate_service_account() method
  - Implement generate_security_group_policy() method
  - Add YAML formatting and validation
  - _Requirements: 3.2, 3.3, 3.4, 3.5, 3.6, 3.9, 3.10, 3.11, 3.12, 3.13, 3.14, 3.15_

- [x] 9.1 Write property test for Ingress field extraction
  - **Property 17: Ingress field extraction**
  - **Validates: Requirements 2.11**

- [x] 9.2 Write property test for target group to Ingress translation
  - **Property 18: Target group to Ingress translation**
  - **Validates: Requirements 3.12**

- [x] 10. Implement Terraform generator
  - Create generators/terraform_generator.py
  - Implement generate_namespace_terraform() method
  - Implement copy_terraform_modules() method
  - Implement module file selection logic (ecs-lb-service vs ecs-backend-service)
  - Add support for custom module name mappings
  - _Requirements: 5.2, 5.3, 5.4, 5.5, 5.6, 5.7_

- [x] 10.1 Write property test for Terraform module file copying
  - **Property 27: Terraform module file copying**
  - **Validates: Requirements 5.3, 5.4**

- [x] 11. Implement file I/O handler
  - Create file_handler.py with FileHandler class
  - Implement read_yaml_file() method with multi-document support using yaml.safe_load_all()
  - Implement read_yaml_directory() method to traverse directory and read all YAML files
  - Implement write_json_file() method with proper JSON formatting
  - Implement write_yaml_file() method with proper YAML formatting
  - Implement write_terraform_file() method for tfvars files
  - Implement create_directory_structure() method to create namespace/service directories
  - Add file path validation using os.path.exists() and os.access()
  - Add error handling for I/O operations with try/except blocks
  - Add logging for file operations
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8_

- [ ]* 11.1 Write property test for file path validation
  - **Property 28: File path validation**
  - **Validates: Requirements 6.1**

- [ ]* 11.2 Write property test for directory validation
  - **Property 29: Directory validation**
  - **Validates: Requirements 6.2**

- [ ]* 11.3 Write property test for multi-document YAML handling
  - **Property 30: Multi-document YAML handling**
  - **Validates: Requirements 6.3**

- [ ]* 11.4 Write property test for YAML parsing error handling
  - **Property 31: YAML parsing error handling**
  - **Validates: Requirements 6.4**

- [ ]* 11.5 Write property test for directory structure creation
  - **Property 36: Directory structure creation**
  - **Validates: Requirements 9.1, 9.2**

- [ ]* 11.6 Write property test for idempotent directory creation
  - **Property 40: Idempotent directory creation**
  - **Validates: Requirements 9.8**

- [x] 12. Implement AWS client integration
  - Create aws_client.py with AWSClient class
  - Initialize boto3 clients for ECS, ELBv2, and SSM in __init__() method
  - Implement list_ecs_services(cluster_name) method using ecs.list_services()
  - Implement describe_ecs_service(cluster_name, service_name) method using ecs.describe_services()
  - Implement describe_task_definition(task_def_arn) method using ecs.describe_task_definition()
  - Implement get_ssm_parameters(parameter_names) method using ssm.get_parameters()
  - Implement describe_target_group(tg_arn) method using elbv2.describe_target_groups()
  - Implement describe_load_balancer(lb_arn) method using elbv2.describe_load_balancers()
  - Implement describe_listener(listener_arn) method using elbv2.describe_listeners()
  - Add error handling for AWS API calls with try/except for ClientError
  - Add retry logic with exponential backoff using botocore.config.Config
  - Add logging for AWS API calls
  - _Requirements: 3.1, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8_

- [x] 13. Implement logging configuration
  - Add logging setup in specctl_agent/__init__.py
  - Configure log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL) using logging.basicConfig()
  - Implement log message formatting with timestamps, levels, and module names using logging.Formatter
  - Add contextual logging for file names and resource names in each module
  - Implement log level filtering using logging.setLevel()
  - Add environment variable support for LOG_LEVEL configuration
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_

- [ ]* 13.1 Write property test for log level filtering
  - **Property 34: Log level filtering**
  - **Validates: Requirements 7.4**

- [ ]* 13.2 Write property test for log message format
  - **Property 35: Log message format**
  - **Validates: Requirements 7.5**

- [x] 14. Implement validation utilities
  - Create validation.py with validation functions
  - Implement validate_configuration(mode, source_path, cluster_name, region_name) function
  - Implement validate_file_path(path) function using os.path.isfile()
  - Implement validate_directory(path) function using os.path.isdir()
  - Implement validate_transformation_mode(mode) function to check valid modes (k2e, e2k, d2k)
  - Add validate_aws_credentials() function to check AWS environment variables or boto3 session
  - Add validate_required_fields(spec, required_fields) function to check for missing fields
  - Add detect_orphan_services(services, deployments) function to find unmatched services
  - Add logging for validation warnings and errors
  - _Requirements: 1.4, 6.1, 6.2, 6.5, 6.6, 6.7_

- [ ]* 14.1 Write property test for missing field warnings
  - **Property 32: Missing field warnings**
  - **Validates: Requirements 6.5**

- [ ]* 14.2 Write property test for orphan service detection
  - **Property 33: Orphan service detection**
  - **Validates: Requirements 6.6**

- [x] 15. Implement Strands tools
  - Create tools.py with tool functions
  - Import @tool decorator from strands_agents
  - Implement k8s_to_ecs_transform(source_path, output_directory, tf_modules_directory, namespaces) tool
  - Implement ecs_to_k8s_transform(cluster_name, region_name, output_directory, create_security_group_policies) tool
  - Implement docker_compose_to_k8s_transform(source_path, output_directory, env_file) tool
  - Implement read_specifications(source_path) tool for reading and parsing YAML files
  - Implement validate_configuration_tool(mode, source_path, cluster_name, region_name) tool
  - Add comprehensive docstrings for each tool with Args and Returns sections
  - Add structured return values as dictionaries with 'status', 'results', 'files_generated', and 'errors' keys
  - Add error handling with try/except blocks and return error information in structured format
  - Wire up tools to use FileHandler, parsers, converters, generators, and AWSClient
  - Add logging for tool invocations
  - _Requirements: 1.2, 1.3, 2.1-2.19, 3.1-3.17, 4.1-4.7, 10.1, 10.2, 10.3, 10.6_

- [x] 15.1 Write property test for tool parameter structure
  - **Property 41: Tool parameter structure**
  - **Validates: Requirements 10.2**

- [x] 15.2 Write property test for tool output structure
  - **Property 42: Tool output structure**
  - **Validates: Requirements 10.3**

- [x] 15.3 Write property test for tool error propagation
  - **Property 44: Tool error propagation**
  - **Validates: Requirements 10.6**

- [x] 16. Implement main agent
  - Create agent.py with SpecctlAgent class
  - Import Agent and BedrockModel from strands_agents
  - Initialize Strands Agent with BedrockModel (default to Claude 3.5 Sonnet)
  - Import all tools from tools.py
  - Register all transformation tools using agent.register_tool() or tools parameter
  - Create comprehensive system prompt explaining agent capabilities and transformation modes
  - Implement __init__(model, tools, system_prompt) method
  - Implement process_request(user_input) method that calls agent.run() or agent.chat()
  - Add conversation context management using agent's built-in context handling
  - Add error handling for LLM failures with try/except blocks
  - Add main() function for CLI entry point
  - Add logging for agent initialization and requests
  - _Requirements: 1.1, 1.2, 1.3, 1.5, 10.1, 10.4, 10.5_

- [x] 16.1 Write property test for multi-step transformation support
  - **Property 43: Multi-step transformation support**
  - **Validates: Requirements 10.5**

- [x] 17. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [ ]* 18. Create integration tests
  - Create tests/integration/ directory
  - Write test_k8s_to_ecs_nginx.py for K8s to ECS transformation with nginx example from tests/nginx
  - Write test_k8s_to_ecs_multiservice.py for K8s to ECS transformation with retail-store example
  - Write test_ecs_to_k8s_mocked.py for ECS to K8s transformation with mocked AWS using moto
  - Write test_docker_compose_to_k8s.py for Docker Compose to K8s transformation
  - Write test_agent_initialization.py for agent initialization and tool registration
  - Write test_agent_conversations.py for multi-turn agent conversations with mocked LLM
  - Verify output file generation and directory structure in each test
  - Use pytest fixtures for common setup
  - _Requirements: All requirements (end-to-end validation)_

- [x] 19. Create example scripts and documentation
  - Create examples/ directory in specctl_agent/
  - Write k8s_to_ecs_example.py demonstrating K8s to ECS transformation
  - Write ecs_to_k8s_example.py demonstrating ECS to K8s transformation
  - Write docker_compose_to_k8s_example.py demonstrating Docker Compose to K8s transformation
  - Write interactive_agent_example.py demonstrating interactive agent usage
  - Update specctl_agent/README.md with detailed installation instructions
  - Document configuration options (environment variables, AWS credentials)
  - Document tool usage with code examples
  - Add troubleshooting guide for common issues
  - Add API reference documentation
  - _Requirements: All requirements (user documentation)_

- [ ] 20. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.
