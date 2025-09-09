-- =====================================================
-- Universal Voice Agent Platform - MVP Schema
-- Multi-Industry Support: Plumbers, HVAC, Real Estate, Lawyers, Dentists, Med Spas
-- Multi-Channel Conversation State Management
-- Supports: Voice, SMS, Email, Website Chat, IG DMs, FB DMs
-- =====================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm"; -- For fuzzy text searching

-- =====================================================
-- INDUSTRY & COMPANY CONFIGURATION
-- =====================================================

-- Store industry-specific configurations
CREATE TABLE IF NOT EXISTS industry_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    industry_key VARCHAR(50) UNIQUE NOT NULL, -- 'plumbing', 'real_estate', 'hvac'
    display_name VARCHAR(100) NOT NULL,
    
    -- Core configuration
    config JSONB NOT NULL DEFAULT '{}', -- Full config object
    
    -- Quick access fields
    services JSONB, -- Available services
    business_hours JSONB, -- Operating hours
    emergency_keywords TEXT[], -- Emergency detection
    
    active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Sample industry configurations (can be customized per client)
INSERT INTO industry_configs (industry_key, display_name, config, emergency_keywords) VALUES
('plumbing', 'Plumbing Services', '{
    "service_categories": ["Emergency Plumbing", "Drain Services", "Water Systems", "Repairs", "Installation"],
    "avg_response_time": "1-2 hours",
    "financing_available": true,
    "same_day_service": true,
    "common_issues": ["clogs", "leaks", "water heater", "emergency flooding"]
}'::jsonb, 
ARRAY['emergency', 'flooding', 'burst pipe', 'no water', 'leak', 'overflow']),

('hvac', 'HVAC Services', '{
    "service_categories": ["AC Repair", "Heating Repair", "Installation", "Maintenance", "Emergency Service"],
    "avg_response_time": "2-4 hours", 
    "financing_available": true,
    "seasonal_focus": true,
    "common_issues": ["no cooling", "no heating", "strange noises", "high bills"]
}'::jsonb,
ARRAY['no heat', 'no cooling', 'emergency', 'freezing', 'too hot']),

('real_estate', 'Real Estate', '{
    "service_categories": ["Buying", "Selling", "Investment", "First-time Buyers", "Luxury Homes"],
    "avg_response_time": "same day",
    "market_expertise": true,
    "first_time_buyer_program": true,
    "common_needs": ["home search", "market analysis", "selling advice", "investment properties"]
}'::jsonb,
ARRAY['urgent', 'time sensitive', 'closing soon', 'must sell'])

ON CONFLICT (industry_key) DO UPDATE SET 
    config = EXCLUDED.config,
    emergency_keywords = EXCLUDED.emergency_keywords,
    updated_at = NOW();

-- =====================================================
-- CUSTOMERS - Multi-CRM Support
-- =====================================================

CREATE TABLE IF NOT EXISTS customers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    industry_key VARCHAR(50) REFERENCES industry_configs(industry_key),
    
    -- Core fields
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(255),
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    
    -- Multi-CRM support (flexible for GHL, ServiceTitan, Boulevard)
    primary_crm_type VARCHAR(50) DEFAULT 'ghl', -- 'ghl', 'servicetitan', 'boulevard'
    crm_contacts JSONB DEFAULT '{}', -- {"ghl": "contact_id", "servicetitan": "customer_id"}
    
    -- Business fields
    lifecycle_stage VARCHAR(50) DEFAULT 'lead', -- lead, qualified, customer, closed_won, closed_lost
    lead_source VARCHAR(100), -- voice, sms, website, facebook, instagram, referral
    
    -- Comprehensive metadata
    metadata JSONB DEFAULT '{}', -- Property info, preferences, service history
    tags TEXT[], -- Quick categorization
    
    -- Scoring and value
    quality_score INTEGER DEFAULT 5, -- 1-10 lead quality
    lifetime_value DECIMAL(10,2) DEFAULT 0,
    
    -- Sync tracking
    last_crm_sync TIMESTAMPTZ,
    crm_sync_status VARCHAR(50) DEFAULT 'pending', -- pending, synced, error
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    -- Unique phone per industry
    UNIQUE(industry_key, phone)
);

