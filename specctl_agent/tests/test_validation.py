"""
Unit tests for validation utilities.
"""

import os
import pytest
from unittest.mock import patch, MagicMock
from specctl_agent.validation import (
    validate_transformation_mode,
    validate_file_path,
    validate_directory,
    validate_aws_credentials,
    validate_required_fields,
    detect_orphan_services,
    validate_configuration,
    _is_selector_match,
)


class TestValidateTransformationMode:
    """Tests for validate_transformation_mode function."""
    
    def test_valid_modes(self):
        """Test that valid transformation modes are accepted."""
        assert validate_transformation_mode("k2e") is True
        assert validate_transformation_mode("e2k") is True
        assert validate_transformation_mode("d2k") is True
    
    def test_invalid_mode(self):
        """Test that invalid transformation modes are rejected."""
        assert validate_transformation_mode("invalid") is False
        assert validate_transformation_mode("k8s") is False
        assert validate_transformation_mode("ecs") is False
    
    def test_empty_mode(self):
        """Test that empty mode is rejected."""
        assert validate_transformation_mode("") is False
        assert validate_transformation_mode(None) is False


class TestValidateFilePath:
    """Tests for validate_file_path function."""
    
    def test_valid_file(self, tmp_path):
        """Test that valid file path is accepted."""
        test_file = tmp_path / "test.yaml"
        test_file.write_text("test content")
        
        assert validate_file_path(str(test_file)) is True
    
    def test_nonexistent_file(self):
        """Test that nonexistent file is rejected."""
        assert validate_file_path("/nonexistent/file.yaml") is False
    
    def test_directory_as_file(self, tmp_path):
        """Test that directory is rejected when file is expected."""
        assert validate_file_path(str(tmp_path)) is False
    
    def test_empty_path(self):
        """Test that empty path is rejected."""
        assert validate_file_path("") is False
        assert validate_file_path(None) is False


class TestValidateDirectory:
    """Tests for validate_directory function."""
    
    def test_valid_directory(self, tmp_path):
        """Test that valid directory path is accepted."""
        assert validate_directory(str(tmp_path)) is True
    
    def test_nonexistent_directory(self):
        """Test that nonexistent directory is rejected."""
        assert validate_directory("/nonexistent/directory") is False
    
    def test_file_as_directory(self, tmp_path):
        """Test that file is rejected when directory is expected."""
        test_file = tmp_path / "test.yaml"
        test_file.write_text("test content")
        
        assert validate_directory(str(test_file)) is False
    
    def test_empty_path(self):
        """Test that empty path is rejected."""
        assert validate_directory("") is False
        assert validate_directory(None) is False


