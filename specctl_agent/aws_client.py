"""
AWS client integration for retrieving ECS resources.

This module provides boto3-based clients for interacting with AWS services
including ECS, ELB, and SSM Parameter Store.
"""

import logging
from typing import List, Dict, Optional
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class AWSClient:
    """Client for interacting with AWS services (ECS, ELBv2, SSM)."""
    
    def __init__(self, region_name: str):
        """Initialize boto3 clients for ECS, ELBv2, and SSM.
        
        Args:
            region_name: AWS region name (e.g., 'us-west-2')
        """
        # Configure retry logic with exponential backoff
        retry_config = Config(
            region_name=region_name,
            retries={
                'max_attempts': 5,
                'mode': 'adaptive'
            }
        )
        
        self.region_name = region_name
        self.ecs = boto3.client('ecs', config=retry_config)
        self.elbv2 = boto3.client('elbv2', config=retry_config)
        self.ssm = boto3.client('ssm', config=retry_config)
        
        logger.info(f"Initialized AWS clients for region: {region_name}")
    
    def list_ecs_services(self, cluster_name: str) -> List[str]:
        """List all services in an ECS cluster.
        
        Args:
            cluster_name: Name of the ECS cluster
            
        Returns:
            List of service ARNs
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            logger.info(f"Listing ECS services in cluster: {cluster_name}")
            
            service_arns = []
            paginator = self.ecs.get_paginator('list_services')
            
            for page in paginator.paginate(cluster=cluster_name):
                service_arns.extend(page.get('serviceArns', []))
            
            logger.info(f"Found {len(service_arns)} services in cluster {cluster_name}")
            return service_arns
            
        except ClientError as e:
            logger.error(f"Failed to list ECS services in cluster {cluster_name}: {e}")
            raise
    
    def describe_ecs_service(self, cluster_name: str, service_name: str) -> Dict:
        """Get ECS service definition.
        
        Args:
            cluster_name: Name of the ECS cluster
            service_name: Name or ARN of the service
            
        Returns:
            Service definition dictionary
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            logger.info(f"Describing ECS service: {service_name} in cluster: {cluster_name}")
            
            response = self.ecs.describe_services(
                cluster=cluster_name,
                services=[service_name],
                include=['TAGS']
            )
            
            services = response.get('services', [])
            if not services:
                logger.warning(f"Service {service_name} not found in cluster {cluster_name}")
                return {}
            
            service = services[0]
            logger.debug(f"Retrieved service definition for {service_name}")
            return service
            
        except ClientError as e:
            logger.error(f"Failed to describe ECS service {service_name}: {e}")
            raise
    
    def describe_task_definition(self, task_def_arn: str) -> Dict:
        """Get ECS task definition.
        
        Args:
            task_def_arn: ARN or family:revision of the task definition
            
        Returns:
            Task definition dictionary
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            logger.info(f"Describing task definition: {task_def_arn}")
            
            response = self.ecs.describe_task_definition(
                taskDefinition=task_def_arn,
                include=['TAGS']
            )
            
            task_definition = response.get('taskDefinition', {})
            logger.debug(f"Retrieved task definition for {task_def_arn}")
            return task_definition
            
        except ClientError as e:
            logger.error(f"Failed to describe task definition {task_def_arn}: {e}")
            raise
    
    def get_ssm_parameters(self, parameter_names: List[str]) -> Dict[str, Dict]:
        """Retrieve SSM parameters.
        
        Args:
            parameter_names: List of parameter names to retrieve
            
        Returns:
            Dictionary mapping parameter names to parameter details
            (includes Name, Type, Value, ARN)
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            if not parameter_names:
                logger.debug("No SSM parameters to retrieve")
                return {}
            
            logger.info(f"Retrieving {len(parameter_names)} SSM parameters")
            
            parameters = {}
            
            # SSM get_parameters has a limit of 10 parameters per call
            batch_size = 10
            for i in range(0, len(parameter_names), batch_size):
                batch = parameter_names[i:i + batch_size]
                
                response = self.ssm.get_parameters(
                    Names=batch,
                    WithDecryption=True
                )
                
                for param in response.get('Parameters', []):
                    parameters[param['Name']] = param
                
                # Log any invalid parameters
                for invalid in response.get('InvalidParameters', []):
                    logger.warning(f"Invalid SSM parameter: {invalid}")
            
            logger.info(f"Retrieved {len(parameters)} SSM parameters")
            return parameters
            
        except ClientError as e:
            logger.error(f"Failed to retrieve SSM parameters: {e}")
            raise
    
    def describe_target_group(self, tg_arn: str) -> Dict:
        """Get target group details.
        
        Args:
            tg_arn: ARN of the target group
            
        Returns:
            Target group details dictionary
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            logger.info(f"Describing target group: {tg_arn}")
            
            response = self.elbv2.describe_target_groups(
                TargetGroupArns=[tg_arn]
            )
            
            target_groups = response.get('TargetGroups', [])
            if not target_groups:
                logger.warning(f"Target group {tg_arn} not found")
                return {}
            
            target_group = target_groups[0]
            logger.debug(f"Retrieved target group details for {tg_arn}")
            return target_group
            
        except ClientError as e:
            logger.error(f"Failed to describe target group {tg_arn}: {e}")
            raise
    
    def describe_load_balancer(self, lb_arn: str) -> Dict:
        """Get load balancer details.
        
        Args:
            lb_arn: ARN of the load balancer
            
        Returns:
            Load balancer details dictionary
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            logger.info(f"Describing load balancer: {lb_arn}")
            
            response = self.elbv2.describe_load_balancers(
                LoadBalancerArns=[lb_arn]
            )
            
            load_balancers = response.get('LoadBalancers', [])
            if not load_balancers:
                logger.warning(f"Load balancer {lb_arn} not found")
                return {}
            
            load_balancer = load_balancers[0]
            logger.debug(f"Retrieved load balancer details for {lb_arn}")
            return load_balancer
            
        except ClientError as e:
            logger.error(f"Failed to describe load balancer {lb_arn}: {e}")
            raise
    
    def describe_listener(self, listener_arn: str) -> Dict:
        """Get listener details including rules and certificates.
        
        Args:
            listener_arn: ARN of the listener
            
        Returns:
            Listener details dictionary with rules and certificates
            
        Raises:
            ClientError: If AWS API call fails
        """
        try:
            logger.info(f"Describing listener: {listener_arn}")
            
            # Get listener details
            response = self.elbv2.describe_listeners(
                ListenerArns=[listener_arn]
            )
            
            listeners = response.get('Listeners', [])
            if not listeners:
                logger.warning(f"Listener {listener_arn} not found")
                return {}
            
            listener = listeners[0]
            
            # Get listener rules
            try:
                rules_response = self.elbv2.describe_rules(
                    ListenerArn=listener_arn
                )
                listener['Rules'] = rules_response.get('Rules', [])
                logger.debug(f"Retrieved {len(listener['Rules'])} rules for listener")
            except ClientError as e:
                logger.warning(f"Failed to retrieve rules for listener {listener_arn}: {e}")
                listener['Rules'] = []
            
            logger.debug(f"Retrieved listener details for {listener_arn}")
            return listener
            
        except ClientError as e:
            logger.error(f"Failed to describe listener {listener_arn}: {e}")
            raise