CREATE INDEX idx_customers_industry ON customers(industry_key);
CREATE INDEX idx_customers_phone ON customers(phone);
CREATE INDEX idx_customers_crm_contacts ON customers USING GIN(crm_contacts);
CREATE INDEX idx_customers_lifecycle ON customers(lifecycle_stage);
CREATE INDEX idx_customers_updated ON customers(updated_at DESC);

-- =====================================================
-- CONVERSATIONS - Multi-Channel State Management
-- =====================================================

CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    
    -- Session and channel management
    session_id UUID NOT NULL, -- Groups related interactions
    channel VARCHAR(50) NOT NULL, -- 'voice', 'sms', 'email', 'website_chat', 'instagram_dm', 'facebook_dm'
    external_conversation_id VARCHAR(255), -- GHL conversation ID, VAPI call ID, etc.
    
    -- State management for AI agents
    current_phase VARCHAR(50), -- 'greeting', 'qualification', 'objection_handling', 'scheduling', 'closing'
    current_agent VARCHAR(50), -- 'router', 'qualifier', 'scheduler', 'closer', 'emergency_handler'
    
    -- Universal urgency handling (configurable per industry)
    urgency_level VARCHAR(20) DEFAULT 'standard', -- 'emergency', 'urgent', 'standard'
    urgency_detected_at TIMESTAMPTZ,
    urgency_keywords_matched TEXT[], -- Which urgency keywords triggered detection
    
    -- Comprehensive context (THIS IS KEY for multi-channel)
    context JSONB DEFAULT '{}', -- All conversation state and variables
    -- Examples: {
    --   "customer_issue": "AC not cooling properly",
    --   "urgency_level": "urgent", 
    --   "appointment_preferences": {"time": "morning", "date_range": "this_week"},
    --   "objections_raised": ["price", "timing"],
    --   "services_discussed": ["AC_repair", "maintenance_plan"],
    --   "previous_channels": ["sms", "voice"],
    --   "crm_manual_notes": "Customer mentioned recent move",
    --   "industry_specific": {"property_type": "residential", "system_age": "5_years"}
    -- }
    
    -- Conversation flow and outcomes
    outcome VARCHAR(50), -- 'scheduled', 'quoted', 'lost', 'follow_up_needed', 'in_progress'
    outcome_value DECIMAL(10,2), -- Estimated or actual revenue
    disposition VARCHAR(100), -- Detailed outcome reason
    
    -- Content management
    transcript TEXT, -- Full transcript for voice calls
    summary TEXT, -- AI-generated summary of key points
    
    -- Integration tracking
    vapi_call_id VARCHAR(255), -- VAPI call identifier
    ghl_conversation_id VARCHAR(255), -- GHL conversation thread
    
    -- Timing
    started_at TIMESTAMPTZ DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    last_activity TIMESTAMPTZ DEFAULT NOW(),
    
    -- Quality and review
    requires_review BOOLEAN DEFAULT false,
    review_notes TEXT
);

CREATE INDEX idx_conversations_customer ON conversations(customer_id);
CREATE INDEX idx_conversations_session ON conversations(session_id);
CREATE INDEX idx_conversations_channel ON conversations(channel);
CREATE INDEX idx_conversations_phase ON conversations(current_phase);
CREATE INDEX idx_conversations_outcome ON conversations(outcome);
CREATE INDEX idx_conversations_activity ON conversations(last_activity DESC);
CREATE INDEX idx_conversations_external_id ON conversations(external_conversation_id);
CREATE INDEX idx_conversations_urgency ON conversations(urgency_level);
CREATE INDEX idx_conversations_urgency_detected ON conversations(urgency_detected_at DESC);

-- =====================================================
-- MESSAGES - Detailed Message History
-- =====================================================

CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    
    -- Message details
    direction VARCHAR(10) NOT NULL, -- 'inbound', 'outbound'
    sender_type VARCHAR(20) NOT NULL, -- 'customer', 'agent', 'system'
    
    -- Content
    content TEXT NOT NULL,
    content_type VARCHAR(50) DEFAULT 'text', -- 'text', 'audio', 'image', 'file'
    
    -- Channel-specific metadata
    channel_metadata JSONB DEFAULT '{}', -- Platform-specific data
    -- Examples: {
    --   "sms": {"from": "+1234567890", "to": "+1865352903"},
    --   "voice": {"duration": 180, "confidence_score": 0.95},
    --   "instagram": {"message_id": "ig_123", "thread_id": "ig_thread_456"}
    -- }
    
    -- Processing and AI
    processed_by_agent VARCHAR(50), -- Which agent processed this
    ai_confidence DECIMAL(3,2), -- 0.00 to 1.00 confidence in processing
    
    -- Integration IDs
    external_message_id VARCHAR(255), -- GHL message ID, VAPI transcript ID
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_messages_direction ON messages(direction);
CREATE INDEX idx_messages_sender_type ON messages(sender_type);
CREATE INDEX idx_messages_created ON messages(created_at DESC);
CREATE INDEX idx_messages_external_id ON messages(external_message_id);

-- =====================================================
-- APPOINTMENTS - Business Outcomes
-- =====================================================

CREATE TABLE IF NOT EXISTS appointments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    conversation_id UUID REFERENCES conversations(id),
    
    -- Multi-CRM appointment tracking
    crm_appointment_id VARCHAR(255), -- Primary CRM appointment ID
    crm_type VARCHAR(50), -- Which CRM this appointment is in
    
    -- Appointment details (universal across industries)
    appointment_type VARCHAR(50) NOT NULL, -- 'service_call', 'estimate', 'consultation', 'emergency', 'showing', 'meeting'
    service_type VARCHAR(100), -- Industry-specific: 'drain_cleaning', 'AC_repair', 'home_showing', 'consultation', etc.
    
    -- Scheduling
    scheduled_at TIMESTAMPTZ NOT NULL,
    duration_minutes INTEGER DEFAULT 60,
    
    -- Assignment (universal - could be technician, agent, lawyer, dentist, etc.)
    assigned_to VARCHAR(255), -- Service provider name/ID
    assigned_metadata JSONB DEFAULT '{}', -- Skills, certifications, contact info, specialties
    
    -- Status and value
    status VARCHAR(50) DEFAULT 'scheduled', -- scheduled, confirmed, in_progress, completed, cancelled, no_show
    estimated_value DECIMAL(10,2),
    actual_value DECIMAL(10,2),
    
    -- Details and notes
    notes TEXT,
    special_instructions TEXT,
    
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_appointments_customer ON appointments(customer_id);
CREATE INDEX idx_appointments_conversation ON appointments(conversation_id);
CREATE INDEX idx_appointments_scheduled ON appointments(scheduled_at);
CREATE INDEX idx_appointments_status ON appointments(status);
CREATE INDEX idx_appointments_crm ON appointments(crm_appointment_id);

-- =====================================================
-- CONVERSATION SUMMARIES - Efficient Context Management
-- =====================================================

CREATE TABLE IF NOT EXISTS conversation_summaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID REFERENCES customers(id) ON DELETE CASCADE,
    
    -- Summary scope
    summary_type VARCHAR(50) NOT NULL, -- 'daily', 'weekly', 'full_history'
    date_range_start TIMESTAMPTZ NOT NULL,
    date_range_end TIMESTAMPTZ NOT NULL,
    
    -- Content
    summary TEXT NOT NULL, -- AI-generated comprehensive summary
    key_topics TEXT[], -- Main discussion topics
    action_items TEXT[], -- Things that need follow-up
    
    -- Metadata
    conversations_included INTEGER, -- How many conversations in this summary
    channels_included TEXT[], -- Which channels were summarized
    
    -- AI processing
    generated_by VARCHAR(50) DEFAULT 'ai_summarizer',
    confidence_score DECIMAL(3,2),
    
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_summaries_customer ON conversation_summaries(customer_id);
CREATE INDEX idx_summaries_type ON conversation_summaries(summary_type);
CREATE INDEX idx_summaries_date_range ON conversation_summaries(date_range_start, date_range_end);

