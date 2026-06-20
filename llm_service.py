import json
from langchain_ollama import ChatOllama

# Connect to the local Mistral model through Ollama
llm = ChatOllama(
    model="mistral:latest",  # Make sure you have the correct model name
    temperature=0.1,         # Ensures deterministic output, not too creative
    base_url="http://localhost:11434"  # Adjust the URL if needed
)


def analyze_delivery_with_mistral(data: dict) -> dict:
    """
    Sends shipment + box condition data to Mistral
    and expects structured JSON response.
    """

    prompt = f"""
You are an AI responsible for analyzing shipment risk and validation.

Here are the details for the shipment. Please analyze the information and provide the following output:

1. Flag potential issues (risk flags) such as damage or condition mismatches.
2. Summarize the validation of the shipment based on the given data.

### DELIVERY NOTE DATA:
- Shipment ID: {data["shipment_id"]}
- Consignment No: {data["consignment_no"]}
- Company: {data["company_name"]}
- SKU: {data["sku"]}
- Item Description: {data["item_description"]}
- Declared Condition: {data["declared_condition"]}

### BOX PHYSICAL DETAILS:
- Dimensions: {data["box_dimensions"]}
- Damage Location: {data["damage_location"]}
- Description: {data["box_description"]}

### USER MESSAGE:
{data["user_message"]}

Please return your output in the following strict JSON format:
{{
  "risk_flags": ["FLAG_1", "FLAG_2"],
  "validation_summary": "A short explanation of the analysis results"
}}
"""

    try:
        # Send prompt to Mistral model using Ollama
        response = llm.invoke(prompt)
        text = response.content
    except Exception as e:
        return {
            "risk_flags": None,
            "validation_summary": f"Error with model: {e}"
        }

    try:
        # Attempt to parse the response into structured JSON
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # If Mistral's response is not valid JSON, return it as raw text
        parsed = {
            "risk_flags": None,
            "validation_summary": text
        }

    return parsed


    import json
from langchain_ollama import ChatOllama

llm = ChatOllama(
    model="mistral:latest",
    temperature=0.1,
    base_url="http://localhost:11434"
)

def generate_final_explanation(all_validations: dict) -> dict:
    """
    Takes outputs of delivery, photo, and voice validation APIs
    and generates a final explainable decision.
    """

    prompt = f"""
You are an AI logistics claims investigator.

Analyze the following validation results from three independent checks:

1. Delivery Validation (shipment vs delivery data)
2. Photo Evidence Validation
3. Voice Identity Validation

Your job:

- Assess overall risk level: LOW, MEDIUM, or HIGH
- Identify major inconsistencies
- Produce a clear explanation for investigators
- Suggest recommended action

Return ONLY valid JSON in this format:

{{
  "risk_level": "LOW | MEDIUM | HIGH",
  "flags": [string],
  "final_summary": string,
  "recommended_action": string
}}

Validation Results:

{json.dumps(all_validations, indent=2)}
"""

    try:
        response = llm.invoke(prompt)
        text = response.content.strip()
    except Exception as e:
        return {
            "risk_level": None,
            "flags": [],
            "final_summary": f"LLM error: {str(e)}",
            "recommended_action": None
        }

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = {
            "risk_level": None,
            "flags": [],
            "final_summary": text,
            "recommended_action": None
        }

    return parsed



from langchain_ollama import ChatOllama

llm = ChatOllama(
    model="mistral:latest",
    temperature=0.1,
    base_url="http://localhost:11434"
)

# #def generate_final_explanation(all_validations: dict) -> dict:

#     """
#     Takes outputs of delivery, photo, and voice validation APIs
#     and generates a final explainable decision.
#     """

#     prompt = f"""


#         You are a logistics claims decision engine.

#     Your job is to evaluate validation results and determine which business rules are MET.

#     ### BUSINESS RULES

#     R201 — Pay partial payment
#     Condition: No anomalies detected

#     R202 — Request correct document
#     Condition: Incorrect documents or shipment quoted

#     R203 — Seek clarification from customer
#     Condition: Missing information

#     R204 — Request additional document from customer
#     Condition: Data mismatch such as:
#     - EXIF metadata mismatch
#     - Voice inconsistency
#     - Photo reuse suspicion
#     - Match to prior claim
#     - Time misalignment

#     R205 — Escalate to Tier 2 Support
#     Condition: High risk detected

#     ---

#     ### INPUT VALIDATION RESULTS

#     Delivery Validation:
#     {all_results.get("delivery_validation")}

#     Photo Evidence Validation:
#     {all_results.get("photo_validation")}

#     Voice Validation:
#     {all_results.get("voice_validation")}

#     ---

#     ### YOUR TASK

#     1. Determine anomalies from validation results
#     2. Evaluate each rule R201–R205
#     3. Mark rule status as MET or NOT_MET
#     4. Provide reason for each rule
#     5. Determine final outcome:
#     - Pay partial
#     - Request documents
#     - Seek clarification
#     - Escalate to Tier 2

#     ---

#     ### OUTPUT FORMAT (STRICT JSON ONLY)

#     Return ONLY valid JSON:

#     {{
#     "rules_evaluation": [
#         {{
#         "rule_id": "R201",
#         "status": "MET | NOT_MET",
#         "reason": "..."
#         }}
#     ],
#     "final_outcome": "string",
#     "risk_level": "LOW | MEDIUM | HIGH",
#     "rationale": ["..."]
#     }}

