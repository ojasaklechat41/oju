"""Tests for the agent module."""
import pytest
from unittest.mock import patch
from oju import agent


def test_agent_with_custom_system_prompt(create_test_prompt_file):
    """Test agent with a custom system prompt."""
    with patch('oju.providers.call_openai') as mock_call:
        mock_call.return_value = "Test response"
        
        response = agent.Agent(
            agent_name="test_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input="Test input",
            custom_system_prompt="Custom system prompt"
        )
        
        assert response == "Test response"
        mock_call.assert_called_once_with(
            model="gpt-4",
            system_prompt="Custom system prompt",
            prompt="Test input",
            api_key="test_key"
        )


def test_agent_with_prompt_file(tmp_path, monkeypatch):
    """Test agent with prompt loaded from file."""
    # Create test prompt directory and file
    prompt_root = tmp_path / "oju" / "prompts"
    prompt_dir = prompt_root / "test_agent"
    prompt_dir.mkdir(parents=True, exist_ok=True)
    prompt_file = prompt_dir / "prompt.txt"
    prompt_content = "Test system prompt from file"
    prompt_file.write_text(prompt_content)
    monkeypatch.setattr(agent, "PROMPT_ROOT", prompt_root)
    
    with patch('oju.providers.call_openai') as mock_call:
        mock_call.return_value = "Test response"
        
        response = agent.Agent(
            agent_name="test_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input="Test input"
        )
        
        assert response == "Test response"
        mock_call.assert_called_once_with(
            model="gpt-4",
            system_prompt=prompt_content,
            prompt="Test input",
            api_key="test_key"
        )


def test_agent_missing_prompt_file():
    """Test agent with non-existent prompt file."""
    with pytest.raises(FileNotFoundError) as excinfo:
        agent.Agent(
            agent_name="non_existent_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input="Test input"
        )
    
    assert "Prompt file not found" in str(excinfo.value)


def test_agent_empty_prompt_file(tmp_path, monkeypatch):
    """Test agent with empty prompt file."""
    # Create test prompt directory and empty file
    prompt_root = tmp_path / "oju" / "prompts"
    prompt_dir = prompt_root / "test_agent"
    prompt_dir.mkdir(parents=True, exist_ok=True)
    prompt_file = prompt_dir / "prompt.txt"
    prompt_file.write_text("")
    monkeypatch.setattr(agent, "PROMPT_ROOT", prompt_root)
    
    with pytest.raises(ValueError) as excinfo:
        agent.Agent(
            agent_name="test_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input="Test input"
        )
    
    assert "is empty" in str(excinfo.value)


def test_agent_missing_api_key():
    """Test agent with missing API key."""
    with pytest.raises(ValueError) as excinfo:
        agent.Agent(
            agent_name="test_agent",
            model="gpt-4",
            provider="openai",
            api_key="",
            prompt_input="Test input",
            custom_system_prompt="Test prompt"
        )
    
    assert "API key" in str(excinfo.value)


def test_agent_empty_prompt_input():
    """Test agent with empty prompt input."""
    with pytest.raises(ValueError) as excinfo:
        agent.Agent(
            agent_name="test_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input=" ",
            custom_system_prompt="Test prompt"
        )
    
    assert "Prompt input cannot be empty" in str(excinfo.value)


def test_unsupported_provider():
    """Test agent with unsupported provider."""
    with pytest.raises(ValueError) as excinfo:
        agent.Agent(
            agent_name="test_agent",
            model="unknown-model",
            provider="unsupported_provider",
            api_key="test_key",
            prompt_input="Test input",
            custom_system_prompt="Test prompt"
        )
    
    assert "Unsupported provider" in str(excinfo.value)

