# MemoryGuard Support

Customer-support continuity prototype with policy checks, safe human escalation, and a verified live Meko MCP integration test.

## Human problem

Customers can be forced to repeat their history, receive contradictory answers, or be given advice based on outdated policy. MemoryGuard Support demonstrates how prior context can help a support review while keeping current policy and verified evidence authoritative.

The prototype retrieves relevant customer history, checks policy safeguards, identifies missing evidence, and recommends a cautious response or human review. It does not decide whether a real customer is entitled to a refund.

## Demo workflow

The Streamlit app provides two clearly labeled modes:

- **Local demo — synthetic data:** runs with the fictional customer records, support history, and policy included in this repository. It works without Meko credentials and is the recommended mode for a reliable walkthrough.
- **Live Meko — requires valid credentials:** the app includes an MCP client and a LangGraph workflow intended to retrieve customer context and policy knowledge from the configured Meko datapack. The live integration test described below verifies MCP authentication and initialization, test-conversation creation, knowledge-base retrieval, synthetic memory writing, and retrieval of that same memory. This confirms those tested MCP operations; it does not by itself verify every live app workflow or customer scenario.

Select one of six fictional customer scenarios, review or edit the customer's message, and run the workflow. The result displays the workflow decision, policy-source checks, recommended response, missing evidence, customer history, and policy details.

## Architecture

- **Streamlit:** interactive interface with local synthetic and optional live Meko modes.
- **Local workflow:** deterministic Python policy checks and scenario-specific response logic using repository fixtures.
- **LangGraph:** orchestrates the intended live retrieval workflow: retrieve history → retrieve policy → verify policy safeguards → resolve or escalate.
- **Meko MCP client:** optional integration for persistent context and knowledge retrieval.
- **Synthetic data:** fictional customer and support records only.

## Live Meko integration test

The GitHub Actions workflow **Meko Live Connection Test** successfully completed the following checks against the dedicated MemoryGuard Support datapack:

1. Connected to the Meko MCP server; authentication and MCP initialization passed.
2. Created a clearly labeled integration-test conversation.
3. Retrieved indexed policy content from the datapack Knowledge Base, including duplicate-charge review requirements and required evidence.
4. Wrote a clearly labeled synthetic integration-test memory using `memory_add`.
5. Retrieved that exact test memory using `memory_search`.
6. Confirmed that the tested operations used the dedicated MemoryGuard datapack.

The test memory is explicitly marked as synthetic integration-test data, not a customer fact, support policy, refund decision, or production record.

**What this verifies:** live MCP connectivity, authentication, conversation creation, Knowledge Base retrieval, memory writing, and memory recall for the tested workflow.

**What it does not verify:** every Streamlit/LangGraph live workflow, all six customer scenarios, access to authoritative customer or payment systems, or the ability to make real billing decisions.

## Important safety boundaries

- This prototype never issues refunds or changes customer accounts.
- A prior answer, stored promise, or customer statement is not proof that a current policy permits an action.
- Missing transaction facts or policy uncertainty cause human escalation.
- A passing policy-source check does not establish refund eligibility or verify payment facts.
- The demo policy is fictional and must not be used for real customer decisions.
- Do not enter real customer personal information, payment-card information, passwords, or authentication codes.
- Meko calls explicitly include the configured MemoryGuard Support datapack ID. This is an application-level selection, not a guarantee that the API key is technically restricted to one datapack.
- Never commit `.env`; it contains the private Meko API key.

## Run locally

Requires Python 3.11 or newer.

Create and activate a virtual environment:

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
```

**macOS/Linux**
```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the application:

```bash
python -m streamlit run app/main.py
```

Choose **Local demo — synthetic data** in the sidebar. This mode does not require Meko credentials.

## Configure live Meko mode

Create a local `.env` file based on `.env.example` and set:

```dotenv
MEKO_API_KEY=your_private_key
MEKO_DATAPACK_ID=your_memoryguard_datapack_id
MEKO_MCP_URL=https://mcp.mekodata.ai/mcp
```

Keep the API key private. Do not paste it into chat, commit it, or include it in screenshots. Use the dedicated MemoryGuard Support datapack ID.

The app sends the API key in the `Authorization: Bearer ...` header and includes a `User-Agent` header. The current application implementation expects the Meko tools `context_search`, `knowledgebase_search`, and `memory_add`. The separate live integration test also exercised `memory_search`. Tool availability and argument schemas can change; the successful test establishes the operations and schemas used by that test run.

The app only saves a synthetic outcome when a user explicitly selects the save action in Live Meko mode.

## Policy document

The demo policy is maintained at `data/customer_support_policies.md`. Upload the current version to the dedicated MemoryGuard Support datapack's Knowledge Base and confirm that it has been indexed before testing live retrieval.

## Tests

Run the automated test suite from the repository root:

```bash
python -m pytest -v
```

The suite covers policy safeguards, synthetic history data, escalation behavior, and scenario-specific evidence checklists. GitHub Actions also runs the tests on pushes and pull requests. The live Meko integration test is a separate check from the local automated test suite.

## Current limitations

- Policy verification is deterministic and intentionally narrow (billing/refund demo).
- Local demo mode uses repository fixtures and deterministic Python logic; it does not demonstrate live Meko retrieval or execute the LangGraph retrieval workflow.
- The live Meko integration test verifies only the MCP operations listed above; it does not establish that every live application path or customer scenario has been validated.
- The included JSON files are synthetic starter records and are not automatically imported into Meko.
- The prototype has no access to real customer accounts, order systems, payment processors, or refund tools.
- This is a prototype, not a production customer-support system.