-- =====================================================
-- CRM SYNC LOG - Track Integration Status
-- =====================================================

CREATE TABLE IF NOT EXISTS crm_sync_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- What was synced
    entity_type VARCHAR(50) NOT NULL, -- 'customer', 'conversation', 'appointment', 'message'
    entity_id UUID NOT NULL, -- ID of the synced entity
    
    -- CRM details
    crm_type VARCHAR(50) NOT NULL, -- 'ghl', 'servicetitan', 'boulevard'
    crm_entity_id VARCHAR(255), -- CRM's ID for this entity
    
    -- Sync details
    sync_operation VARCHAR(50) NOT NULL, -- 'create', 'update', 'delete', 'fetch'
    sync_status VARCHAR(50) NOT NULL, -- 'success', 'error', 'partial'
    
    -- Data
    sync_data JSONB, -- What data was synced
    error_details TEXT, -- Error message if failed
    
    -- Timing
    attempted_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX idx_crm_sync_entity ON crm_sync_log(entity_type, entity_id);
CREATE INDEX idx_crm_sync_crm ON crm_sync_log(crm_type);
CREATE INDEX idx_crm_sync_status ON crm_sync_log(sync_status);
CREATE INDEX idx_crm_sync_attempted ON crm_sync_log(attempted_at DESC);

-- =====================================================
-- HELPER FUNCTIONS
-- =====================================================

-- Get complete customer context for AI agents
CREATE OR REPLACE FUNCTION get_customer_context(p_customer_id UUID, p_limit INTEGER DEFAULT 50)
RETURNS JSONB AS $$
DECLARE
    result JSONB;
    customer_data JSONB;
    recent_conversations JSONB;
    latest_summary JSONB;
BEGIN
    -- Get customer basic info
    SELECT to_jsonb(c.*) INTO customer_data
    FROM customers c
    WHERE c.id = p_customer_id;
    
    -- Get recent conversations with context
    SELECT jsonb_agg(
        jsonb_build_object(
            'id', conv.id,
            'channel', conv.channel,
            'phase', conv.current_phase,
            'outcome', conv.outcome,
            'context', conv.context,
            'summary', conv.summary,
            'started_at', conv.started_at,
            'last_activity', conv.last_activity
        ) ORDER BY conv.last_activity DESC
    ) INTO recent_conversations
    FROM conversations conv
    WHERE conv.customer_id = p_customer_id
    LIMIT p_limit;
    
    -- Get latest summary
    SELECT to_jsonb(cs.*) INTO latest_summary
    FROM conversation_summaries cs
    WHERE cs.customer_id = p_customer_id
    ORDER BY cs.created_at DESC
    LIMIT 1;
    
    -- Build complete context
    result := jsonb_build_object(
        'customer', customer_data,
        'recent_conversations', COALESCE(recent_conversations, '[]'::jsonb),
        'latest_summary', latest_summary,
        'context_generated_at', NOW()
    );
    
    RETURN result;
END;
$$ LANGUAGE plpgsql;

-- Update conversation activity timestamp
CREATE OR REPLACE FUNCTION update_conversation_activity()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE conversations 
    SET last_activity = NOW()
    WHERE id = NEW.conversation_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update conversation activity when messages are added
CREATE TRIGGER update_conversation_activity_trigger
    AFTER INSERT ON messages
    FOR EACH ROW
    EXECUTE FUNCTION update_conversation_activity();

-- Update timestamp trigger
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply update triggers
CREATE TRIGGER update_customers_updated_at BEFORE UPDATE ON customers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_appointments_updated_at BEFORE UPDATE ON appointments
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_industry_configs_updated_at BEFORE UPDATE ON industry_configs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- AGENT PERFORMANCE TRACKING
-- =====================================================

