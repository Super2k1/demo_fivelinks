Model pricing:

$0.001 / 1,000 tokens (example price)

Same task

Same information

Only prompt format changes

📤 Prompt (TOON)
TOON {
  task: extract insurance policy data
  fields: policy_number, client_name, vehicle, premium
  output: structured text
}

🔢 Token count (approx)
Element	Tokens
Words	18
Symbols	6
Structure	6
Total Prompt Tokens	30 tokens

💰 Cost
30 tokens ÷ 1000 × $1 = $3

2️⃣ JSON OBJECT (Machine-Heavy)
📤 Prompt (JSON)
{
  "task": "extract insurance policy data",
  "required_fields": [
    "policy_number",
    "client_name",
    "vehicle_information",
    "premium_amount"
  ],
  "output_format": {
    "type": "structured_text",
    "language": "en"
  }
}

🔢 Token count (approx)
Element	Tokens
Keys & quotes	45
Commas & brackets	22
Repeated field names	30
Words	40
Total Prompt Tokens	137 tokens
💰 Cost
137 tokens ÷ 1000 × $0.001 = $0.000137

3️⃣ Side-by-Side Comparison (Judges LOVE tables)
Format	Tokens	Cost per call
TOON	30	$0.00003
JSON	137	$0.000137
Difference	–78% tokens	–78% cost
4️⃣ Real Impact at Scale

10,000 documents / month

Format	,Monthly Tokens, Monthly Cost
TOON, 300,000 , $0.30
JSON, 1,370,000 , $1.37