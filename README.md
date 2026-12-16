# MemoryGuard Support

Meko-powered customer support prototype with verified shared memory.

## Human problem

Customers can be forced to repeat their history, receive contradictory answers,
or be given advice based on outdated policy. MemoryGuard Support retrieves
relevant prior context from Meko, checks the current policy source, and either
provides cautious next steps or escalates when facts are missing.

## Architecture

- **Meko**: persistent memory and context retrieval through its MCP server.
- **LangGraph**: explicit workflow: retrieve history → verify policy → resolve/escalate.
- **Streamlit**: demo interface.
- **Synthetic data**: fictional customer and policy records only.

## Important safety boundaries

- This prototype never issues refunds or changes customer accounts.
- A prior answer is not treated as proof that a current policy permits an action.
- Missing transaction facts or policy uncertainty cause escalation.
- Meko calls explicitly include the dedicated MemoryGuard datapack ID.
- Never commit `.env`; it contains the private Meko API key.

## Run

Requires Python 3.11 or newer.

Create and activate a virtual environment:

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux**
```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then set `MEKO_API_KEY` to a key created in Meko Settings → API Keys. Keep the key private. The datapack ID is prefilled for the MemoryGuard Support datapack created for this project.

Start the application:

```bash
streamlit run app/main.py
```

## Meko connection details

The app connects to `https://mcp.mekodata.ai/mcp` using the MCP Python SDK. It sends the API key in the `Authorization: Bearer ...` header and includes the required `User-Agent` header. Calls target only the configured `MEKO_DATAPACK_ID`.

The app currently uses Meko context_search to retrieve relevant context, knowledgebase_search to retrieve policy knowledge, and memory_add only when the user explicitly clicks Save this synthetic outcome to Meko. These tool names and argument schemas still need to be validated against the live Meko MCP server.

## Current prototype limitations

- Policy verification is deterministic and intentionally narrow (billing/refund demo).
- No production LLM is required in this first runnable prototype.
- The included JSON files are starter examples; they are not automatically
  imported into Meko. Add the policy document to the dedicated datapack's
  Knowledge section after reviewing it.
- The workflow should be tested against the live Meko account before presenting
  it as a completed integration.

## Test

```bash
pytest
```
