"""
Real Estate Industry-Specific Handlers
"""
import logging
from typing import Any, Dict, List
from datetime import datetime, timedelta

from ..base_agent import BaseAgent
from ...core.industry_config import EmergencyHandler, BookingLogic

logger = logging.getLogger(__name__)


class RealEstateEmergencyHandler(EmergencyHandler):
    """Emergency handler for real estate situations"""
    
    def get_emergency_keywords(self) -> List[str]:
        return [
            'urgent', 'closing tomorrow', 'deadline', 'time sensitive',
            'losing the house', 'emergency', 'foreclosure', 'eviction',
            'contract expires', 'offer expires', 'need to sell now',
            'cash offer', 'multiple offers', 'bidding war', 'inspection issues'
        ]
    
    async def assess_severity(self, transcript: str, context: Dict[str, Any]) -> str:
        """Assess urgency for real estate situations"""
        transcript_lower = transcript.lower()
        
        # Critical severity - legal/financial deadlines
        critical_keywords = [
            'foreclosure', 'eviction', 'closing tomorrow', 'contract expires today'
        ]
        if any(keyword in transcript_lower for keyword in critical_keywords):
            return 'critical'
        
        # High severity - time-sensitive opportunities
        high_keywords = [
            'deadline', 'offer expires', 'multiple offers', 'bidding war',
            'losing the house', 'inspection issues'
        ]
        if any(keyword in transcript_lower for keyword in high_keywords):
            return 'high'
        
        # Medium severity - general urgency
        medium_keywords = ['urgent', 'time sensitive', 'need to sell now', 'cash offer']
        if any(keyword in transcript_lower for keyword in medium_keywords):
            return 'medium'
        
        return 'low'
    
    async def generate_response(self, transcript: str, context: Dict[str, Any], severity: str) -> str:
        """Generate appropriate real estate emergency response"""
        
        if severity == 'critical':
            return (
                "I understand you're facing a critical real estate deadline. These situations "
                "require immediate attention from an experienced agent. I'm connecting you with "
                "our senior agent right now who can review your options and take immediate action. "
                "They'll call you within 15 minutes."
            )
        elif severity == 'high':
            return (
                "This sounds like a time-sensitive real estate opportunity that needs quick action. "
                "I'm prioritizing your situation and our top agent will contact you within the hour "
                "to discuss your options. In competitive markets, timing is everything."
            )
        elif severity == 'medium':
            return (
                "I understand this is urgent for you. Let me get you connected with one of our "
                "experienced agents today. I can schedule a consultation within the next 2-3 hours "
                "to discuss your situation and next steps."
            )
        else:
            return (
                "I can help you with your real estate needs. Let me schedule a consultation "
                "with one of our agents to discuss your goals and timeline."
            )


