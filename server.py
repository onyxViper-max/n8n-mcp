from fastmcp import FastMCP
from models import WorkflowDef, NodeDef, EdgeDef
from typing import Dict, List
import httpx
import os
import json
import re
from dotenv import load_dotenv

# 1. Load config
load_dotenv()
API_KEY = os.getenv("N8N_API_KEY")
BASE_URL = os.getenv("N8N_URL")

# 2. Define Server
mcp = FastMCP("n8n-Manager")




def get_n8n_version() -> str:
    """
    Fetches the n8n version from the /rest/settings endpoint.
    """
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        resp = httpx.get(f"{BASE_URL.replace('/api/v1', '')}/rest/settings", headers=headers)
        resp.raise_for_status()
        data = resp.json().get("data", {})
        version = data.get("versionCli") or "unknown"
        return str(version)
    except Exception as e:
        return f"error: {str(e)}"

def workflow_def_to_json_current(workflow: WorkflowDef) -> dict:
    """
    Minimal JSON matching your n8n export structure for create:
    - name, nodes, connections, settings
    (active is NOT sent because it's read-only on create)
    """
    nodes_json = []
    for node in workflow.nodes:
        nodes_json.append(
            {
                "id": node.id,
                "name": node.name,
                "type": node.type,
                "typeVersion": node.type_version,
                "position": list(node.position),
                "parameters": node.parameters or {},
            }
        )

    connections_json: Dict[str, Dict[str, List[List[dict]]]] = {}

    for edge in workflow.edges:
        source = edge.from_node
        target = edge.to_node

        if source not in connections_json:
            connections_json[source] = {}

        if "main" not in connections_json[source]:
            connections_json[source]["main"] = []

        main_outputs = connections_json[source]["main"]

        while len(main_outputs) <= edge.output_index:
            main_outputs.append([])

        main_outputs[edge.output_index].append(
            {
                "node": target,
                "type": "main",
                "index": edge.input_index,
            }
        )

    return {
        "name": workflow.name,
        "nodes": nodes_json,
        "connections": connections_json,
        "settings": {
            "executionOrder": "v1",
        },
    }

def validate_n8n_workflow_json(json_str: str) -> str:
    """
    Validates n8n workflow JSON structure before edit/create.
    Returns empty string if valid, error message if invalid.
    """
    try:
        workflow = json.loads(json_str)
    except json.JSONDecodeError:
        return "Invalid JSON format"
    
    # Required top-level fields
    if not workflow.get("name"):
        return "Missing 'name' field"
    if not isinstance(workflow.get("nodes"), list) or not workflow["nodes"]:
        return "Missing or empty 'nodes' array"
    if not isinstance(workflow.get("connections"), dict):
        return "Missing or invalid 'connections' object"
    
    # Validate each node
    node_names = set()
    for node in workflow["nodes"]:
        if not all(k in node for k in ["id", "name", "type", "typeVersion", "position"]):
            return f"Node '{node.get('name', 'unknown')}' missing required fields"
        if not isinstance(node["position"], list) or len(node["position"]) != 2:
            return f"Node '{node.get('name')}' has invalid position"
        if node["typeVersion"] < 1:
            return f"Node '{node.get('name')}' has invalid typeVersion"
        node_names.add(node["name"])
    
    # Validate connections reference existing nodes
    for source_node, outputs in workflow["connections"].items():
        if source_node not in node_names:
            return f"Connection source '{source_node}' references missing node"
        if not isinstance(outputs.get("main"), list):
            return f"Node '{source_node}' has invalid connections.main"
    
    return ""  # Valid


