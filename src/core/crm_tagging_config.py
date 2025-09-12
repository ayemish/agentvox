"""
CRM Tagging Configuration Manager

Loads and manages configurable CRM tagging rules for each client.
Provides fine-grained control over when and how GHL contacts are tagged.
"""

import logging
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class CRMTaggingConfig:
    """Manages CRM tagging configuration for a specific client"""
    
    def __init__(self, client_id: str, industry: str):
        self.client_id = client_id
        self.industry = industry
        self.config = self._load_config()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load tagging configuration from YAML file"""
        config_path = Path(f"config/clients/{self.client_id}/crm_tagging_config.yaml")
        
        if not config_path.exists():
            logger.warning(f"No CRM tagging config found for {self.client_id}, using defaults")
            return self._get_default_config()
            
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                logger.info(f"Loaded CRM tagging config for {self.client_id}")
                return config
        except Exception as e:
            logger.error(f"Failed to load CRM tagging config for {self.client_id}: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return safe default configuration with all tagging disabled"""
        return {
            "auto_tagging_enabled": False,
            "global_settings": {
                "tag_prefix": "ai_",
                "max_tags_per_action": 3,
                "preserve_existing_tags": True,
                "preserve_existing_source": True
            },
            "contact_creation": {"enabled": False},
            "post_call_followup": {"enabled": False},
            "vapi_functions": {"enabled": False},
            "contact_updates": {"enabled": False},
            "conditional_rules": {"enabled": False},
            "webhooks": {"enabled": False},
            "debug": {
                "log_tagging_operations": True,
                "log_tag_changes": True,
                "send_tagging_reports": False
            }
        }
    
    def is_auto_tagging_enabled(self) -> bool:
        """Check if automatic tagging is enabled globally"""
        return self.config.get("auto_tagging_enabled", False)
    
    def should_tag_contact_creation(self) -> bool:
        """Check if contact creation should add tags"""
        return (self.is_auto_tagging_enabled() and 
                self.config.get("contact_creation", {}).get("enabled", False))
    
    def should_tag_post_call_followup(self) -> bool:
        """Check if post-call follow-up should add tags"""
        return (self.is_auto_tagging_enabled() and 
                self.config.get("post_call_followup", {}).get("enabled", False))
    
    def should_tag_vapi_functions(self) -> bool:
        """Check if VAPI functions should add tags"""
        return (self.is_auto_tagging_enabled() and 
                self.config.get("vapi_functions", {}).get("enabled", False))
    
    def should_tag_contact_updates(self) -> bool:
        """Check if contact updates should add tags"""  
        return (self.is_auto_tagging_enabled() and
                self.config.get("contact_updates", {}).get("enabled", False))
    
    def get_contact_creation_tags(self, channel: str, urgency: str = "normal") -> List[str]:
        """Get tags for new contact creation"""
        if not self.should_tag_contact_creation():
            return []
            
        creation_config = self.config.get("contact_creation", {})
        tags = []
        
        # Add default tags
        default_tags = creation_config.get("default_tags", [])
        tags.extend(default_tags)
        
        # Add channel-based tags
        channel_tags = creation_config.get("channel_tags", {})
        if channel in channel_tags:
            tags.append(channel_tags[channel])
        
        # Add industry tags if enabled
        industry_config = creation_config.get("industry_tags", {})
        if industry_config.get("enabled", False):
            tags.extend(industry_config.get("tags", []))
        
        # Add urgency tags if enabled
        urgency_config = creation_config.get("urgency_tags", {})
        if urgency_config.get("enabled", False):
            urgency_tag = urgency_config.get("tags", {}).get(urgency)
            if urgency_tag:
                tags.append(urgency_tag)
        
        return self._apply_tag_prefix(tags)
    
    def get_contact_creation_source(self, channel: str) -> Optional[str]:
        """Get source value for new contact creation"""
        if not self.should_tag_contact_creation():
            return None
            
        creation_config = self.config.get("contact_creation", {})
        source_template = creation_config.get("source_template", "")
        
        if source_template:
            return source_template.format(channel=channel)
        return None
    
    def get_post_call_followup_tags(self, call_outcome: str = "completed") -> List[str]:
        """Get tags for post-call follow-up"""
        if not self.should_tag_post_call_followup():
            return []
            
        followup_config = self.config.get("post_call_followup", {})
        tags = []
        
        # Add date-stamped follow-up tag
        if followup_config.get("add_followup_tags", False):
            tag_template = followup_config.get("followup_tag_template", "ai_followup_{date}")
            date_str = datetime.now().strftime("%Y%m%d")
            tags.append(tag_template.format(date=date_str))
        
        # Add outcome-based tags
        outcome_config = followup_config.get("outcome_tags", {})
        if outcome_config.get("enabled", False):
            outcome_tags = outcome_config.get("tags", {})
            if call_outcome in outcome_tags:
                tags.append(outcome_tags[call_outcome])
        
        return self._apply_tag_prefix(tags)
    
    def get_post_call_followup_source(self) -> Optional[str]:
        """Get source value for post-call follow-up"""
        if not self.should_tag_post_call_followup():
            return None
            
        followup_config = self.config.get("post_call_followup", {})
        if not followup_config.get("update_source", False):
            return None
            
        source_template = followup_config.get("source_template", "")
        if source_template:
            date_str = datetime.now().strftime("%Y-%m-%d")
            return source_template.format(date=date_str)
        return None
    
    def get_vapi_function_tags(self, function_name: str) -> List[str]:
        """Get tags for VAPI function calls"""
        if not self.should_tag_vapi_functions():
            return []
            
        vapi_config = self.config.get("vapi_functions", {})
        function_config = vapi_config.get(function_name, {})
        
        if not function_config.get("enabled", False):
            return []
            
        tags = function_config.get("tags", [])
        return self._apply_tag_prefix(tags)
    
    def should_preserve_existing_tags(self) -> bool:
        """Check if existing tags should be preserved"""
        global_settings = self.config.get("global_settings", {})
        return global_settings.get("preserve_existing_tags", True)
    
    def should_preserve_existing_source(self) -> bool:
        """Check if existing source should be preserved"""
        global_settings = self.config.get("global_settings", {})
        return global_settings.get("preserve_existing_source", True)
    
    def _apply_tag_prefix(self, tags: List[str]) -> List[str]:
        """Apply configured prefix to tags"""
        global_settings = self.config.get("global_settings", {})
        prefix = global_settings.get("tag_prefix", "")
        
        if not prefix:
            return tags
            
        prefixed_tags = []
        for tag in tags:
            if not tag.startswith(prefix):
                prefixed_tags.append(f"{prefix}{tag}")
            else:
                prefixed_tags.append(tag)
        return prefixed_tags
    
    def get_max_tags_per_action(self) -> int:
        """Get maximum number of tags to add per action"""
        global_settings = self.config.get("global_settings", {})
        return global_settings.get("max_tags_per_action", 3)
    
    def should_log_tagging_operations(self) -> bool:
        """Check if tagging operations should be logged"""
        debug_config = self.config.get("debug", {})
        return debug_config.get("log_tagging_operations", True)
    
    def should_log_tag_changes(self) -> bool:
        """Check if tag changes should be logged"""
        debug_config = self.config.get("debug", {})
        return debug_config.get("log_tag_changes", True)
    
    def log_tagging_operation(self, operation: str, contact_id: str, 
                            original_tags: List[str], new_tags: List[str],
                            original_source: str = "", new_source: str = ""):
        """Log tagging operation for debugging"""
        if not self.should_log_tagging_operations():
            return
            
        logger.info(f"CRM Tagging - {operation} for contact {contact_id}")
        
        if self.should_log_tag_changes():
            logger.info(f"  Original tags: {original_tags}")
            logger.info(f"  New tags: {new_tags}")
            if original_source != new_source:
                logger.info(f"  Source changed: '{original_source}' → '{new_source}'")


def get_crm_tagging_config(client_id: str, industry: str) -> CRMTaggingConfig:
    """Factory function to get CRM tagging configuration"""
    return CRMTaggingConfig(client_id, industry)