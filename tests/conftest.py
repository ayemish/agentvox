"""
Test configuration and fixtures for Voice Agent SaaS Platform tests.
"""
import asyncio
import pytest
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient
import uuid

from src.main import app
from src.core.config import get_settings
from src.core.industry_config import IndustryConfig
from src.agents.universal_voice_agent import UniversalVoiceAgent


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create an instance of the default event loop for the test session."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create test HTTP client for FastAPI app."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_settings():
    """Mock application settings for testing."""
    settings = get_settings()
    # Override with test values
    settings.environment = "test"
    settings.openai_api_key = "test-key"
    settings.supabase_url = None
    settings.supabase_service_key = None
    return settings


@pytest.fixture
def mock_database():
    """Mock database client for testing."""
    mock_db = AsyncMock()
    mock_db.connect = AsyncMock()
    mock_db.disconnect = AsyncMock()
    return mock_db


@pytest.fixture
def sample_customer_id():
    """Generate a test customer ID."""
    return str(uuid.uuid4())


@pytest.fixture
def sample_phone_number():
    """Sample phone number for testing."""
    return "+15551234567"


@pytest.fixture
def plumbing_test_messages():
    """Test messages for plumbing industry."""
    return [
        {
            "message": "I have a burst pipe flooding my basement!",
            "expected_intent": "emergency",
            "expected_urgency": "critical"
        },
        {
            "message": "My kitchen sink is draining slowly",
            "expected_intent": "service_request",
            "expected_urgency": "normal"
        },
        {
            "message": "Can you schedule an appointment for drain cleaning?",
            "expected_intent": "booking",
            "expected_urgency": "normal"
        },
        {
            "message": "What are your rates for plumbing services?",
            "expected_intent": "general_inquiry",
            "expected_urgency": "low"
        }
    ]


@pytest.fixture
def real_estate_test_messages():
    """Test messages for real estate industry."""
    return [
        {
            "message": "I need to sell my house immediately due to job relocation",
            "expected_intent": "selling_urgent",
            "expected_urgency": "high"
        },
        {
            "message": "I'm looking to buy my first home",
            "expected_intent": "buying_consultation",
            "expected_urgency": "normal"
        },
        {
            "message": "What's my home worth in this market?",
            "expected_intent": "property_valuation",
            "expected_urgency": "normal"
        },
        {
            "message": "I want to invest in rental properties",
            "expected_intent": "investment_inquiry",
            "expected_urgency": "low"
        }
    ]


@pytest.fixture
def mock_industry_config():
    """Mock industry configuration for testing."""
    def _create_mock_config(industry_name: str):
        mock_config = MagicMock(spec=IndustryConfig)
        mock_config.name = industry_name
        mock_config.display_name = f"{industry_name.title()} Services"
        mock_config.urgency_keywords = ["emergency", "urgent", "immediately"]
        mock_config.service_types = []
        return mock_config
    return _create_mock_config


@pytest.fixture
def mock_universal_agent():
    """Mock UniversalVoiceAgent for testing."""
    def _create_mock_agent(industry: str, client_id: str = "test_client"):
        mock_agent = AsyncMock(spec=UniversalVoiceAgent)
        mock_agent.industry_config = MagicMock()
        mock_agent.industry_config.name = industry
        return mock_agent
    return _create_mock_agent


@pytest.fixture
def api_test_data():
    """Common test data for API tests."""
    return {
        "valid_industries": ["plumbing", "real_estate"],
        "test_messages": {
            "emergency": "I have a gas leak emergency!",
            "routine": "My sink is clogged",
            "booking": "I need to schedule an appointment",
            "inquiry": "What are your service rates?"
        },
        "expected_responses": {
            "plumbing_emergency": {
                "urgency_level": "critical",
                "intent_detected": "emergency"
            },
            "real_estate_consultation": {
                "urgency_level": "normal", 
                "intent_detected": "general_inquiry"
            }
        }
    }


@pytest.fixture(autouse=True)
def mock_openai():
    """Mock OpenAI API calls for testing."""
    with pytest.MonkeyPatch().context() as m:
        # Mock any OpenAI calls if needed
        yield m


@pytest.fixture
def mock_vapi_webhook_data():
    """Sample VAPI webhook data for testing."""
    return {
        "type": "transcript",
        "call": {
            "id": "test-call-123",
            "customer": {
                "number": "+15551234567"
            }
        },
        "message": {
            "transcript": "Hello, I need help with plumbing"
        }
    }