#     Do NOT include markdown.
#     Do NOT repeat.
#     Do NOT add extra text.


#     {json.dumps(all_validations, indent=2)}
#     """

#     try:
#         response = llm.invoke(prompt)
#         text = response.content.strip()
#     except Exception as e:
#         return {
#             "risk_level": None,
#             "flags": [],
#             "final_summary": f"LLM error: {str(e)}",
#             "recommended_action": None
#         }

#     try:
#         parsed = json.loads(text)
#     except json.JSONDecodeError:
#         parsed = {
#             "risk_level": None,
#             "flags": [],
#             "final_summary": text,
#             "recommended_action": None
#         }

#     return parsed



import json
# from langchain_ollama import ChatOllama

# llm = ChatOllama(
#     model="mistral:latest",
#     temperature=0.1,
#     base_url="http://localhost:11434"
# )

# def generate_final_explanation(all_results: dict) -> dict:
#     """
#     Decision engine:
#     Evaluates business rules based on outputs of previous APIs
#     """

#     prompt = f"""
# You are a logistics claim decision engine.

# Evaluate the claim using the following business rules:

# R201 — Pay partial payment  
# Condition: No anomalies

# R202 — Request correct document  
# Condition: Incorrect documents / shipment quoted

# R203 — Seek clarification from customer  
# Condition: Missing information

# R204 — Request additional document from customer  
# Condition: Data mismatch such as:
# - EXIF mismatch
# - Voice inconsistency
# - Photo reuse
# - Match to prior claim
# - Time misalignment

# R205 — Escalate to Tier 2 Support  
# Condition: High risk detected

# ---

# Analyze the validation outputs and determine which rules are MET or NOT_MET.

# Return ONLY valid JSON:

# {{
#   "rules_evaluation": [
#     {{
#       "rule_id": "R201",
#       "status": "MET | NOT_MET",
#       "reason": "short explanation"
#     }}
#   ],
#   "final_outcome": "Pay Partial | Request Documents | Seek Clarification | Escalate",
#   "risk_level": "LOW | MEDIUM | HIGH",
#   "rationale": ["bullet reasons"]
# }}

# ---

# Validation Results:

# Delivery Validation:
# {json.dumps(all_results.get("delivery_validation"), indent=2)}

# Photo Validation:
# {json.dumps(all_results.get("photo_validation"), indent=2)}

# Voice Validation:
# {json.dumps(all_results.get("voice_validation"), indent=2)}

# """

#     try:
#         response = llm.invoke(prompt)
#         text = response.content.strip()
#     except Exception as e:
#         return {"error": str(e)}

#     try:
#         parsed = json.loads(text)
#     except json.JSONDecodeError:
#         parsed = {"raw_output": text}

#     return parsed


import json
from langchain_ollama import ChatOllama

# Initialize model
llm = ChatOllama(
    model="mistral:latest",
    temperature=0.0,   # 🔥 deterministic output
    base_url="http://localhost:11434"
)

def generate_final_explanation(all_results: dict) -> dict:
    """
    Final decision engine:
    Applies business rules on outputs of delivery, photo, and voice validation.
    """

    prompt = f"""
You are a deterministic logistics claim decision engine.

You MUST strictly follow the rules. Do NOT assume anything.

---------------- RULES ----------------

R201 → MET only if NO anomalies at all

R202 → MET only if incorrect document or shipment mismatch (NOT for photo issues)

R203 → MET only if missing information (fields missing)

R204 → MET if ANY of:
- condition mismatch
- shortage
- EXIF/time inconsistency
- voice mismatch

R205 → MET if MULTIPLE anomalies OR high risk detected

---------------- INSTRUCTIONS ----------------

- Evaluate ALL rules R201–R205
- DO NOT invent reasons
- ONLY use given data
- DO NOT assume anything not present in input
- DO NOT say "photo reuse" unless explicitly given
- Be strict and logical

---------------- OUTPUT RULES ----------------

- RETURN ONLY JSON
- DO NOT include markdown (no ``` )
- DO NOT repeat content
- DO NOT add explanation outside JSON
- Output must be valid json.loads()

---------------- OUTPUT FORMAT ----------------

{{
  "rules_evaluation": [
    {{
      "rule_id": "R201",
      "status": "MET | NOT_MET",
      "reason": "short explanation"
    }}
  ],
  "final_outcome": "Pay Partial | Request Documents | Seek Clarification | Escalate",
  "risk_level": "LOW | MEDIUM | HIGH",
  "rationale": ["short bullet points"]
}}

---------------- INPUT ----------------

{json.dumps(all_results, indent=2)}

Return ONLY JSON.
"""

    try:
        response = llm.invoke(prompt)
        text = response.content.strip()

        # 🔥 CLEAN markdown if model still adds it
        text = text.replace("```json", "").replace("```", "").strip()

        # 🔥 Extract only JSON part
        start = text.find("{")
        end = text.rfind("}") + 1
        clean_json = text[start:end]

        parsed = json.loads(clean_json)
        return parsed

    except Exception as e:
        return {
            "error": "Failed to parse LLM output",
            "details": str(e),
            "raw_output": text if 'text' in locals() else None
        }