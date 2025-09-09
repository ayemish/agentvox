"""
Plumbing Industry-Specific Handlers
"""
import logging
from typing import Any, Dict, List
from datetime import datetime, timedelta

from ..base_agent import BaseAgent
from ...core.industry_config import EmergencyHandler, BookingLogic

logger = logging.getLogger(__name__)


class PlumbingEmergencyHandler(EmergencyHandler):
    """Emergency handler for plumbing situations"""
    
    def get_emergency_keywords(self) -> List[str]:
        return [
            'leak', 'flooding', 'burst pipe', 'no water', 'sewage backup', 
            'gas smell', 'emergency', 'water everywhere', 'toilet overflow',
            'frozen pipes', 'no hot water', 'pipe burst', 'water damage',
            'backup', 'overflow', 'gushing water', 'water running'
        ]
    
    async def assess_severity(self, transcript: str, context: Dict[str, Any]) -> str:
        """Assess emergency severity for plumbing issues"""
        transcript_lower = transcript.lower()
        
        # Critical severity indicators - immediate danger
        critical_keywords = ['gas smell', 'gas leak', 'flooding', 'sewage backup']
        if any(keyword in transcript_lower for keyword in critical_keywords):
            return 'critical'
        
        # High severity indicators - major water damage risk
        high_keywords = [
            'burst pipe', 'pipe burst', 'water everywhere', 'gushing water',
            'toilet overflow', 'water damage', 'ceiling leak'
        ]
        if any(keyword in transcript_lower for keyword in high_keywords):
            return 'high'
        
        # Medium severity - disrupting daily life
        medium_keywords = [
            'no water', 'no hot water', 'leak', 'water running', 
            'frozen pipes', 'backup', 'overflow'
        ]
        if any(keyword in transcript_lower for keyword in medium_keywords):
            return 'medium'
        
        return 'low'
    
    async def generate_response(self, transcript: str, context: Dict[str, Any], severity: str) -> str:
        """Generate appropriate plumbing emergency response"""
        
        # Special handling for gas-related issues
        if 'gas' in transcript.lower():
            return (
                "If you smell gas, please leave the building immediately and call the gas company "
                "from a safe location. Do not use any electrical switches or create sparks. "
                "I'm also dispatching our emergency plumber who will arrive within 2 hours "
                "to check your plumbing connections once the gas company clears the area."
            )
        
        if severity == 'critical':
            return (
                "This sounds like a plumbing emergency that could cause significant water damage. "
                "I'm dispatching our emergency technician immediately. In the meantime, try to "
                "locate your main water shutoff valve - it's usually near where the water line "
                "enters your home. Our plumber will arrive within 2 hours with a 1-hour callback guarantee."
            )
        elif severity == 'high':
            return (
                "I understand this is an urgent plumbing issue that needs immediate attention. "
                "I'm prioritizing your service call and can have a technician there today. "
                "We have emergency slots available at 2 PM and 4 PM today. Which works better for you? "
                "Our emergency service includes a 2-hour response guarantee."
            )
        elif severity == 'medium':
            return (
                "I can help you with that plumbing issue. This sounds like something that should "
                "be addressed promptly to prevent it from getting worse. Our next available "
                "appointment is tomorrow morning at 9 AM, or we have a same-day slot available "
                "this afternoon for an additional emergency fee. Which would you prefer?"
            )
        else:
            return (
                "I can help you schedule plumbing service for that issue. Our next available "
                "appointment is tomorrow. We have slots at 9 AM, 11 AM, and 2 PM. "
                "Which time works best for your schedule?"
            )