class RealEstateBookingLogic(BookingLogic):
    """Booking logic for real estate consultations and appointments"""
    
    async def get_available_slots(
        self, 
        service_type: str, 
        urgency: str,
        preferred_times: List[str] = None
    ) -> List[Dict[str, Any]]:
        """Get available consultation slots"""
        
        # Real estate operates on longer appointment windows
        if urgency in ['critical', 'emergency']:
            return [
                {
                    "date": "today", 
                    "time": "within 1 hour", 
                    "type": "phone_consultation",
                    "duration": "30 minutes",
                    "agent": "senior_agent"
                },
                {
                    "date": "today", 
                    "time": "within 3 hours", 
                    "type": "in_person_meeting",
                    "duration": "60 minutes", 
                    "agent": "senior_agent"
                }
            ]
        elif urgency == 'high':
            return [
                {
                    "date": "today",
                    "time": "2:00 PM",
                    "type": "phone_consultation", 
                    "duration": "45 minutes"
                },
                {
                    "date": "today",
                    "time": "4:00 PM", 
                    "type": "in_person_meeting",
                    "duration": "90 minutes"
                },
                {
                    "date": "tomorrow",
                    "time": "9:00 AM",
                    "type": "property_visit",
                    "duration": "90 minutes"
                }
            ]
        else:
            # Standard availability
            base_date = datetime.now()
            slots = []
            
            # Generate slots for next 7 days
            for i in range(7):
                check_date = base_date + timedelta(days=i)
                day_name = check_date.strftime("%A").lower()
                
                # Skip if not available on this day
                if day_name == 'sunday' and check_date.hour < 12:
                    continue
                
                # Add morning slots
                if day_name != 'sunday':
                    slots.append({
                        "date": check_date.strftime("%Y-%m-%d"),
                        "time": "9:00 AM",
                        "type": "consultation",
                        "duration": "60 minutes"
                    })
                    slots.append({
                        "date": check_date.strftime("%Y-%m-%d"), 
                        "time": "11:00 AM",
                        "type": "consultation",
                        "duration": "60 minutes"
                    })
                
                # Add afternoon slots
                slots.append({
                    "date": check_date.strftime("%Y-%m-%d"),
                    "time": "2:00 PM", 
                    "type": "consultation",
                    "duration": "60 minutes"
                })
                slots.append({
                    "date": check_date.strftime("%Y-%m-%d"),
                    "time": "4:00 PM",
                    "type": "consultation", 
                    "duration": "60 minutes"
                })
                
                # Add evening slots on weekdays
                if day_name not in ['friday', 'saturday', 'sunday']:
                    slots.append({
                        "date": check_date.strftime("%Y-%m-%d"),
                        "time": "6:00 PM",
                        "type": "consultation",
                        "duration": "60 minutes"
                    })
            
            return slots[:10]  # Return first 10 available slots
    
    async def calculate_pricing(
        self, 
        service_type: str, 
        urgency: str,
        time_of_day: str,
        day_of_week: str
    ) -> Dict[str, Any]:
        """Calculate pricing for real estate services"""
        
        service_prices = {
            'home_buying_consultation': {'min': 0, 'max': 0, 'commission_based': True},
            'home_selling_consultation': {'min': 0, 'max': 0, 'commission_based': True},
            'property_valuation': {'min': 0, 'max': 200},
            'investment_property_analysis': {'min': 200, 'max': 500},
            'first_time_buyer_program': {'min': 0, 'max': 0, 'commission_based': True},
            'urgent_property_assistance': {'min': 100, 'max': 300}
        }
        
        base_price = service_prices.get(
            service_type.replace(' ', '_').lower(), 
            {'min': 0, 'max': 100}
        )
        
        # Apply urgency multipliers (minimal for real estate)
        if urgency in ['critical', 'emergency']:
            if base_price['min'] > 0:
                base_price['min'] = int(base_price['min'] * 1.2)
                base_price['max'] = int(base_price['max'] * 1.2)
        
        # Commission structure explanation
        commission_info = {}
        if base_price.get('commission_based'):
            commission_info = {
                "structure": "commission_based",
                "buyer_commission": "3% (paid by seller)",
                "seller_commission": "6% (3% to each agent)",
                "upfront_cost": "$0"
            }
        
        return {
            "price_range": base_price,
            "diagnostic_fee": 0,  # No diagnostic fees in real estate
            "total_estimate": base_price,
            "commission_info": commission_info,
            "payment_structure": "Results-based compensation" if base_price.get('commission_based') else "Fee-for-service",
            "additional_info": {
                "no_upfront_cost": base_price.get('commission_based', False),
                "success_based": True,
                "consultation_included": True
            }
        }


