# n8n Core Nodes - Comprehensive Documentation
## Resource for MCP Server Integration

This document provides detailed information about 10 essential n8n nodes including JSON structures, error handling, and best practices.

---

## 1. WEBHOOK NODE

### Description
The Webhook node creates HTTP endpoints that trigger n8n workflows. It's essential for building webhooks, APIs, and receiving external data. Supports both test and production URLs with multiple authentication methods.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "httpMethod": "POST",
      "path": "webhook-path",
      "authentication": "headerAuth",
      "responseMode": "lastNode",
      "responseCode": 200,
      "responseData": "firstEntryJson",
      "options": {
        "allowedOrigins": "*",
        "binaryProperty": "data",
        "ignoreBots": false,
        "ipWhitelist": "",
        "rawBody": true,
        "responseContentType": "application/json"
      }
    },
    "name": "Webhook",
    "type": "n8n-nodes-base.webhook",
    "typeVersion": 2.0,
    "position": [250, 300],
    "webhookId": "unique-id"
  }]
}
```

### Key Parameters
- `httpMethod`: GET, POST, PUT, PATCH, DELETE, HEAD
- `path`: URL path (supports `:param` for route parameters)
- `authentication`: none, basicAuth, headerAuth, jwtAuth
- `responseMode`: onReceived, lastNode, responseNode, streaming
- `responseData`: allEntries, firstEntryJson, firstEntryBinary, noData

### Error Handling
```javascript
// 404 - Path not found
// Solution: Ensure workflow is active for production URL

// 403 - IP whitelist
// Solution: Check IP whitelist configuration or N8N_PROXY_HOPS

// 413 - Payload too large (16MB default)
// Solution: Set N8N_PAYLOAD_SIZE_MAX environment variable

// 524 - Timeout on n8n Cloud (100s limit)
// Solution: Use immediate response mode with polling pattern
```

---

## 2. RESPOND TO WEBHOOK NODE

### Description
Controls custom responses to webhooks. Works with Webhook node when responseMode is "responseNode". Allows precise control over response data, headers, and status codes.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "respondWith": "json",
      "responseBody": "={{ $json }}",
      "options": {
        "responseCode": 200,
        "responseHeaders": {
          "entries": [
            {"name": "Content-Type", "value": "application/json"}
          ]
        }
      }
    },
    "name": "Respond to Webhook",
    "type": "n8n-nodes-base.respondToWebhook",
    "typeVersion": 1.0,
    "position": [450, 300]
  }]
}
```

### Response Types
- `allEntries`: All JSON items
- `binaryFile`: Binary file response
- `firstEntry`: First item JSON
- `json`: Custom JSON object
- `jwtToken`: JWT token response
- `noData`: Empty response
- `redirect`: URL redirect
- `text`: Text/HTML response

### Error Handling
```javascript
// Executes only once with first data item
// Use Aggregate node for multiple items
// HTML responses wrapped in iframe (security)
```

---

## 3. HTTP REQUEST NODE

### Description
Makes HTTP requests to any REST API. Most versatile node for API integration. Supports all HTTP methods, authentication types, and request formats.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "method": "POST",
      "url": "https://api.example.com/endpoint",
      "authentication": "predefinedCredentialType",
      "nodeCredentialType": "slackApi",
      "sendQuery": true,
      "queryParameters": {
        "parameters": [
          {"name": "param1", "value": "value1"}
        ]
      },
      "sendHeaders": true,
      "headerParameters": {
        "parameters": [
          {"name": "Authorization", "value": "Bearer token"}
        ]
      },
      "sendBody": true,
      "bodyParameters": {
        "parameters": [
          {"name": "key", "value": "value"}
        ]
      },
      "options": {
        "batching": {
          "batch": {
            "batchSize": 5,
            "batchInterval": 1000
          }
        },
        "timeout": 10000,
        "redirect": {
          "redirect": {
            "followRedirects": true,
            "maxRedirects": 21
          }
        }
      }
    },
    "name": "HTTP Request",
    "type": "n8n-nodes-base.httpRequest",
    "typeVersion": 4.2,
    "position": [450, 300]
  }]
}
```

### Methods & Body Types
- **Methods**: GET, POST, PUT, PATCH, DELETE, HEAD, OPTIONS
- **Body Types**: JSON, Form-Data, Form-Urlencoded, Raw, Binary

### Error Handling
```javascript
// Connection timeout
// Solution: Increase timeout option

// SSL certificate errors
// Solution: Enable "Ignore SSL Issues" option

// Rate limiting (429)
// Solution: Use batching with intervals

// Authentication failures (401/403)
// Solution: Verify credentials and headers
```

---

## 4. SLACK NODE

### Description
Integrates with Slack for sending messages, managing channels, and more. Supports rich message formatting, file uploads, and user management.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "resource": "message",
      "operation": "post",
      "channel": "#general",
      "text": "Hello from n8n!",
      "otherOptions": {
        "username": "n8n Bot",
        "icon_emoji": ":robot_face:",
        "attachments": []
      }
    },
    "name": "Slack",
    "type": "n8n-nodes-base.slack",
    "typeVersion": 2.1,
    "position": [650, 300],
    "credentials": {
      "slackApi": {
        "id": "1",
        "name": "Slack account"
      }
    }
  }]
}
```

