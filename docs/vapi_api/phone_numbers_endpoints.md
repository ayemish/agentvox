# VAPI Phone Numbers API Endpoints

**Base URL**: `https://api.vapi.ai`  
**Authentication**: Bearer token required

## Table of Contents
- [List Phone Numbers](#list-phone-numbers)
- [Create Phone Number](#create-phone-number)
- [Phone Number Types](#phone-number-types)

---

## List Phone Numbers

**Endpoint**: `GET /phone-number`  
**Source**: https://docs.vapi.ai/api-reference/phone-numbers/list

### Query Parameters
- `limit` (optional): Maximum number of items to return (0-1000, default: 100)
- `createdAtGt/Lt/Ge/Le` (optional): Filter by creation date
- `updatedAtGt/Lt/Ge/Le` (optional): Filter by update date

### Response
Returns an array of phone number objects. The response varies by provider type:

#### ByoPhoneNumber (16 properties)
Bring Your Own number configuration

#### TwilioPhoneNumber (19 properties)  
Twilio-provided phone numbers with extensive configuration

#### VonagePhoneNumber (15 properties)
Vonage-provided phone numbers

#### VapiPhoneNumber (17 properties)
VAPI-managed phone numbers

#### TelnyxPhoneNumber (15 properties)
Telnyx-provided phone numbers

---

## Create Phone Number

**Endpoint**: `POST /phone-number`  
**Source**: https://docs.vapi.ai/api-reference/phone-numbers/create

### Request Body
Choose one phone number type:

#### ByoPhoneNumber (11 properties)
For bringing your own phone number:
- Configure SIP settings
- Set up routing and forwarding
- Define authentication parameters

#### TwilioPhoneNumber (14 properties)  
For Twilio-hosted numbers:
- Account SID and auth token
- Phone number selection/purchase
- Webhook configuration
- Voice settings and routing

#### VonagePhoneNumber (10 properties)
For Vonage-hosted numbers:
- API key and secret
- Number configuration
- Application settings

#### VapiPhoneNumber (11 properties)
For VAPI-managed numbers:
- Automated provisioning
- Built-in routing
- Simplified configuration

#### TelnyxPhoneNumber (10 properties)
For Telnyx-hosted numbers:
- API key configuration
- Number selection
- Connection settings

### Response
Returns the created phone number object with provider-specific properties:

#### Common Response Properties
All phone number types include:
- `id`: Unique identifier
- `orgId`: Organization ID  
- `createdAt`/`updatedAt`: Timestamps
- `name`: Reference name
- `assistantId`: Default assistant
- `serverUrl`: Webhook endpoint

#### Provider-Specific Properties
Response includes additional properties based on the provider type (15-19 properties total).

---

## Phone Number Types

### Bring Your Own (BYO)
- Use existing phone numbers
- SIP/PSTN integration
- Custom routing configuration
- Full control over telephony stack

### Twilio Integration
- Largest selection of phone numbers globally
- Advanced telephony features
- Comprehensive API integration
- Enterprise-grade reliability

### Vonage Integration  
- Global phone number coverage
- Competitive pricing
- API-first approach
- Real-time communication features

### VAPI Managed
- Simplified setup and management
- Built-in optimization for voice AI
- Automatic scaling and routing
- Reduced configuration complexity

### Telnyx Integration
- Mission-critical infrastructure
- Global coverage
- Advanced routing capabilities
- Developer-friendly APIs

---

## Key Features

### Provider Flexibility
- Multiple telephony providers supported
- Mix and match providers per use case
- Easy switching between providers
- Provider-specific optimizations

### Configuration Options
Each provider offers different configuration levels:
- **BYO**: Maximum flexibility, requires technical setup
- **Twilio**: Rich feature set, moderate complexity
- **Vonage**: Balanced features and simplicity  
- **VAPI**: Simplified setup, optimized for voice AI
- **Telnyx**: Enterprise features, developer-focused

### Integration Capabilities
- Webhook configuration for call events
- Assistant assignment per number
- Server URL routing
- Custom metadata support

### Management Features
- Centralized number management
- Usage tracking and analytics
- Cost monitoring
- Automated provisioning (provider-dependent)

---

## Best Practices

### Provider Selection
- **BYO**: When you have existing phone infrastructure
- **Twilio**: For maximum features and global reach
- **Vonage**: For cost-effective global solutions
- **VAPI**: For simplified voice AI integration
- **Telnyx**: For enterprise-grade requirements

### Configuration
- Set up appropriate webhooks for call handling
- Configure fallback assistants for reliability
- Use meaningful names for number identification
- Set up proper server URLs for webhook delivery

### Security
- Secure webhook endpoints with authentication
- Use HTTPS for all server URLs
- Rotate API keys regularly
- Monitor for unauthorized usage

---

*Last updated: Based on VAPI documentation scraped on January 2025*
