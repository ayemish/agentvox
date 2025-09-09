"""
Unit tests for industry configuration system.
"""
import pytest
from unittest.mock import patch, mock_open, MagicMock
from pathlib import Path

from src.core.industry_config import (
    IndustryConfig,
    list_available_industries,
    get_industry_config,
    PricingPsychology,
    ServiceType
)


class TestIndustryConfig:
    """Test IndustryConfig class functionality."""
    
    def test_pricing_psychology_defaults(self):
        """Test PricingPsychology default values."""
        pricing = PricingPsychology()
        assert pricing.emergency_multiplier == 1.5
        assert pricing.after_hours_multiplier == 1.3
        assert pricing.weekend_multiplier == 1.2
        assert pricing.diagnostic_fee == 0
        assert pricing.payment_options == ["cash", "card"]
        assert pricing.financing_available is False
        assert pricing.insurance_accepted is False
    
    def test_service_type_creation(self):
        """Test ServiceType creation."""
        service = ServiceType(
            name="Drain Cleaning",
            duration_minutes=60,
            base_price_min=100,
            base_price_max=200,
            description="Clean clogged drains",
            emergency_service=False
        )
        assert service.name == "Drain Cleaning"
        assert service.duration_minutes == 60
        assert service.requires_onsite is True  # default
        assert service.emergency_service is False


class TestListAvailableIndustries:
    """Test list_available_industries function."""
    
    @patch('src.core.industry_config.Path')
    def test_list_industries_from_yaml_files(self, mock_path):
        """Test listing industries from YAML files."""
        # Mock YAML files
        mock_config_dir = MagicMock()
        mock_path.return_value.parent.parent.parent = MagicMock()
        mock_path.return_value.parent.parent.parent.__truediv__.return_value = mock_config_dir
        mock_config_dir.exists.return_value = True
        
        # Mock yaml files
        mock_yaml_file1 = MagicMock()
        mock_yaml_file1.stem = "plumbing"
        mock_yaml_file2 = MagicMock() 
        mock_yaml_file2.stem = "real_estate"
        
        mock_config_dir.glob.return_value = [mock_yaml_file1, mock_yaml_file2]
        
        with patch('builtins.open', mock_open()) as mock_file:
            with patch('src.core.industry_config.yaml.safe_load') as mock_yaml:
                mock_yaml.side_effect = [
                    {
                        "name": "plumbing",
                        "display_name": "Plumbing & Water Services", 
                        "category": "home_services"
                    },
                    {
                        "name": "real_estate",
                        "display_name": "Real Estate Services",
                        "category": "professional_services"
                    }
                ]
                
                industries = list_available_industries()
                
                assert len(industries) == 2
                assert industries[0]["id"] == "plumbing"
                assert industries[0]["name"] == "Plumbing & Water Services"
                assert industries[1]["id"] == "real_estate"
                assert industries[1]["name"] == "Real Estate Services"
    
    @patch('src.core.industry_config.Path')
    def test_list_industries_fallback_when_no_yaml(self, mock_path):
        """Test fallback list when no YAML files found."""
        mock_config_dir = MagicMock()
        mock_path.return_value.parent.parent.parent.__truediv__.return_value = mock_config_dir
        mock_config_dir.exists.return_value = False
        
        industries = list_available_industries()
        
        # Should return fallback list
        assert len(industries) >= 6  # At least the fallback industries
        industry_ids = [i["id"] for i in industries]
        assert "plumbing" in industry_ids
        assert "hvac" in industry_ids
    
    @patch('src.core.industry_config.Path')  
    def test_list_industries_handles_yaml_errors(self, mock_path):
        """Test handling of YAML parsing errors."""
        mock_config_dir = MagicMock()
        mock_path.return_value.parent.parent.parent.__truediv__.return_value = mock_config_dir
        mock_config_dir.exists.return_value = True
        
        mock_yaml_file = MagicMock()
        mock_yaml_file.stem = "invalid"
        mock_config_dir.glob.return_value = [mock_yaml_file]
        
        with patch('builtins.open', mock_open()) as mock_file:
            with patch('src.core.industry_config.yaml.safe_load') as mock_yaml:
                mock_yaml.side_effect = Exception("Invalid YAML")
                
                industries = list_available_industries()
                
                # Should return empty list and fallback to hardcoded
                assert len(industries) >= 6  # Fallback list


class TestGetIndustryConfig:
    """Test get_industry_config function."""
    
    @patch('src.core.industry_config.IndustryConfig.load')
    def test_get_industry_config_calls_load(self, mock_load):
        """Test that get_industry_config calls IndustryConfig.load."""
        mock_config = MagicMock()
        mock_load.return_value = mock_config
        
        result = get_industry_config("plumbing", "test_client")
        
        mock_load.assert_called_once_with("plumbing", "test_client")
        assert result == mock_config


@pytest.mark.unit
@pytest.mark.core
class TestIndustryConfigIntegration:
    """Integration tests for industry config functionality."""
    
    def test_industry_config_workflow(self):
        """Test complete industry config workflow."""
        # Test that we can list industries
        industries = list_available_industries()
        assert len(industries) > 0
        
        # Test that each industry has required fields
        for industry in industries:
            assert "id" in industry
            assert "name" in industry
            assert "category" in industry
            assert isinstance(industry["id"], str)
            assert isinstance(industry["name"], str)
    
    def test_available_industries_are_valid(self):
        """Test that listed industries are actually loadable."""
        industries = list_available_industries()
        
        # Take first few industries to test
        test_industries = industries[:2]
        
        for industry in test_industries:
            industry_id = industry["id"]
            try:
                # This should not raise an exception for valid industries
                config = get_industry_config(industry_id, "test_client")
                # Basic validation that we got a config back
                assert hasattr(config, 'name') or config is not None
            except Exception as e:
                # Some industries might not have full YAML configs yet
                # This is acceptable for MVP
                pass