class RealEstateLeadQualifier:
    """Specialized lead qualification for real estate"""
    
    async def qualify_buyer_lead(self, transcript: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Qualify a potential home buyer"""
        
        transcript_lower = transcript.lower()
        qualification_score = 0.0
        insights = {}
        
        # Check for pre-approval status
        if any(phrase in transcript_lower for phrase in ['pre-approved', 'pre approved', 'approved for']):
            qualification_score += 0.3
            insights['has_preapproval'] = True
        
        # Check for urgency/timeline
        urgent_timeline = ['soon', 'asap', 'quickly', 'this month', 'next month']
        if any(phrase in transcript_lower for phrase in urgent_timeline):
            qualification_score += 0.2
            insights['urgent_timeline'] = True
        
        # Check for specific requirements
        if any(phrase in transcript_lower for phrase in ['bedrooms', 'bathrooms', 'square feet', 'area', 'neighborhood']):
            qualification_score += 0.2
            insights['has_specific_requirements'] = True
        
        # Check for budget discussion
        if any(phrase in transcript_lower for phrase in ['budget', 'price range', 'afford', 'monthly payment']):
            qualification_score += 0.2
            insights['budget_discussed'] = True
        
        # Check for first-time buyer indicators
        if any(phrase in transcript_lower for phrase in ['first time', 'never bought', 'new to buying']):
            qualification_score += 0.1
            insights['first_time_buyer'] = True
        
        return {
            'qualification_score': min(qualification_score, 1.0),
            'lead_type': 'buyer',
            'insights': insights,
            'next_steps': self._get_buyer_next_steps(insights)
        }
    
    async def qualify_seller_lead(self, transcript: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Qualify a potential home seller"""
        
        transcript_lower = transcript.lower()
        qualification_score = 0.0
        insights = {}
        
        # Check for timeline urgency
        urgent_selling = ['need to sell', 'have to move', 'job relocation', 'divorce', 'financial']
        if any(phrase in transcript_lower for phrase in urgent_selling):
            qualification_score += 0.3
            insights['urgent_sale'] = True
        
        # Check for market awareness
        if any(phrase in transcript_lower for phrase in ['market value', 'what\'s it worth', 'recent sales', 'comparable']):
            qualification_score += 0.2
            insights['market_aware'] = True
        
        # Check for property details discussion
        if any(phrase in transcript_lower for phrase in ['bedrooms', 'square feet', 'lot size', 'improvements', 'renovated']):
            qualification_score += 0.2
            insights['property_details_known'] = True
        
        # Check for timeline
        timeline_phrases = ['this month', 'next month', 'spring market', 'summer', 'by end of year']
        if any(phrase in transcript_lower for phrase in timeline_phrases):
            qualification_score += 0.2
            insights['has_timeline'] = True
        
        # Check for readiness indicators
        if any(phrase in transcript_lower for phrase in ['already moved', 'empty house', 'ready to list']):
            qualification_score += 0.1
            insights['ready_to_sell'] = True
        
        return {
            'qualification_score': min(qualification_score, 1.0),
            'lead_type': 'seller',
            'insights': insights,
            'next_steps': self._get_seller_next_steps(insights)
        }
    
    def _get_buyer_next_steps(self, insights: Dict[str, Any]) -> List[str]:
        """Get next steps for buyer leads"""
        next_steps = []
        
        if not insights.get('has_preapproval'):
            next_steps.append("Get pre-approved with a trusted lender")
        
        if not insights.get('has_specific_requirements'):
            next_steps.append("Define your must-haves vs nice-to-haves")
        
        if insights.get('first_time_buyer'):
            next_steps.append("Review first-time buyer programs and incentives")
        
        next_steps.append("Schedule property search consultation")
        next_steps.append("Set up automated listing alerts")
        
        return next_steps
    
    def _get_seller_next_steps(self, insights: Dict[str, Any]) -> List[str]:
        """Get next steps for seller leads"""
        next_steps = []
        
        if not insights.get('market_aware'):
            next_steps.append("Provide comparative market analysis (CMA)")
        
        next_steps.append("Schedule in-home consultation")
        next_steps.append("Discuss pricing strategy")
        next_steps.append("Create marketing plan")
        
        if not insights.get('ready_to_sell'):
            next_steps.append("Review home preparation recommendations")
        
        return next_steps