### Resources & Operations
- **Message**: post, update, delete, get, search
- **Channel**: create, archive, close, get, getAll, history, invite, join, kick, leave, member, open, rename
- **Star**: add, delete, getAll
- **File**: getAll, get, upload
- **User**: get, getAll, getPresence

### Error Handling
```javascript
// channel_not_found
// Solution: Verify channel ID or use # prefix for names

// not_in_channel
// Solution: Invite bot to channel first

// message_not_found
// Solution: Verify message timestamp format

// rate_limited
// Solution: Implement retry logic with exponential backoff
```

---

## 5. IF NODE

### Description
Routes workflow execution based on conditions. Essential for conditional logic and branching workflows. Supports multiple conditions with AND/OR operators.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "conditions": {
        "options": {
          "caseSensitive": true,
          "leftValue": "",
          "typeValidation": "strict"
        },
        "conditions": [
          {
            "id": "condition1",
            "leftValue": "={{ $json.status }}",
            "rightValue": "active",
            "operator": {
              "type": "string",
              "operation": "equals"
            }
          }
        ],
        "combinator": "and"
      },
      "options": {}
    },
    "name": "IF",
    "type": "n8n-nodes-base.if",
    "typeVersion": 2.0,
    "position": [450, 300]
  }]
}
```

### Operators
- **String**: equals, notEquals, contains, notContains, startsWith, endsWith, regex, isEmpty, isNotEmpty
- **Number**: equals, notEquals, larger, largerEqual, smaller, smallerEqual
- **Boolean**: true, false, equal, notEqual
- **Date**: equals, notEquals, after, before
- **Array**: contains, notContains, lengthEquals, lengthNotEquals, empty, notEmpty

### Error Handling
```javascript
// Undefined values in comparisons
// Solution: Use isEmpty/isNotEmpty checks

// Type mismatches
// Solution: Enable typeValidation: strict

// Empty branches
// Solution: Connect both true/false outputs
```

---

## 6. MERGE NODE

### Description
Combines data from multiple branches. Essential for joining parallel execution paths and combining datasets. Four merge modes available.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "mode": "combine",
      "combinationMode": "multiplex",
      "options": {
        "clashHandling": {
          "values": {
            "resolveClash": "preferInput1"
          }
        }
      }
    },
    "name": "Merge",
    "type": "n8n-nodes-base.merge",
    "typeVersion": 3.0,
    "position": [650, 300]
  }]
}
```

### Merge Modes
- **append**: Adds input 2 items after input 1
- **combine**: Merges items (multiplex, mergeByFields, mergeByPosition)
- **chooseBranch**: Outputs data from first completed branch
- **wait**: Waits for both inputs before continuing

### Error Handling
```javascript
// Mismatched field names
// Solution: Use Edit Fields node to normalize

// Duplicate keys
// Solution: Configure clashHandling option

// Empty inputs
// Solution: Handle with IF node before merge
```

---

## 7. EDIT FIELDS (SET) NODE

### Description
Manipulates data fields - add, remove, rename. Core node for data transformation. Supports multiple operations in single node.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "mode": "manual",
      "duplicateItem": false,
      "assignments": {
        "assignments": [
          {
            "id": "assign1",
            "name": "newField",
            "value": "={{ $json.oldField }}",
            "type": "string"
          }
        ]
      },
      "includeOtherFields": true,
      "options": {}
    },
    "name": "Edit Fields",
    "type": "n8n-nodes-base.set",
    "typeVersion": 3.3,
    "position": [450, 300]
  }]
}
```

### Field Types
- string, number, boolean, array, object

### Operations
- Add new fields
- Modify existing fields
- Remove fields (set includeOtherFields: false)
- Rename fields
- Convert types

### Error Handling
```javascript
// Field not found
// Solution: Check field existence with IF node

// Type conversion errors
// Solution: Validate data types before conversion

// Overwriting important fields
// Solution: Use duplicateItem: true
```

---

## 8. WAIT NODE

### Description
Pauses workflow execution. Supports time-based delays and webhook-based resumption. Essential for rate limiting and async operations.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "resume": "timeInterval",
      "amount": 5,
      "unit": "seconds",
      "options": {}
    },
    "name": "Wait",
    "type": "n8n-nodes-base.wait",
    "typeVersion": 1.1,
    "position": [450, 300]
  }]
}
```

### Resume Methods
- **timeInterval**: Wait specific duration
- **specificDate**: Wait until date/time
- **webhook**: Resume via webhook call

### Time Units
- seconds, minutes, hours, days, weeks, months

### Error Handling
```javascript
// Workflow timeout
// Solution: Set appropriate execution timeout

// Webhook not received
// Solution: Implement timeout fallback

// Large delays (Cloud limit: 7 days)
// Solution: Chain multiple Wait nodes
```

---

## 9. SCHEDULE TRIGGER NODE