def test_agent_api_error_handling(tmp_path, monkeypatch):
    """Test agent's error handling when API call fails."""
    # Create test prompt directory and file
    prompt_root = tmp_path / "oju" / "prompts"
    prompt_dir = prompt_root / "test_agent"
    prompt_dir.mkdir(parents=True, exist_ok=True)
    prompt_file = prompt_dir / "prompt.txt"
    prompt_content = "Test system prompt from file"
    prompt_file.write_text(prompt_content)
    monkeypatch.setattr(agent, "PROMPT_ROOT", prompt_root)
    
    with patch('oju.providers.call_openai') as mock_call:
        mock_call.side_effect = Exception("API Error")
        
        with pytest.raises(Exception) as exc_info:
            agent.Agent(
                agent_name="test_agent",
                model="gpt-4",
                provider="openai",
                api_key="test_key",
                prompt_input="Test input"
            )
        
        assert "Error getting completion from openai (gpt-4): API Error" in str(exc_info.value)
        mock_call.assert_called_once()


def test_agent_rejects_parent_traversal_before_opening(tmp_path, monkeypatch):
    """Test that parent traversal cannot escape the prompt root."""
    prompt_root = tmp_path / "oju" / "prompts"
    outside_prompt = tmp_path / "oju" / "outside" / "prompt.txt"
    outside_prompt.parent.mkdir(parents=True)
    outside_prompt.write_text("Outside prompt")
    monkeypatch.setattr(agent, "PROMPT_ROOT", prompt_root)

    with patch("pathlib.Path.open") as mock_open, patch(
        "oju.providers.call_openai"
    ) as mock_call:
        with pytest.raises(ValueError) as excinfo:
            agent.Agent(
                agent_name="../outside",
                model="gpt-4",
                provider="openai",
                api_key="test_key",
                prompt_input="Test input",
            )

    assert "prompt path must stay within" in str(excinfo.value)
    mock_open.assert_not_called()
    mock_call.assert_not_called()


def test_agent_rejects_absolute_prompt_name_before_opening(tmp_path, monkeypatch):
    """Test that absolute agent names cannot bypass the prompt root."""
    prompt_root = tmp_path / "oju" / "prompts"
    absolute_prompt = tmp_path / "absolute_agent" / "prompt.txt"
    absolute_prompt.parent.mkdir(parents=True)
    absolute_prompt.write_text("Absolute prompt")
    monkeypatch.setattr(agent, "PROMPT_ROOT", prompt_root)

    with patch("pathlib.Path.open") as mock_open, patch(
        "oju.providers.call_openai"
    ) as mock_call:
        with pytest.raises(ValueError) as excinfo:
            agent.Agent(
                agent_name=str(absolute_prompt.parent),
                model="gpt-4",
                provider="openai",
                api_key="test_key",
                prompt_input="Test input",
            )

    assert "prompt path must stay within" in str(excinfo.value)
    mock_open.assert_not_called()
    mock_call.assert_not_called()


def test_agent_with_nested_prompt_file(tmp_path, monkeypatch):
    """Test valid nested prompt names remain supported."""
    prompt_root = tmp_path / "oju" / "prompts"
    prompt_dir = prompt_root / "team" / "nested_agent"
    prompt_dir.mkdir(parents=True)
    prompt_content = "Nested system prompt"
    (prompt_dir / "prompt.txt").write_text(prompt_content)
    monkeypatch.setattr(agent, "PROMPT_ROOT", prompt_root)

    with patch("oju.providers.call_openai") as mock_call:
        mock_call.return_value = "Test response"

        response = agent.Agent(
            agent_name="team/nested_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input="Test input",
        )

    assert response == "Test response"
    mock_call.assert_called_once_with(
        model="gpt-4",
        system_prompt=prompt_content,
        prompt="Test input",
        api_key="test_key",
    )


def test_agent_loads_shipped_prompt():
    """Test shipped prompt names still load normally."""
    with patch("oju.providers.call_openai") as mock_call:
        mock_call.return_value = "Test response"

        response = agent.Agent(
            agent_name="backend_coding_agent",
            model="gpt-4",
            provider="openai",
            api_key="test_key",
            prompt_input="Test input",
        )

    assert response == "Test response"
    mock_call.assert_called_once()
    assert mock_call.call_args.kwargs["system_prompt"]