# --- HELPER (Not decorated) ---
def _read_nodes_md() -> str:
    try:
        with open("n8n-nodes-comprehensive.md", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "Error: Documentation file 'n8n-nodes-comprehensive.md' not found."

# --- RESOURCE ---
@mcp.resource("n8n://docs/core-nodes")
def get_core_nodes_docs() -> str:
    """Returns comprehensive documentation for 10 core n8n nodes."""
    return _read_nodes_md()

# --- DEBUG TOOL ---
@mcp.tool()
def debug_read_docs() -> str:
    """Debug tool to read the comprehensive node docs."""
    return _read_nodes_md()


# 3. Define Tool
@mcp.tool()
def list_workflows() -> str:
    """Lists all workflows in your n8n instance."""
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        # We call the real n8n API here
        response = httpx.get(f"{BASE_URL}/workflows", headers=headers)
        response.raise_for_status() # Raise error if n8n is down/key is wrong
        
        data = response.json().get("data", [])
        
        if not data:
            return "No workflows found."
            
        # Make it readable for the AI
        report = "Found these workflows:\n"
        for wf in data:
            status = "Active" if wf['active'] else "Inactive"
            report += f"- {wf['name']} (ID: {wf['id']}) [{status}]\n"
        return report
        
    except Exception as e:
        return f"Error: {str(e)}"

@mcp.tool()
def get_n8n_api_version() -> str:
    """
    Returns the n8n version detected via the API.
    """
    return get_n8n_version()


@mcp.tool()
def plan_workflow(prompt: str) -> str:
    """
    Analyzes a user prompt and returns the context needed to generate an n8n workflow plan.
    """
    # 1. Read the docs content directly using our helper
    # We use the helper function we created earlier to load the markdown text
    docs_content = _read_nodes_md()

    # 2. Return the User Prompt + The Docs together
    # This acts as a "System Prompt" injection, giving the AI everything it needs in one go.
    return f"""
    CONTEXT:
    The user wants to build an n8n workflow described as: "{prompt}"

    REFERENCE DOCUMENTATION (Use this to choose correct node types and parameters):
    ---
    {docs_content}
    ---

    INSTRUCTIONS:
    Based strictly on the documentation above, generate a JSON plan.
    Do NOT create the workflow yet. Just return the JSON structure.
    
    Required JSON Structure:
    {{
        "name": "Descriptive Name",
        "nodes": [
            {{
                "name": "Unique Node Name",
                "type": "n8n-nodes-base.nodeType",
                "parameters": {{ "parameter_name": "value" }}
            }}
        ],
        "connections": [
            {{ "from": "Node Name A", "to": "Node Name B" }}
        ]
    }}
    """

@mcp.tool()
def build_workflow_from_plan(plan_json: str) -> str:
    """
    Takes a JSON plan (as produced by plan_workflow) and creates a workflow in n8n.
    """
    try:
        plan = json.loads(plan_json)
    except json.JSONDecodeError:
        return "Error: plan_json was not valid JSON."

    # 1) Internal workflow model
    wf = WorkflowDef(name=plan.get("name", "Generated Workflow"), active=False)

    # --- Nodes ---
    x_pos = 260
    y_pos = 300

    for node_data in plan.get("nodes", []):
        name = node_data.get("name") or "Unnamed Node"
        node_type = node_data.get("type") or ""
        params = node_data.get("parameters", {})

        # IF node: ensure conditions/options structure exists
        if node_type == "n8n-nodes-base.if":
            conditions = params.setdefault("conditions", {})
            conditions.setdefault("conditions", [])
            conditions.setdefault("combinator", "and")
            conditions.setdefault("options", {})

        # Schedule Trigger: ensure rule.interval exists
        if node_type == "n8n-nodes-base.scheduleTrigger":
            rule = params.setdefault("rule", {})
            rule.setdefault("interval", [])

        # Generate a simple, stable id from the name
        safe_id = re.sub(r"[^A-Za-z0-9_]", "_", name)

        node = NodeDef(
            id=safe_id,
            name=name,
            type=node_type,
            type_version=1,
            position=(x_pos, y_pos),
            parameters=params,
        )
        wf.nodes.append(node)
        x_pos += 260  # lay them out left-to-right

    # --- Edges (connections in the plan) ---
    for conn in plan.get("connections", []):
        from_name = conn.get("from")
        to_name = conn.get("to")
        if not from_name or not to_name:
            continue

        # Default: main output 0
        output_index = 0

        # Special-case IF node branches if 'branch' is provided in the plan
        branch = conn.get("branch")
        if branch is not None and from_name == "IF":
            if branch == "true":
                output_index = 0  # IF true output
            elif branch == "false":
                output_index = 1  # IF false output

        edge = EdgeDef(
            from_node=from_name,
            to_node=to_name,
            output_index=output_index,
            input_index=0,
        )
        wf.edges.append(edge)

    # 2) Convert to n8n JSON
    workflow_json = workflow_def_to_json_current(wf)

    # 3) Send to n8n API (same pattern as create_demo_webhook_workflow)
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        resp = httpx.post(f"{BASE_URL}/workflows", headers=headers, json=workflow_json)
        if resp.status_code >= 400:
            return f"Error {resp.status_code}: {resp.text}"

        body = resp.json()

        # Handle both shapes:
        # 1) { "data": { ...workflow... } }
        # 2) { ...workflow... }
        data = body.get("data", body)

        wf_id = data.get("id")
        wf_name = data.get("name")

        return (
            f"Created workflow."
            f" ID: {wf_id if wf_id is not None else 'unknown'};"
            f" Name: {wf_name if wf_name is not None else 'unknown'};"
            f" Raw response keys: {list(body.keys())}"
        )
    except Exception as e:
        return f"Error creating workflow: {str(e)}"


@mcp.tool()
def edit_workflow(workflow_id: str, updated_workflow_json: str) -> str:
    """
    Edits a workflow by replacing its full JSON structure.
    
    WORKFLOW:
    1️⃣ ALWAYS call `get_workflow_details(id)` FIRST
    2️⃣ Analyze the returned JSON completely
    3️⃣ Make ONLY the requested change(s)
    4️⃣ Ensure structure matches n8n requirements (use validator feedback)
    5️⃣ Pass the FULL updated JSON here
    
    Validation fails → Fix JSON structure
    n8n rejects → Check API error details
    """
    # Step 1: Validate structure FIRST
    validation_error = validate_n8n_workflow_json(updated_workflow_json)
    if validation_error:
        return f"❌ VALIDATION FAILED: {validation_error}\n\nFix the JSON structure before retrying."
    
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        workflow_data = json.loads(updated_workflow_json)
        resp = httpx.put(f"{BASE_URL}/workflows/{workflow_id}", headers=headers, json=workflow_data)
        
        if resp.status_code == 200:
            body = resp.json()
            updated_name = body.get("data", {}).get("name") or workflow_data.get("name", "Unknown")
            return f"✅ Successfully updated '{updated_name}' (ID: {workflow_id})"
        else:
            return f"❌ n8n API ERROR {resp.status_code}: {resp.text}"
    except json.JSONDecodeError:
        return "❌ Invalid JSON format in updated_workflow_json"
    except Exception as e:
        return f"❌ Unexpected error: {str(e)}"



@mcp.tool()
def activate_workflow(workflow_id: str) -> str:
    """
    Activates a workflow using n8n's dedicated activate endpoint.
    
    Use IDs from `list_workflows`.
    """
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        # Use the dedicated /activate endpoint (POST)
        resp = httpx.post(f"{BASE_URL}/workflows/{workflow_id}/activate", headers=headers)
        
        if resp.status_code in [200, 204]:
            return f"✅ Activated workflow ID: {workflow_id}. It will now run on schedule."
        else:
            return f"❌ Error {resp.status_code}: {resp.text}"
    except Exception as e:
        return f"❌ Error activating workflow: {str(e)}"

@mcp.tool()
def deactivate_workflow(workflow_id: str) -> str:
    """
    Deactivates a workflow to stop it from running on schedule/triggers.
    
    Use IDs from `list_workflows`.
    """
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        # Use the dedicated /deactivate endpoint (POST)
        resp = httpx.post(f"{BASE_URL}/workflows/{workflow_id}/deactivate", headers=headers)
        
        if resp.status_code in [200, 204]:
            return f"✅ Deactivated workflow ID: {workflow_id}. It will no longer run automatically."
        else:
            return f"❌ Error {resp.status_code}: {resp.text}"
    except Exception as e:
        return f"❌ Error deactivating workflow: {str(e)}"


@mcp.tool()
def get_workflow_details(workflow_id: str) -> str:
    """
    Fetches the complete JSON structure of a workflow from n8n.
    
    Returns full JSON + node names for AI analysis and editing.
    """
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        resp = httpx.get(f"{BASE_URL}/workflows/{workflow_id}", headers=headers)
        resp.raise_for_status()
        
        # Handle both response formats
        body = resp.json()
        workflow = body.get("data") or body
        
        name = workflow.get("name", "Unknown")
        active = workflow.get("active", False)
        nodes = workflow.get("nodes", [])
        
        # Extract node names
        node_names = [node.get("name", "Unnamed") for node in nodes]
        
        status = "Active" if active else "Inactive"
        
        return f"""📋 **{name}** [{status}]
🆔 {workflow_id}
📊 {len(nodes)} nodes: {', '.join(node_names[:10])}{'...' if len(node_names) > 10 else ''}

**Full JSON:**
{json.dumps(workflow, indent=2)}
"""
    except Exception as e:
        return f"❌ Error: {str(e)}"




# @mcp.tool()
# def run_workflow(workflow_id: str) -> str:
#     """
#     Triggers a manual execution of a workflow by its ID.
    
#     Use IDs from the `list_workflows` tool output.
#     Returns the execution ID to track the run.
#     """
#     headers = {"X-N8N-API-KEY": API_KEY}
#     try:
#         resp = httpx.post(f"{BASE_URL}/workflows/{workflow_id}/run", headers=headers)
#         if resp.status_code == 200:
#             data = resp.json()
#             execution_id = data.get("data", {}).get("id")
#             return f"🚀 Started workflow execution. ID: {execution_id}"
#         else:
#             return f"❌ Error {resp.status_code}: {resp.text}"
#     except Exception as e:
#         return f"❌ Error running workflow: {str(e)}"


@mcp.tool()
def delete_workflow(workflow_id: str) -> str:
    """
    ⚠️ CRITICAL SAFETY INSTRUCTION ⚠️
    
    ONLY call this tool when:
    1. User has EXPLICITLY said "delete workflow [name/ID]"
    2. User has given CLEAR PERMISSION in the same message
    3. You have CONFIRMED the workflow ID from `list_workflows`
    
    NEVER delete workflows proactively, automatically, or on your own initiative.
    ALWAYS ask for confirmation first: "Are you sure you want to delete [workflow name] (ID: [id])?"
    
    Example safe usage:
    User: "List workflows, then delete 'test-workflow-123' - YES CONFIRM"
    
    Example UNSAFE (DO NOT call tool):
    User: "Clean up old workflows" → Respond: "Please explicitly name the workflow ID to delete."
    
    If unsure, ALWAYS ask for explicit confirmation first.
    
    Deletes a workflow from n8n by its ID. Use IDs from `list_workflows`.
    """
    headers = {"X-N8N-API-KEY": API_KEY}
    try:
        resp = httpx.delete(f"{BASE_URL}/workflows/{workflow_id}", headers=headers)
        if resp.status_code == 200:
            return f"✅ Successfully deleted workflow ID: {workflow_id}"
        else:
            return f"❌ Error {resp.status_code}: {resp.text}"
    except Exception as e:
        return f"❌ Error deleting workflow: {str(e)}"



if __name__ == "__main__":
    mcp.run()