### Description
Triggers workflows on schedule (cron-based). Essential for recurring tasks and batch processing. Supports complex cron expressions.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "rule": {
        "interval": [
          {
            "field": "hours",
            "hoursInterval": 1
          }
        ]
      }
    },
    "name": "Schedule Trigger",
    "type": "n8n-nodes-base.scheduleTrigger",
    "typeVersion": 1.2,
    "position": [250, 300]
  }]
}
```

### Interval Types
- **Seconds**: 1-59
- **Minutes**: 1-59
- **Hours**: 1-23
- **Days**: 1-31
- **Weeks**: Monday-Sunday
- **Months**: January-December
- **Cron Expression**: Full control

### Cron Examples
```
0 9 * * 1-5    - 9 AM weekdays
0 */2 * * *    - Every 2 hours
0 0 1 * *      - First day of month
*/30 * * * *   - Every 30 minutes
```

### Error Handling
```javascript
// Missed executions
// Solution: Enable error workflow

// Overlapping executions
// Solution: Add execution lock with Code node

// Timezone issues
// Solution: Set workflow timezone in settings
```

---

## 10. CODE (FUNCTION) NODE

### Description
Executes custom JavaScript/Python code. Most powerful node for custom logic. Full access to input data and n8n utilities.

### JSON Structure
```json
{
  "nodes": [{
    "parameters": {
      "mode": "runOnceForAllItems",
      "jsCode": "// Process all items\nreturn items.map(item => {\n  return {\n    json: {\n      ...item.json,\n      processed: true\n    }\n  };\n});"
    },
    "name": "Code",
    "type": "n8n-nodes-base.code",
    "typeVersion": 2.0,
    "position": [450, 300]
  }]
}
```

### Execution Modes
- **runOnceForAllItems**: Process all items together (JavaScript only)
- **runOnceForEachItem**: Process items individually

### Available Variables
```javascript
// Input data
$input.all()          // All items
$input.first()        // First item  
$input.last()         // Last item
$input.item           // Current item (runOnceForEachItem)

// Output data from other nodes
$('NodeName').all()
$('NodeName').first()

// Utilities
$json                 // Current item JSON
$binary               // Current item binary
$itemIndex            // Current item index
$now                  // Current datetime
$today                // Today's date
$workflow             // Workflow metadata
$execution            // Execution metadata
```

### Error Handling
```javascript
// Syntax errors
// Solution: Test code in isolation first

// Undefined variables
// Solution: Check data structure with console.log()

// Memory limits
// Solution: Process large datasets in batches

// Timeout errors
// Solution: Optimize code or split into multiple nodes

// Best Practice: Always wrap in try-catch
try {
  // Your code
  return items;
} catch (error) {
  throw new Error(`Processing failed: ${error.message}`);
}
```

---

## COMMON PATTERNS & BEST PRACTICES

### 1. Error Handling Workflow
```json
{
  "nodes": [
    {"type": "trigger"},
    {"type": "n8n-nodes-base.code", "parameters": {
      "jsCode": "try { /* logic */ } catch (e) { throw e; }"
    }},
    {"type": "n8n-nodes-base.errorTrigger"}
  ]
}
```

### 2. Rate Limiting Pattern
```json
{
  "nodes": [
    {"type": "webhook"},
    {"type": "n8n-nodes-base.splitInBatches"},
    {"type": "n8n-nodes-base.httpRequest"},
    {"type": "n8n-nodes-base.wait"}
  ]
}
```

### 3. Conditional Processing
```json
{
  "nodes": [
    {"type": "trigger"},
    {"type": "n8n-nodes-base.if"},
    {"type": "n8n-nodes-base.set", "branch": "true"},
    {"type": "n8n-nodes-base.merge"}
  ]
}
```

### 4. Data Transformation Chain
```json
{
  "nodes": [
    {"type": "httpRequest"},
    {"type": "n8n-nodes-base.set"},
    {"type": "n8n-nodes-base.code"},
    {"type": "n8n-nodes-base.aggregate"}
  ]
}
```

---

## ENVIRONMENT VARIABLES

### Key Configuration
```bash
N8N_PAYLOAD_SIZE_MAX=32              # Webhook payload limit (MB)
N8N_PROXY_HOPS=1                      # Reverse proxy hops
EXECUTIONS_TIMEOUT=300                # Max execution time (seconds)
EXECUTIONS_TIMEOUT_MAX=3600           # Max timeout limit
N8N_DEFAULT_BINARY_DATA_MODE=filesystem  # Binary storage
```

---

## NODE VERSION COMPATIBILITY

All nodes documented here use the latest stable versions:
- Webhook: v2.0
- Respond to Webhook: v1.0
- HTTP Request: v4.2
- Slack: v2.1
- IF: v2.0
- Merge: v3.0
- Edit Fields: v3.3
- Wait: v1.1
- Schedule Trigger: v1.2
- Code: v2.0

---

## ADDITIONAL RESOURCES

- **Official Docs**: https://docs.n8n.io
- **Community Forum**: https://community.n8n.io
- **GitHub**: https://github.com/n8n-io/n8n
- **Templates**: https://n8n.io/workflows

---

*This documentation is designed as a comprehensive resource for MCP server integration with n8n workflows.*