class PlumbingBookingLogic(BookingLogic):
    """Booking logic for plumbing services"""
    
    async def get_available_slots(
        self, 
        service_type: str, 
        urgency: str,
        preferred_times: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Get available plumbing service slots"""
        
        # Emergency scheduling
        if urgency in ['critical', 'emergency']:
            return [
                {
                    "date": "today", 
                    "time": "within 2 hours", 
                    "service_fee": 200,
                    "guarantee": "2-hour response",
                    "technician": "emergency_certified"
                },
                {
                    "date": "today", 
                    "time": "within 4 hours", 
                    "service_fee": 150,
                    "guarantee": "4-hour response",
                    "technician": "senior_plumber"
                }
            ]
        elif urgency == 'high':
            return [
                {
                    "date": "today",
                    "time": "2:00 PM",
                    "duration": "2 hours",
                    "service_fee": 125,
                    "same_day": True
                },
                {
                    "date": "today",
                    "time": "4:00 PM", 
                    "duration": "2 hours",
                    "service_fee": 125,
                    "same_day": True
                },
                {
                    "date": "tomorrow",
                    "time": "8:00 AM",
                    "duration": "2 hours",
                    "service_fee": 89,
                    "priority_booking": True
                }
            ]
        else:
            # Standard availability
            base_date = datetime.now()
            slots = []
            
            # Generate slots for next 5 business days
            days_added = 0
            for i in range(10):  # Check up to 10 days to get 5 business days
                check_date = base_date + timedelta(days=i+1)  # Start from tomorrow
                day_name = check_date.strftime("%A").lower()
                
                # Skip Sundays (closed)
                if day_name == 'sunday':
                    continue
                
                # Morning slots (7 AM - 12 PM)
                morning_slots = ["08:00", "10:00", "11:00"] if day_name != 'saturday' else ["09:00", "11:00"]
                for time_slot in morning_slots:
                    slots.append({
                        "date": check_date.strftime("%Y-%m-%d"),
                        "time": f"{time_slot} AM",
                        "duration": "2 hours",
                        "service_fee": 89,
                        "time_slot": "morning"
                    })
                
                # Afternoon slots (1 PM - 6 PM)
                afternoon_slots = ["01:00", "03:00", "05:00"] if day_name != 'saturday' else ["01:00", "03:00"]
                for time_slot in afternoon_slots:
                    slots.append({
                        "date": check_date.strftime("%Y-%m-%d"),
                        "time": f"{time_slot} PM", 
                        "duration": "2 hours",
                        "service_fee": 89,
                        "time_slot": "afternoon"
                    })
                
                days_added += 1
                if days_added >= 5:  # Got 5 business days
                    break
            
            return slots[:12]  # Return first 12 available slots
    
    async def calculate_pricing(
        self, 
        service_type: str, 
        urgency: str,
        time_of_day: str,
        day_of_week: str
    ) -> Dict[str, Any]:
        """Calculate pricing for plumbing services"""
        
        service_prices = {
            'drain_cleaning': {'min': 150, 'max': 300},
            'toilet_repair': {'min': 200, 'max': 400},
            'pipe_repair': {'min': 300, 'max': 800},
            'water_heater_service': {'min': 500, 'max': 1500},
            'emergency_plumbing': {'min': 250, 'max': 600}
        }
        
        base_price = service_prices.get(
            service_type.replace(' ', '_').lower(), 
            {'min': 200, 'max': 500}
        )
        
        # Apply multipliers based on urgency and timing
        multiplier = 1.0
        if urgency in ['critical', 'emergency']:
            multiplier = 1.5
        elif urgency == 'high':
            multiplier = 1.3
        
        # After hours and weekend multipliers
        if time_of_day in ['evening', 'night']:
            multiplier *= 1.3
        if day_of_week in ['saturday', 'sunday']:
            multiplier *= 1.2
        
        # Apply multipliers
        final_price = {
            'min': int(base_price['min'] * multiplier),
            'max': int(base_price['max'] * multiplier)
        }
        
        # Service call fee
        diagnostic_fee = 89
        if urgency in ['critical', 'emergency']:
            diagnostic_fee = 0  # Waived for emergencies
        
        return {
            "price_range": final_price,
            "diagnostic_fee": diagnostic_fee,
            "total_estimate": {
                "min": final_price['min'] + diagnostic_fee,
                "max": final_price['max'] + diagnostic_fee
            },
            "pricing_notes": {
                "diagnostic_waived_if_repaired": diagnostic_fee > 0,
                "emergency_premium": urgency in ['critical', 'emergency', 'high'],
                "flat_rate_pricing": True,
                "warranty_included": "1 year parts and labor"
            },
            "payment_options": [
                "cash (5% discount)",
                "credit/debit card", 
                "financing available (0% for 12 months)",
                "insurance claims assistance"
            ],
            "value_propositions": [
                "Licensed, bonded, and insured",
                "Upfront pricing with no surprises",
                "1-year warranty on all work",
                "Available 24/7 for emergencies"
            ]
        }


class PlumbingServiceQualifier:
    """Specialized service qualification for plumbing issues"""
    
    async def qualify_plumbing_issue(self, transcript: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Qualify and categorize plumbing service request"""
        
        transcript_lower = transcript.lower()
        qualification = {
            'service_category': 'general',
            'urgency_score': 0.0,
            'complexity_score': 0.0,
            'symptoms': [],
            'likely_causes': [],
            'recommended_service': 'inspection'
        }
        
        # Drain-related issues
        if any(word in transcript_lower for word in ['drain', 'clog', 'block', 'backup', 'slow']):
            qualification['service_category'] = 'drain_cleaning'
            qualification['symptoms'] = self._extract_drain_symptoms(transcript_lower)
            
        # Toilet-related issues
        elif any(word in transcript_lower for word in ['toilet', 'flush', 'running']):
            qualification['service_category'] = 'toilet_repair'
            qualification['symptoms'] = self._extract_toilet_symptoms(transcript_lower)
            
        # Leak-related issues
        elif any(word in transcript_lower for word in ['leak', 'drip', 'water damage']):
            qualification['service_category'] = 'pipe_repair'
            qualification['symptoms'] = self._extract_leak_symptoms(transcript_lower)
            qualification['urgency_score'] = 0.7  # Leaks are generally urgent
            
        # Water heater issues
        elif any(word in transcript_lower for word in ['water heater', 'hot water', 'no hot water']):
            qualification['service_category'] = 'water_heater_service'
            qualification['symptoms'] = self._extract_water_heater_symptoms(transcript_lower)
        
        # Calculate overall scores
        qualification['urgency_score'] = self._calculate_urgency_score(transcript_lower, qualification)
        qualification['complexity_score'] = self._calculate_complexity_score(transcript_lower, qualification)
        
        # Determine recommended service
        qualification['recommended_service'] = self._recommend_service(qualification)
        
        return qualification
    
    def _extract_drain_symptoms(self, transcript: str) -> List[str]:
        """Extract drain-specific symptoms"""
        symptoms = []
        
        if 'slow' in transcript:
            symptoms.append('slow_drainage')
        if any(word in transcript for word in ['backup', 'backing up']):
            symptoms.append('sewage_backup')
        if any(word in transcript for word in ['smell', 'odor']):
            symptoms.append('foul_odor')
        if 'gurgling' in transcript:
            symptoms.append('gurgling_sounds')
        if any(word in transcript for word in ['completely blocked', 'won\'t drain']):
            symptoms.append('complete_blockage')
            
        return symptoms
    
    def _extract_toilet_symptoms(self, transcript: str) -> List[str]:
        """Extract toilet-specific symptoms"""
        symptoms = []
        
        if 'running' in transcript:
            symptoms.append('constantly_running')
        if any(word in transcript for word in ['won\'t flush', 'not flushing']):
            symptoms.append('no_flush')
        if 'weak flush' in transcript:
            symptoms.append('weak_flush')
        if any(word in transcript for word in ['overflow', 'overflowing']):
            symptoms.append('overflowing')
        if 'rocking' in transcript or 'loose' in transcript:
            symptoms.append('loose_toilet')
            
        return symptoms
    
    def _extract_leak_symptoms(self, transcript: str) -> List[str]:
        """Extract leak-specific symptoms"""
        symptoms = []
        
        if any(word in transcript for word in ['under sink', 'kitchen sink']):
            symptoms.append('under_sink_leak')
        if 'ceiling' in transcript:
            symptoms.append('ceiling_leak')
        if any(word in transcript for word in ['wall', 'behind wall']):
            symptoms.append('wall_leak')
        if 'basement' in transcript:
            symptoms.append('basement_leak')
        if any(word in transcript for word in ['dripping', 'constant drip']):
            symptoms.append('steady_drip')
        if any(word in transcript for word in ['gushing', 'spraying']):
            symptoms.append('major_leak')
            
        return symptoms
    
    def _extract_water_heater_symptoms(self, transcript: str) -> List[str]:
        """Extract water heater symptoms"""
        symptoms = []
        
        if any(word in transcript for word in ['no hot water', 'cold water']):
            symptoms.append('no_hot_water')
        if 'not enough' in transcript:
            symptoms.append('insufficient_hot_water')
        if any(word in transcript for word in ['rusty', 'discolored']):
            symptoms.append('discolored_water')
        if any(word in transcript for word in ['noise', 'banging', 'rumbling']):
            symptoms.append('strange_noises')
        if 'leak' in transcript and 'water heater' in transcript:
            symptoms.append('water_heater_leak')
            
        return symptoms
    
    def _calculate_urgency_score(self, transcript: str, qualification: Dict[str, Any]) -> float:
        """Calculate urgency score based on symptoms and context"""
        score = 0.0
        
        # Base urgency by service category
        category_urgency = {
            'pipe_repair': 0.7,
            'drain_cleaning': 0.4,
            'toilet_repair': 0.5,
            'water_heater_service': 0.3
        }
        
        score = category_urgency.get(qualification['service_category'], 0.3)
        
        # Increase urgency based on specific symptoms
        urgent_symptoms = [
            'sewage_backup', 'overflowing', 'major_leak', 'ceiling_leak', 
            'complete_blockage', 'water_heater_leak'
        ]
        
        for symptom in qualification['symptoms']:
            if symptom in urgent_symptoms:
                score += 0.2
        
        # Check for emergency keywords in transcript
        emergency_words = ['emergency', 'urgent', 'flooding', 'everywhere']
        if any(word in transcript for word in emergency_words):
            score += 0.3
            
        return min(score, 1.0)
    
    def _calculate_complexity_score(self, transcript: str, qualification: Dict[str, Any]) -> float:
        """Calculate complexity score based on issue description"""
        score = 0.0
        
        # Base complexity by service category
        category_complexity = {
            'water_heater_service': 0.8,
            'pipe_repair': 0.7,
            'toilet_repair': 0.4,
            'drain_cleaning': 0.3
        }
        
        score = category_complexity.get(qualification['service_category'], 0.5)
        
        # Increase complexity based on symptoms
        complex_symptoms = [
            'wall_leak', 'ceiling_leak', 'water_heater_leak', 'sewage_backup'
        ]
        
        for symptom in qualification['symptoms']:
            if symptom in complex_symptoms:
                score += 0.2
                
        return min(score, 1.0)
    
    def _recommend_service(self, qualification: Dict[str, Any]) -> str:
        """Recommend appropriate service based on qualification"""
        
        category = qualification['service_category']
        urgency = qualification['urgency_score']
        
        if urgency > 0.7:
            return 'emergency_service'
        elif category == 'drain_cleaning' and 'complete_blockage' in qualification['symptoms']:
            return 'drain_cleaning'
        elif category == 'pipe_repair':
            return 'pipe_repair'
        elif category == 'toilet_repair':
            return 'toilet_repair'
        elif category == 'water_heater_service':
            return 'water_heater_service'
        else:
            return 'general_inspection'