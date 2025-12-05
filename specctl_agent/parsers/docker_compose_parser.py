"""
Docker Compose parser for extracting and transforming Docker Compose services.

This module provides parsing functionality for Docker Compose services including
environment variable substitution, build reference lookup, and validation.
"""

import logging
import re
from typing import Dict, Any, List, Optional

from specctl_agent.models import DockerComposeService, DockerComposeBuild

logger = logging.getLogger(__name__)


class DockerComposeParser:
    """Parser for Docker Compose service specifications."""

    def __init__(self, env_vars: Optional[Dict[str, str]] = None):
        """
        Initialize Docker Compose parser.
        
        Args:
            env_vars: Optional dictionary of environment variables for substitution
        """
        self.env_vars = env_vars or {}

    def parse_service(self, service_name: str, service_spec: Dict[str, Any]) -> DockerComposeService:
        """
        Parse Docker Compose service definition.
        
        Args:
            service_name: Name of the service
            service_spec: Docker Compose service specification dictionary
            
        Returns:
            DockerComposeService object with parsed data
        """
        # Parse image
        image = service_spec.get("image")
        if image:
            # Substitute environment variables in image name
            image = self.substitute_env_vars(image)
        
        # Parse build configuration
        build = None
        build_spec = service_spec.get("build")
        if build_spec:
            if isinstance(build_spec, str):
                # Simple build context
                build = DockerComposeBuild(context=build_spec)
            elif isinstance(build_spec, dict):
                # Detailed build configuration
                build = DockerComposeBuild(
                    context=build_spec.get("context", "."),
                    dockerfile=build_spec.get("dockerfile", "Dockerfile"),
                    args=build_spec.get("args", {}),
                )
            
            # If build is specified but no image, try to look up build reference
            if not image:
                image = self._lookup_build_reference(service_name, build)
        
        # Validate that we have either image or build
        if not image and not build:
            logger.error(
                f"Service '{service_name}' has no container image and no build reference. "
                "Please specify either 'image' or 'build' in the Docker Compose file."
            )
        
        # Parse ports
        ports = []
        for port_spec in service_spec.get("ports", []):
            if isinstance(port_spec, str):
                ports.append(port_spec)
            elif isinstance(port_spec, dict):
                # Handle long syntax
                target = port_spec.get("target", "")
                published = port_spec.get("published", "")
                if target and published:
                    ports.append(f"{published}:{target}")
                elif target:
                    ports.append(str(target))
        
        # Parse environment variables
        environment = {}
        env_spec = service_spec.get("environment", {})
        
        if isinstance(env_spec, dict):
            # Dictionary format
            for key, value in env_spec.items():
                if value is None:
                    # Variable without value - look up from environment
                    if key in self.env_vars:
                        environment[key] = self.env_vars[key]
                    else:
                        logger.warning(
                            f"Environment variable '{key}' referenced in service '{service_name}' "
                            f"not found in environment file"
                        )
                        environment[key] = ""
                else:
                    # Substitute environment variables in value
                    environment[key] = self.substitute_env_vars(str(value))
        elif isinstance(env_spec, list):
            # List format
            for env_item in env_spec:
                if "=" in env_item:
                    # KEY=value format
                    key, value = env_item.split("=", 1)
                    environment[key] = self.substitute_env_vars(value)
                else:
                    # KEY format - look up from environment
                    key = env_item
                    if key in self.env_vars:
                        environment[key] = self.env_vars[key]
                    else:
                        logger.warning(
                            f"Environment variable '{key}' referenced in service '{service_name}' "
                            f"not found in environment file"
                        )
                        environment[key] = ""
        
        # Parse env_file
        env_file = service_spec.get("env_file", [])
        if isinstance(env_file, str):
            env_file = [env_file]
        
        # Parse depends_on
        depends_on = []
        depends_on_spec = service_spec.get("depends_on", [])
        if isinstance(depends_on_spec, list):
            depends_on = depends_on_spec
        elif isinstance(depends_on_spec, dict):
            # Long syntax - extract service names
            depends_on = list(depends_on_spec.keys())
        
        # Parse command
        command = service_spec.get("command")
        if command and isinstance(command, list):
            command = " ".join(command)
        
        # Parse volumes
        volumes = service_spec.get("volumes", [])
        if not isinstance(volumes, list):
            volumes = []
        
        # Parse networks
        networks_spec = service_spec.get("networks", [])
        networks = []
        if isinstance(networks_spec, list):
            networks = networks_spec
        elif isinstance(networks_spec, dict):
            networks = list(networks_spec.keys())
        
        # Parse labels
        labels = {}
        labels_spec = service_spec.get("labels", {})
        if isinstance(labels_spec, dict):
            labels = labels_spec
        elif isinstance(labels_spec, list):
            # List format - convert to dict
            for label in labels_spec:
                if "=" in label:
                    key, value = label.split("=", 1)
                    labels[key] = value
        
        return DockerComposeService(
            name=service_name,
            image=image,
            build=build,
            ports=ports,
            environment=environment,
            env_file=env_file,
            depends_on=depends_on,
            command=command,
            volumes=volumes,
            networks=networks,
            labels=labels,
        )

    def substitute_env_vars(self, value: str) -> str:
        """
        Substitute environment variables in a string value.
        
        Supports both ${VAR} and $VAR syntax.
        
        Args:
            value: String value potentially containing environment variable references
            
        Returns:
            String with environment variables substituted
        """
        if not isinstance(value, str):
            return value
        
        # Pattern to match ${VAR} or $VAR
        # ${VAR} or ${VAR:-default}
        pattern_braces = r'\$\{([A-Za-z_][A-Za-z0-9_]*)(:-([^}]*))?\}'
        # $VAR
        pattern_simple = r'\$([A-Za-z_][A-Za-z0-9_]*)'
        
        def replace_braces(match):
            var_name = match.group(1)
            default_value = match.group(3) if match.group(3) is not None else ""
            
            if var_name in self.env_vars:
                return self.env_vars[var_name]
            else:
                if not default_value:
                    logger.warning(
                        f"Environment variable '{var_name}' not found in environment file"
                    )
                return default_value
        
        def replace_simple(match):
            var_name = match.group(1)
            
            if var_name in self.env_vars:
                return self.env_vars[var_name]
            else:
                logger.warning(
                    f"Environment variable '{var_name}' not found in environment file"
                )
                return f"${var_name}"  # Keep original if not found
        
        # First replace ${VAR} patterns
        result = re.sub(pattern_braces, replace_braces, value)
        
        # Then replace $VAR patterns (but not if they're part of ${VAR})
        result = re.sub(pattern_simple, replace_simple, result)
        
        return result

    def _lookup_build_reference(
        self,
        service_name: str,
        build: DockerComposeBuild
    ) -> Optional[str]:
        """
        Look up build image reference from environment variables.
        
        Checks for environment variables like SERVICE_NAME_IMAGE or SERVICE_IMAGE.
        
        Args:
            service_name: Name of the service
            build: Build configuration
            
        Returns:
            Image reference if found, None otherwise
        """
        # Try common patterns for build image references
        # Convert service name to uppercase and replace hyphens with underscores
        env_key_base = service_name.upper().replace("-", "_")
        
        # Try various patterns
        patterns = [
            f"{env_key_base}_IMAGE",
            f"{env_key_base}_BUILD_IMAGE",
            "BUILD_IMAGE",
        ]
        
        for pattern in patterns:
            if pattern in self.env_vars:
                image = self.env_vars[pattern]
                logger.info(
                    f"Found build image reference for service '{service_name}': {image}"
                )
                return image
        
        logger.warning(
            f"Service '{service_name}' uses build but no image reference found in environment. "
            f"Tried: {', '.join(patterns)}"
        )
        return None

    def load_env_file(self, env_file_path: str) -> Dict[str, str]:
        """
        Load environment variables from a file.
        
        Args:
            env_file_path: Path to environment file
            
        Returns:
            Dictionary of environment variables
        """
        env_vars = {}
        
        try:
            with open(env_file_path, 'r') as f:
                for line in f:
                    line = line.strip()
                    
                    # Skip empty lines and comments
                    if not line or line.startswith('#'):
                        continue
                    
                    # Parse KEY=value
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        # Remove quotes if present
                        if value.startswith('"') and value.endswith('"'):
                            value = value[1:-1]
                        elif value.startswith("'") and value.endswith("'"):
                            value = value[1:-1]
                        
                        env_vars[key] = value
        except FileNotFoundError:
            logger.error(f"Environment file not found: {env_file_path}")
        except Exception as e:
            logger.error(f"Error loading environment file {env_file_path}: {e}")
        
        return env_vars
