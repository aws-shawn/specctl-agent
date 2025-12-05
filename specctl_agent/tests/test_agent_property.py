"""
Property-based tests for the SpecctlAgent class.

These tests verify universal properties that should hold across all valid
executions of the agent.
"""

import pytest
from unittest.mock import Mock, patch
from hypothesis import given, strategies as st, settings
from specctl_agent.agent import SpecctlAgent


class TestAgentProperties:
    """Property-based tests for SpecctlAgent."""
    
    @settings(max_examples=100)
    @given(
        st.lists(
            st.text(min_size=10, max_size=100),
            min_size=2,
            max_size=5
        )
    )
    def test_property_43_multi_step_transformation_support(self, user_requests):
        """Feature: strands-specctl-agent, Property 43: Multi-step transformation support
        
        For any transformation requiring multiple steps, the agent should support
        chaining tool invocations across multiple conversation turns.
        
        Validates: Requirements 10.5
        """
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent_class:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Mock chat to return different responses for each request
            responses = [f"Response {i}" for i in range(len(user_requests))]
            mock_agent_instance.chat.side_effect = responses
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Process multiple requests in sequence
            actual_responses = []
            for request in user_requests:
                response = agent.process_request(request)
                actual_responses.append(response)
            
            # Verify properties:
            # 1. Agent should process all requests without error
            assert len(actual_responses) == len(user_requests)
            
            # 2. Each request should get a response
            for response in actual_responses:
                assert response is not None
                assert isinstance(response, str)
            
            # 3. Agent's chat method should be called for each request
            assert mock_agent_instance.chat.call_count == len(user_requests)
            
            # 4. Each request should be passed to the agent
            for i, request in enumerate(user_requests):
                call_args = mock_agent_instance.chat.call_args_list[i]
                assert call_args[0][0] == request
            
            # 5. Responses should match expected responses
            assert actual_responses == responses
    
    @settings(max_examples=100)
    @given(
        st.lists(
            st.dictionaries(
                keys=st.sampled_from(['source_path', 'output_directory', 'cluster_name', 'region_name']),
                values=st.text(min_size=1, max_size=50),
                min_size=1,
                max_size=4
            ),
            min_size=1,
            max_size=3
        )
    )
    def test_multi_step_with_different_parameters(self, request_params_list):
        """Test that agent can handle multiple requests with different parameters.
        
        This verifies that the agent maintains state correctly across multiple
        transformation requests with varying parameters.
        """
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent_class:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Mock chat to return success for each request
            mock_agent_instance.chat.return_value = "Success"
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Process multiple requests with different parameters
            for params in request_params_list:
                # Create a request string from parameters
                request = f"Transform with params: {params}"
                response = agent.process_request(request)
                
                # Verify response is returned
                assert response == "Success"
            
            # Verify all requests were processed
            assert mock_agent_instance.chat.call_count == len(request_params_list)
    
    @settings(max_examples=100)
    @given(
        st.integers(min_value=2, max_value=10)
    )
    def test_conversation_context_preserved_across_turns(self, num_turns):
        """Test that conversation context is preserved across multiple turns.
        
        This verifies that the agent maintains conversation history and can
        reference previous interactions.
        """
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent_class:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Mock chat to return contextual responses
            def contextual_response(message):
                return f"Processed: {message}"
            
            mock_agent_instance.chat.side_effect = contextual_response
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Process multiple conversation turns
            for turn in range(num_turns):
                request = f"Request {turn}"
                response = agent.process_request(request)
                
                # Verify response is contextual
                assert f"Request {turn}" in response
            
            # Verify all turns were processed through the same agent instance
            assert mock_agent_instance.chat.call_count == num_turns
            
            # Verify the same agent instance was used (context preserved)
            assert agent.agent == mock_agent_instance
    
    @settings(max_examples=100)
    @given(
        st.lists(
            st.sampled_from([
                "Convert K8s to ECS",
                "Transform ECS to K8s",
                "Convert Docker Compose to K8s",
                "Read specifications",
                "Validate configuration"
            ]),
            min_size=2,
            max_size=5
        )
    )
    def test_multi_step_different_transformation_types(self, transformation_requests):
        """Test that agent can handle multiple different transformation types in sequence.
        
        This verifies that the agent can switch between different transformation
        modes within a single conversation.
        """
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent_class:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Mock chat to return transformation-specific responses
            def transformation_response(message):
                if "K8s to ECS" in message:
                    return "K8s to ECS transformation complete"
                elif "ECS to K8s" in message:
                    return "ECS to K8s transformation complete"
                elif "Docker Compose" in message:
                    return "Docker Compose transformation complete"
                elif "Read" in message:
                    return "Specifications read"
                elif "Validate" in message:
                    return "Configuration validated"
                return "Transformation complete"
            
            mock_agent_instance.chat.side_effect = transformation_response
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Process multiple transformation requests
            responses = []
            for request in transformation_requests:
                response = agent.process_request(request)
                responses.append(response)
            
            # Verify all transformations were processed
            assert len(responses) == len(transformation_requests)
            
            # Verify each response is appropriate
            for response in responses:
                assert "complete" in response.lower() or "read" in response.lower() or "validated" in response.lower()
            
            # Verify agent processed all requests
            assert mock_agent_instance.chat.call_count == len(transformation_requests)
    
    @settings(max_examples=50)
    @given(
        st.lists(
            st.text(min_size=5, max_size=50),
            min_size=1,
            max_size=3
        )
    )
    def test_error_recovery_in_multi_step_workflow(self, requests):
        """Test that agent can recover from errors in multi-step workflows.
        
        This verifies that an error in one step doesn't prevent subsequent
        steps from being processed.
        """
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent_class:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Mock chat to alternate between success and error
            def alternating_response(message):
                call_count = mock_agent_instance.chat.call_count
                if call_count % 2 == 1:
                    raise Exception("Simulated error")
                return "Success"
            
            mock_agent_instance.chat.side_effect = alternating_response
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Process requests and collect responses
            responses = []
            for request in requests:
                response = agent.process_request(request)
                responses.append(response)
            
            # Verify all requests were attempted
            assert len(responses) == len(requests)
            
            # Verify error responses contain error information
            for i, response in enumerate(responses):
                if i % 2 == 0:
                    # Even indices should have errors
                    assert "error" in response.lower()
                else:
                    # Odd indices should succeed
                    assert response == "Success"
