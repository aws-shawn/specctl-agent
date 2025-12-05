"""
Unit tests for the SpecctlAgent class.

These tests verify that the agent initializes correctly and can process requests.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from specctl_agent.agent import SpecctlAgent, DEFAULT_SYSTEM_PROMPT


class TestSpecctlAgent:
    """Test suite for SpecctlAgent class."""
    
    def test_agent_initialization_with_defaults(self):
        """Test that agent initializes with default parameters."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mock instances
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Verify BedrockModel was created with correct parameters
            mock_bedrock.assert_called_once_with(
                model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
                region="us-west-2"
            )
            
            # Verify Agent was created
            mock_agent.assert_called_once()
            call_kwargs = mock_agent.call_args[1]
            assert call_kwargs['model'] == mock_model
            assert len(call_kwargs['tools']) == 5  # 5 default tools
            assert call_kwargs['system_prompt'] == DEFAULT_SYSTEM_PROMPT
            
            # Verify agent attributes
            assert agent.model == mock_model
            assert len(agent.tools) == 5
            assert agent.agent == mock_agent_instance
    
    def test_agent_initialization_with_custom_model(self):
        """Test that agent initializes with custom model."""
        with patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create custom mock model
            custom_model = Mock()
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Initialize agent with custom model
            agent = SpecctlAgent(model=custom_model)
            
            # Verify Agent was created with custom model
            mock_agent.assert_called_once()
            call_kwargs = mock_agent.call_args[1]
            assert call_kwargs['model'] == custom_model
            
            # Verify agent attributes
            assert agent.model == custom_model
    
    def test_agent_initialization_with_custom_tools(self):
        """Test that agent initializes with custom tools."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Create custom tools
            custom_tools = [Mock(), Mock()]
            
            # Initialize agent with custom tools
            agent = SpecctlAgent(tools=custom_tools)
            
            # Verify Agent was created with custom tools
            mock_agent.assert_called_once()
            call_kwargs = mock_agent.call_args[1]
            assert call_kwargs['tools'] == custom_tools
            
            # Verify agent attributes
            assert agent.tools == custom_tools
    
    def test_agent_initialization_with_custom_system_prompt(self):
        """Test that agent initializes with custom system prompt."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Custom system prompt
            custom_prompt = "Custom system prompt for testing"
            
            # Initialize agent with custom prompt
            agent = SpecctlAgent(system_prompt=custom_prompt)
            
            # Verify Agent was created with custom prompt
            mock_agent.assert_called_once()
            call_kwargs = mock_agent.call_args[1]
            assert call_kwargs['system_prompt'] == custom_prompt
    
    def test_process_request_success(self):
        """Test that process_request successfully processes a request."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Mock the chat method to return a response
            expected_response = "I can help you transform your specifications."
            mock_agent_instance.chat.return_value = expected_response
            
            # Initialize agent and process request
            agent = SpecctlAgent()
            user_input = "Convert my Kubernetes specs to ECS"
            response = agent.process_request(user_input)
            
            # Verify chat was called with user input
            mock_agent_instance.chat.assert_called_once_with(user_input)
            
            # Verify response
            assert response == expected_response
    
    def test_process_request_handles_errors(self):
        """Test that process_request handles errors gracefully."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Mock the chat method to raise an exception
            mock_agent_instance.chat.side_effect = Exception("LLM API error")
            
            # Initialize agent and process request
            agent = SpecctlAgent()
            user_input = "Convert my specs"
            response = agent.process_request(user_input)
            
            # Verify error message is returned
            assert "error" in response.lower()
            assert "LLM API error" in response
            assert "try again" in response.lower()
    
    def test_agent_initialization_failure(self):
        """Test that agent initialization failure is handled."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock:
            
            # Mock BedrockModel to raise an exception
            mock_bedrock.side_effect = Exception("Failed to initialize model")
            
            # Verify that initialization raises an exception
            with pytest.raises(Exception) as exc_info:
                agent = SpecctlAgent()
            
            assert "Failed to initialize model" in str(exc_info.value)
    
    def test_default_tools_are_registered(self):
        """Test that all default tools are registered."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Verify all expected tools are present
            tool_names = [tool.__name__ for tool in agent.tools]
            assert 'k8s_to_ecs_transform' in tool_names
            assert 'ecs_to_k8s_transform' in tool_names
            assert 'docker_compose_to_k8s_transform' in tool_names
            assert 'read_specifications' in tool_names
            assert 'validate_configuration_tool' in tool_names
    
    def test_conversation_context_maintained(self):
        """Test that conversation context is maintained across requests."""
        with patch('specctl_agent.agent.BedrockModel') as mock_bedrock, \
             patch('specctl_agent.agent.Agent') as mock_agent:
            
            # Create mocks
            mock_model = Mock()
            mock_bedrock.return_value = mock_model
            mock_agent_instance = Mock()
            mock_agent.return_value = mock_agent_instance
            
            # Mock chat responses
            mock_agent_instance.chat.side_effect = [
                "I can help with that.",
                "Here's the result."
            ]
            
            # Initialize agent
            agent = SpecctlAgent()
            
            # Process multiple requests
            response1 = agent.process_request("First request")
            response2 = agent.process_request("Second request")
            
            # Verify chat was called twice (context maintained by agent)
            assert mock_agent_instance.chat.call_count == 2
            assert response1 == "I can help with that."
            assert response2 == "Here's the result."


class TestMainFunction:
    """Test suite for main CLI function."""
    
    def test_main_exits_on_quit_command(self):
        """Test that main function exits when user types 'quit'."""
        with patch('specctl_agent.agent.SpecctlAgent') as mock_agent_class, \
             patch('specctl_agent.agent.STRANDS_AVAILABLE', True), \
             patch('builtins.input', return_value='quit'), \
             patch('builtins.print'):
            
            # Mock agent instance
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Import and run main
            from specctl_agent.agent import main
            
            # Should exit without error
            main()
            
            # Verify agent was initialized
            mock_agent_class.assert_called_once()
    
    def test_main_shows_help(self):
        """Test that main function shows help when requested."""
        with patch('specctl_agent.agent.SpecctlAgent') as mock_agent_class, \
             patch('specctl_agent.agent.STRANDS_AVAILABLE', True), \
             patch('builtins.input', side_effect=['help', 'exit']), \
             patch('builtins.print') as mock_print:
            
            # Mock agent instance
            mock_agent_instance = Mock()
            mock_agent_class.return_value = mock_agent_instance
            
            # Import and run main
            from specctl_agent.agent import main
            main()
            
            # Verify help was printed
            help_printed = False
            for call in mock_print.call_args_list:
                if 'Help' in str(call) or 'help' in str(call):
                    help_printed = True
                    break
            
            assert help_printed
