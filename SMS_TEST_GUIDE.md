# 📱 SMS Testing Guide - AI Reasoning & Context

## 🚀 **Deployment Status**
✅ **Code deployed to Railway** - AI reasoning fixes are live!

## 📋 **Test Messages to Try**

### **1. Emergency Test** 
```
Help! My basement is flooding and there's water everywhere!
```
**Expected AI Analysis:**
- Intent: `emergency`
- Emergency Level: `urgent` or `life_threatening`  
- Sentiment: `negative`
- Context: Should add "Has contacted for emergency services"

### **2. Service Request Test**
```
My water heater is making strange noises and not heating properly
```
**Expected AI Analysis:**
- Intent: `service_inquiry`
- Emergency Level: `routine` or `high_priority`
- Entities: Should detect "water heater"
- Context: Should add service request fact

### **3. Appointment Test**
```
I need to schedule a plumbing repair for next week
```
**Expected AI Analysis:**
- Intent: `appointment_booking`
- Emergency Level: `routine`
- Entities: Should detect time reference
- Context: Should add appointment request fact

### **4. Contact Info Test**
```
I moved recently and need to update my address to 123 Main St
```
**Expected AI Analysis:**
- Intent: `contact_info_update`
- Entities: Should detect address "123 Main St"
- Context: Should add contact update fact

### **5. Pricing Test**
```
How much do you charge for drain cleaning?
```
**Expected AI Analysis:**
- Intent: `pricing_inquiry`
- Entities: Should detect "drain cleaning" service
- Context: Should add pricing inquiry fact

## 🔍 **What to Monitor in Railway Logs**

### ✅ **Success Indicators:**
```
INFO:src.core.ai_reasoning:Message analysis complete: [AI summary]
INFO:src.core.unified_context:AI-enhanced context update completed
INFO:src.core.state_persistence:Saved conversation state
```

### ❌ **Error Patterns to Watch:**
```
ERROR:src.core.unified_context:AI context update failed: JSON
ERROR:src.core.state_persistence:Failed to save messages
ERROR:*:ModuleNotFoundError
```

## 📊 **Testing Workflow**

### **Step 1: Send Test SMS**
1. Send one of the test messages above to your VAPI number
2. Wait for AI agent response (should be quick)

### **Step 2: Check Railway Logs**
1. Open Railway dashboard
2. Go to your voice-agent-platform deployment
3. Click "Logs" tab
4. Look for recent entries (last 1-2 minutes)

### **Step 3: Verify AI Processing**
Look for these log entries in sequence:
```
1. Webhook received: "Received VAPI webhook"
2. AI analysis: "Message analysis complete: [summary]"
3. Context update: "AI-enhanced context update completed"
4. State save: "Saved conversation state"
```

### **Step 4: Test Multiple Messages**
Send 2-3 different types of messages to see:
- Context building across messages
- Different intent classifications
- Emergency vs routine handling

## 🎯 **Expected Behavior**

### **First Message:**
- Creates new customer context
- AI analyzes intent, sentiment, entities
- Saves context with initial facts

### **Subsequent Messages:**
- Loads existing context
- AI enhances context with new insights
- Updates interaction count
- Builds customer profile intelligently

## 🔧 **Troubleshooting**

### **If No Logs Appear:**
- Check VAPI webhook configuration
- Verify phone number is connected to correct assistant
- Check Railway deployment status

### **If AI Errors:**
- Check OpenAI API key is working
- Verify environment variables in Railway
- Look for specific error messages in logs

### **If Context Errors:**
- Check Supabase connection
- Verify database credentials in Railway
- Look for database operation errors

## 📈 **Success Metrics**

Your system is working correctly if you see:
- ✅ AI analysis completes in < 3 seconds
- ✅ Context updates successfully
- ✅ No JSON parsing errors
- ✅ Customer facts accumulate over messages
- ✅ Intent classification is accurate

## 🚀 **Next Steps After Testing**

Once SMS tests pass:
1. Test voice calls
2. Test multi-channel context (SMS + Voice)
3. Check context persistence over time
4. Monitor performance under load

---
**Ready to test?** Send your first message and let's see that AI reasoning in action! 🤖