#!/usr/bin/env python3
"""
Update Tennessee Standard config with missing sections
"""

import yaml
from pathlib import Path

# Load existing config
config_path = Path("config/clients/tennessee_standard/client_config.yaml")
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Add missing sections
updates = {
    # Add client_id to client_info
    "client_info": {
        **config.get("client_info", {}),
        "client_id": "tennessee_standard"
    },
    
    # Add VAPI integration section
    "vapi_integration": {
        "assistant_id": "2e284d87-0f96-48a2-ba5e-c09a13ab9354",
        "backup_assistant_id": None
    },
    
    # Add API credentials section (references only, no actual secrets)
    "api_credentials": {
        "ghl": {
            "location_id": "nzRSWNuVjRpYxyPoZYx6",
            "calendar_id": "WXx2zpJfOCPuIolzdxZq"
        }
    },
    
    # Add knowledge base section
    "knowledge_base": {
        "faq_responses": {
            "pricing": {
                "triggers": ["cost", "price", "how much", "estimate", "quote"],
                "response": "Our diagnostic fee is $89, which goes toward any repair work. Final pricing depends on the specific issue, but we always provide multiple options to fit different budgets. No surprises!"
            },
            "business_hours": {
                "triggers": ["hours", "open", "closed", "when", "time"],
                "response": "We're open Monday through Friday 7:30 AM to 5:00 PM. We also offer 24/7 emergency service for urgent plumbing issues like flooding or burst pipes."
            },
            "service_area": {
                "triggers": ["service area", "do you come to", "cover", "travel"],
                "response": "We serve the Greater Knoxville area including Knoxville, Maryville, and Oak Ridge. What's your zip code? I can confirm we service your specific area."
            }
        },
        "services_expertise": {
            "drain_cleaning": {
                "description": "Professional drain cleaning using state-of-the-art equipment including camera inspection",
                "common_signs": ["slow drains", "clogs", "bad odors", "gurgling sounds", "water backing up"],
                "typical_duration": "1-2 hours depending on severity",
                "price_range": "$150-$350",
                "prevention_advice": "Avoid grease, hair, and foreign objects down drains. Consider annual maintenance."
            },
            "water_heater_service": {
                "description": "Complete water heater services - repair, replacement, and maintenance",
                "brands_serviced": ["Rheem", "Bradford White", "AO Smith", "Navien", "most major brands"],
                "typical_lifespan": "8-12 years for tank units, 15-20 years for tankless",
                "common_issues": ["no hot water", "lukewarm water", "rusty water", "loud noises", "leaking"]
            }
        }
    },
    
    # Add communication templates
    "communication_templates": {
        "sms_templates": {
            "appointment_confirmation": {
                "template": "Hi {name}! Appt confirmed {date} at {time} for {service} at {address}. Questions? (865) 352-9003 -TN Standard",
                "max_length": 160
            },
            "appointment_reminder": {
                "template": "Reminder: TN Standard plumber arriving {time} today for {service}. Questions? (865) 352-9003",
                "max_length": 160
            }
        }
    },
    
    # Add business operations
    "business_operations": {
        "business_hours": config.get("business_hours", {}),
        "service_areas": {
            "primary": config.get("service_area", {}).get("primary", "Greater Knoxville Area"),
            "cities": ["Knoxville", "Maryville", "Oak Ridge"],
            "zip_codes": ["37912", "37934", "37804", "37830"]
        },
        "pricing": {
            "diagnostic_fee": 89,
            "emergency_multiplier": 1.5,
            "service_ranges": {
                "drain_cleaning": {"min": 150, "max": 350},
                "toilet_repair": {"min": 125, "max": 275},
                "water_heater_repair": {"min": 200, "max": 800},
                "leak_repair": {"min": 175, "max": 450}
            }
        }
    }
}

# Merge updates with existing config
for key, value in updates.items():
    if key not in config or not config[key]:
        config[key] = value
    elif isinstance(value, dict) and isinstance(config.get(key), dict):
        # Merge dictionaries
        config[key].update(value)
    else:
        config[key] = value

# Write updated config
with open(config_path, 'w') as f:
    yaml.dump(config, f, default_flow_style=False, sort_keys=False, allow_unicode=True)

print("✅ Updated Tennessee Standard config with missing sections!")