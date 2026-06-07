# Automated Outbound Pipeline

A fully automated, end-to-end B2B outbound pipeline via a command-line interface (CLI). The core objective of this tool is to take a single seed domain (e.g., `stripe.com`) and automatically generate hyper-personalized outreach emails to decision-makers at competitor companies, without any human handoffs.

## ⚙️ How it Works (The Flow)

The pipeline is architected into four distinct, modular stages that are executed sequentially:

1. **Stage 1: Lookalike Discovery (`TheCompaniesAPI`)**
   Takes the seed domain (e.g., `stripe.com`) and hits TheCompaniesAPI to dynamically pull a list of real, lookalike competitor domains.
   
2. **Stage 2: Prospecting (`Prospeo`)**
   Takes the newly discovered competitor domains and passes them into Prospeo's search endpoint. A strict Python heuristic filters the employee list to extract only senior decision-makers (C-Level, VP, Director, Head).

3. **Stage 3: Email Resolution (`Prospeo`)**
   Takes the `person_id` of the executives found in Stage 2 and feeds them into Prospeo's enrich endpoint to resolve their verified B2B work emails. The system is designed to be resilient, seamlessly catching and skipping any contacts that return a `400 NO_MATCH` or `429 Rate Limit` without crashing.

4. **Stage 4: Outreach (`Brevo`)**
   The resolved contacts are passed into a dynamic templating engine that injects their exact `first_name`, `company_name`, and `title` into an outreach email. Before sending, the CLI hits a **Safety Checkpoint** requiring manual `[y/N]` confirmation before dispatching the payload securely via the Brevo SMTP API.

## 🚀 Setup Instructions

**1. Create a Python Virtual Environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

**2. Install Dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure Environment Variables**
Create a `.env` file in the root directory and add your API keys:
```env
THECOMPANIESAPI_KEY=your_key_here
PROSPEO_API_KEY=your_key_here
BREVO_API_KEY=your_key_here
SENDER_EMAIL=your_email@domain.com
SENDER_NAME=Your Name
```

## 🛠️ Usage

To run the live pipeline hitting the real APIs:
```bash
python main.py stripe.com
```

**Testing Flags:**
You can test the pipeline without burning through API credits using the `--mock` flag, which bypasses network requests and uses deterministic local data to test the routing logic:
```bash
python main.py stripe.com --mock
```

To run the real API integrations but stop before actually sending the emails via Brevo, use:
```bash
python main.py stripe.com --dry-run
```
