"""
Feature Flag System for Migration
Enables gradual rollout of optimal 6-agent architecture
"""
import os
import logging
from typing import Dict, Set
from enum import Enum

logger = logging.getLogger(__name__)


class FeatureFlag(str, Enum):
    # Migration phases
    OPTIMAL_AGENTS_12 = "optimal_agents_12"  # Language + Customer Intelligence
    OPTIMAL_AGENTS_34 = "optimal_agents_34"  # Appointment + Data Operations  
    OPTIMAL_AGENTS_56 = "optimal_agents_56"  # Response + Integration
    OPTIMAL_FULL = "optimal_full"            # Complete optimal system
    
    # Specific fixes
    FIXED_ADDRESS_MAPPING = "fixed_address_mapping"
    FIXED_CONVERSATION_CONTEXT = "fixed_conversation_context"
    CONFIGURABLE_CRM_TAGGING = "configurable_crm_tagging"


class FeatureFlagService:
    """
    Simple feature flag service for migration rollout
    """
    
    def __init__(self):
        # Default flags - start with everything disabled
        self._flags: Dict[str, Set[str]] = {
            # Phase 1: Test with specific customer IDs only
            FeatureFlag.OPTIMAL_AGENTS_12: set(os.getenv("PHASE1_CUSTOMERS", "").split(",") if os.getenv("PHASE1_CUSTOMERS") else []),
            FeatureFlag.OPTIMAL_AGENTS_34: set(),
            FeatureFlag.OPTIMAL_AGENTS_56: set(),
            FeatureFlag.OPTIMAL_FULL: set(),
            
            # Critical fixes - can enable for all customers
            FeatureFlag.FIXED_ADDRESS_MAPPING: set(["ALL"]) if os.getenv("ENABLE_ADDRESS_FIXES") == "true" else set(),
            FeatureFlag.FIXED_CONVERSATION_CONTEXT: set(["ALL"]) if os.getenv("ENABLE_CONTEXT_FIXES") == "true" else set(),
            FeatureFlag.CONFIGURABLE_CRM_TAGGING: set(["ALL"]) if os.getenv("ENABLE_CONFIGURABLE_TAGGING") == "true" else set(),
        }
        
        # Emergency rollback - overrides all flags
        self._emergency_rollback = os.getenv("EMERGENCY_ROLLBACK") == "true"
        
        logger.info(f"Feature flags initialized: {self._get_enabled_flags()}")
    
    def is_enabled(self, flag: FeatureFlag, customer_id: str = None) -> bool:
        """Check if feature flag is enabled for customer"""
        
        # Emergency rollback disables all new features
        if self._emergency_rollback:
            logger.warning("🚨 Emergency rollback active - all new features disabled")
            return False
        
        # Get customer set for this flag
        enabled_customers = self._flags.get(flag.value, set())
        
        # "ALL" means enabled for everyone
        if "ALL" in enabled_customers:
            return True
        
        # Check if specific customer is enabled
        if customer_id and customer_id in enabled_customers:
            return True
        
        return False
    
    def enable_for_customer(self, flag: FeatureFlag, customer_id: str):
        """Enable feature flag for specific customer"""
        if flag.value not in self._flags:
            self._flags[flag.value] = set()
        
        self._flags[flag.value].add(customer_id)
        logger.info(f"Enabled {flag.value} for customer {customer_id}")
    
    def enable_for_all(self, flag: FeatureFlag):
        """Enable feature flag for all customers"""
        self._flags[flag.value] = {"ALL"}
        logger.info(f"Enabled {flag.value} for ALL customers")
    
    def disable(self, flag: FeatureFlag):
        """Disable feature flag completely"""
        self._flags[flag.value] = set()
        logger.info(f"Disabled {flag.value}")
    
    def get_rollout_percentage(self, flag: FeatureFlag) -> float:
        """Get approximate rollout percentage (simplified)"""
        enabled_customers = self._flags.get(flag.value, set())
        
        if "ALL" in enabled_customers:
            return 100.0
        
        # For specific customers, estimate based on count (very rough)
        return min(len(enabled_customers) * 5, 100)  # Assume each customer = 5% (max 20 customers)
    
    def _get_enabled_flags(self) -> Dict[str, int]:
        """Get summary of enabled flags"""
        return {
            flag: len(customers) if "ALL" not in customers else "ALL"
            for flag, customers in self._flags.items()
            if customers
        }


# Global instance
_feature_flags = None

def get_feature_flags() -> FeatureFlagService:
    """Get global feature flag service"""
    global _feature_flags
    if _feature_flags is None:
        _feature_flags = FeatureFlagService()
    return _feature_flags


# Environment variables for configuration:
# PHASE1_CUSTOMERS=contact_id_1,contact_id_2,contact_id_3
# ENABLE_ADDRESS_FIXES=true
# ENABLE_CONTEXT_FIXES=true  
# ENABLE_CONFIGURABLE_TAGGING=true
# EMERGENCY_ROLLBACK=true