class TestValidateAwsCredentials:
    """Tests for validate_aws_credentials function."""
    
    def test_credentials_in_environment(self):
        """Test that credentials in environment variables are detected."""
        with patch.dict(os.environ, {
            "AWS_ACCESS_KEY_ID": "test_key",
            "AWS_SECRET_ACCESS_KEY": "test_secret"
        }):
            assert validate_aws_credentials() is True
    
    def test_credentials_in_boto3_session(self):
        """Test that credentials in boto3 session are detected."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("boto3.Session") as mock_session:
                mock_creds = MagicMock()
                mock_session.return_value.get_credentials.return_value = mock_creds
                
                assert validate_aws_credentials() is True
    
    def test_no_credentials(self):
        """Test that missing credentials are detected."""
        with patch.dict(os.environ, {}, clear=True):
            with patch("boto3.Session") as mock_session:
                mock_session.return_value.get_credentials.return_value = None
                
                assert validate_aws_credentials() is False


class TestValidateRequiredFields:
    """Tests for validate_required_fields function."""
    
    def test_all_fields_present(self):
        """Test that validation passes when all fields are present."""
        spec = {
            "name": "test",
            "image": "nginx",
            "port": 80
        }
        required = ["name", "image", "port"]
        
        is_valid, missing = validate_required_fields(spec, required)
        assert is_valid is True
        assert missing == []
    
    def test_missing_fields(self):
        """Test that missing fields are detected."""
        spec = {
            "name": "test",
            "image": "nginx"
        }
        required = ["name", "image", "port"]
        
        is_valid, missing = validate_required_fields(spec, required)
        assert is_valid is False
        assert "port" in missing
    
    def test_nested_fields(self):
        """Test that nested fields can be validated."""
        spec = {
            "metadata": {
                "name": "test",
                "namespace": "default"
            },
            "spec": {
                "replicas": 3
            }
        }
        required = ["metadata.name", "metadata.namespace", "spec.replicas"]
        
        is_valid, missing = validate_required_fields(spec, required)
        assert is_valid is True
        assert missing == []
    
    def test_missing_nested_fields(self):
        """Test that missing nested fields are detected."""
        spec = {
            "metadata": {
                "name": "test"
            }
        }
        required = ["metadata.name", "metadata.namespace", "spec.replicas"]
        
        is_valid, missing = validate_required_fields(spec, required)
        assert is_valid is False
        assert "metadata.namespace" in missing
        assert "spec.replicas" in missing
    
    def test_empty_spec(self):
        """Test that empty spec is handled."""
        is_valid, missing = validate_required_fields({}, ["name"])
        assert is_valid is False
        assert "name" in missing
        
        is_valid, missing = validate_required_fields(None, ["name"])
        assert is_valid is False
        assert "name" in missing


class TestIsSelectorMatch:
    """Tests for _is_selector_match helper function."""
    
    def test_exact_match(self):
        """Test that exact match is detected."""
        selector = {"app": "nginx", "env": "prod"}
        labels = {"app": "nginx", "env": "prod"}
        
        assert _is_selector_match(selector, labels) is True
    
    def test_subset_match(self):
        """Test that selector subset of labels matches."""
        selector = {"app": "nginx"}
        labels = {"app": "nginx", "env": "prod", "version": "1.0"}
        
        assert _is_selector_match(selector, labels) is True
    
    def test_no_match(self):
        """Test that non-matching selector is detected."""
        selector = {"app": "nginx", "env": "prod"}
        labels = {"app": "nginx", "env": "dev"}
        
        assert _is_selector_match(selector, labels) is False
    
    def test_empty_selector(self):
        """Test that empty selector does not match."""
        assert _is_selector_match({}, {"app": "nginx"}) is False


class TestDetectOrphanServices:
    """Tests for detect_orphan_services function."""
    
    def test_no_orphans(self):
        """Test that matched services are not detected as orphans."""
        services = [
            {
                "metadata": {"name": "nginx-service"},
                "spec": {"selector": {"app": "nginx"}}
            }
        ]
        deployments = [
            {
                "metadata": {"name": "nginx-deployment"},
                "spec": {
                    "template": {
                        "metadata": {
                            "labels": {"app": "nginx", "version": "1.0"}
                        }
                    }
                }
            }
        ]
        
        orphans = detect_orphan_services(services, deployments)
        assert orphans == []
    
    def test_orphan_service(self):
        """Test that orphan service is detected."""
        services = [
            {
                "metadata": {"name": "redis-service"},
                "spec": {"selector": {"app": "redis"}}
            }
        ]
        deployments = [
            {
                "metadata": {"name": "nginx-deployment"},
                "spec": {
                    "template": {
                        "metadata": {
                            "labels": {"app": "nginx"}
                        }
                    }
                }
            }
        ]
        
        orphans = detect_orphan_services(services, deployments)
        assert "redis-service" in orphans
    
    def test_headless_service_ignored(self):
        """Test that headless services (no selector) are not flagged as orphans."""
        services = [
            {
                "metadata": {"name": "headless-service"},
                "spec": {}  # No selector
            }
        ]
        deployments = []
        
        orphans = detect_orphan_services(services, deployments)
        assert orphans == []
    
    def test_multiple_services(self):
        """Test detection with multiple services."""
        services = [
            {
                "metadata": {"name": "nginx-service"},
                "spec": {"selector": {"app": "nginx"}}
            },
            {
                "metadata": {"name": "redis-service"},
                "spec": {"selector": {"app": "redis"}}
            },
            {
                "metadata": {"name": "postgres-service"},
                "spec": {"selector": {"app": "postgres"}}
            }
        ]
        deployments = [
            {
                "metadata": {"name": "nginx-deployment"},
                "spec": {
                    "template": {
                        "metadata": {
                            "labels": {"app": "nginx"}
                        }
                    }
                }
            }
        ]
        
        orphans = detect_orphan_services(services, deployments)
        assert "redis-service" in orphans
        assert "postgres-service" in orphans
        assert "nginx-service" not in orphans


class TestValidateConfiguration:
    """Tests for validate_configuration function."""
    
    def test_k2e_valid_file(self, tmp_path):
        """Test k2e mode with valid file."""
        test_file = tmp_path / "test.yaml"
        test_file.write_text("test content")
        
        is_valid, errors = validate_configuration("k2e", source_path=str(test_file))
        assert is_valid is True
        assert errors == []
    
    def test_k2e_valid_directory(self, tmp_path):
        """Test k2e mode with valid directory."""
        is_valid, errors = validate_configuration("k2e", source_path=str(tmp_path))
        assert is_valid is True
        assert errors == []
    
    def test_k2e_missing_source(self):
        """Test k2e mode without source path."""
        is_valid, errors = validate_configuration("k2e")
        assert is_valid is False
        assert any("Source path is required" in err for err in errors)
    
    def test_k2e_invalid_source(self):
        """Test k2e mode with invalid source path."""
        is_valid, errors = validate_configuration("k2e", source_path="/nonexistent")
        assert is_valid is False
        assert any("does not exist" in err for err in errors)
    
    def test_e2k_valid(self):
        """Test e2k mode with valid parameters."""
        with patch("specctl_agent.validation.validate_aws_credentials", return_value=True):
            is_valid, errors = validate_configuration(
                "e2k",
                cluster_name="test-cluster",
                region_name="us-west-2"
            )
            assert is_valid is True
            assert errors == []
    
    def test_e2k_missing_cluster(self):
        """Test e2k mode without cluster name."""
        with patch("specctl_agent.validation.validate_aws_credentials", return_value=True):
            is_valid, errors = validate_configuration("e2k", region_name="us-west-2")
            assert is_valid is False
            assert any("Cluster name is required" in err for err in errors)
    
    def test_e2k_missing_region(self):
        """Test e2k mode without region name."""
        with patch("specctl_agent.validation.validate_aws_credentials", return_value=True):
            is_valid, errors = validate_configuration("e2k", cluster_name="test-cluster")
            assert is_valid is False
            assert any("Region name is required" in err for err in errors)
    
    def test_e2k_missing_credentials(self):
        """Test e2k mode without AWS credentials."""
        with patch("specctl_agent.validation.validate_aws_credentials", return_value=False):
            is_valid, errors = validate_configuration(
                "e2k",
                cluster_name="test-cluster",
                region_name="us-west-2"
            )
            assert is_valid is False
            assert any("AWS credentials not found" in err for err in errors)
    
    def test_d2k_valid(self, tmp_path):
        """Test d2k mode with valid file."""
        test_file = tmp_path / "docker-compose.yaml"
        test_file.write_text("test content")
        
        is_valid, errors = validate_configuration("d2k", source_path=str(test_file))
        assert is_valid is True
        assert errors == []
    
    def test_d2k_missing_source(self):
        """Test d2k mode without source path."""
        is_valid, errors = validate_configuration("d2k")
        assert is_valid is False
        assert any("Source path is required" in err for err in errors)
    
    def test_invalid_mode(self):
        """Test with invalid transformation mode."""
        is_valid, errors = validate_configuration("invalid")
        assert is_valid is False
        assert any("Invalid transformation mode" in err for err in errors)