-- Agent metrics for performance monitoring
CREATE TABLE IF NOT EXISTS agent_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_type VARCHAR(50) NOT NULL,
    metric_name VARCHAR(100) NOT NULL,
    metric_value DECIMAL(10,4) NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_agent_metrics_agent ON agent_metrics(agent_type);
CREATE INDEX idx_agent_metrics_name ON agent_metrics(metric_name);
CREATE INDEX idx_agent_metrics_created ON agent_metrics(created_at DESC);

-- Agent interaction logs
CREATE TABLE IF NOT EXISTS agent_interactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id VARCHAR(255) NOT NULL, -- Allow both UUID and string IDs from CRMs
    agent_type VARCHAR(50) NOT NULL,
    request_data JSONB DEFAULT '{}',
    response_data JSONB DEFAULT '{}',
    processing_time_ms INTEGER,
    success BOOLEAN DEFAULT true,
    error_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_agent_interactions_customer ON agent_interactions(customer_id);
CREATE INDEX idx_agent_interactions_agent ON agent_interactions(agent_type);
CREATE INDEX idx_agent_interactions_success ON agent_interactions(success);
CREATE INDEX idx_agent_interactions_created ON agent_interactions(created_at DESC);

-- =====================================================
-- ROW LEVEL SECURITY
-- =====================================================

-- Enable RLS on all tables
ALTER TABLE industry_configs ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversation_summaries ENABLE ROW LEVEL SECURITY;
ALTER TABLE crm_sync_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_metrics ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_interactions ENABLE ROW LEVEL SECURITY;

-- Service role has full access (for your backend)
CREATE POLICY "Service role full access" ON industry_configs FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON customers FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON conversations FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON messages FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON appointments FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON conversation_summaries FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON crm_sync_log FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON agent_metrics FOR ALL USING (auth.role() = 'service_role');
CREATE POLICY "Service role full access" ON agent_interactions FOR ALL USING (auth.role() = 'service_role');

-- =====================================================
-- SAMPLE USAGE EXAMPLES
-- =====================================================

/*
-- Example: Start a new voice call (HVAC customer)
INSERT INTO conversations (customer_id, session_id, channel, current_phase, current_agent, vapi_call_id)
VALUES ('customer-uuid', gen_random_uuid(), 'voice', 'greeting', 'router', 'vapi-call-123')
RETURNING *;

-- Example: Add a message to the conversation
INSERT INTO messages (conversation_id, direction, sender_type, content, channel_metadata, external_message_id)
VALUES (
    'conversation-uuid', 
    'inbound', 
    'customer', 
    'My AC stopped working and it''s 95 degrees!',
    '{"voice": {"confidence": 0.96, "duration": 4}}'::jsonb,
    'vapi-transcript-456'
);

-- Example: Get complete customer context for AI
SELECT get_customer_context('customer-uuid', 10);

-- Example: Update conversation context (AI agent state) - Real Estate
UPDATE conversations 
SET context = context || '{"issue_type": "urgent", "urgency_level": "urgent", "service_needed": "home_showing", "price_range": "300k-400k"}'::jsonb,
    current_phase = 'qualification',
    current_agent = 'qualifier'
WHERE id = 'conversation-uuid';

-- Example: Create appointment from conversation - Med Spa
INSERT INTO appointments (customer_id, conversation_id, appointment_type, service_type, scheduled_at, crm_appointment_id, crm_type)
VALUES (
    'customer-uuid',
    'conversation-uuid', 
    'consultation',
    'botox_consultation',
    '2025-01-20 14:00:00+00',
    'ghl-appt-789',
    'ghl'
);

-- Example: Query multi-channel conversation history
SELECT 
    c.channel,
    c.current_phase,
    c.outcome,
    c.context,
    COUNT(m.id) as message_count,
    c.started_at,
    c.last_activity
FROM conversations c
LEFT JOIN messages m ON m.conversation_id = c.id
WHERE c.customer_id = 'customer-uuid'
GROUP BY c.id
ORDER BY c.last_activity DESC;
*/
