
# Twiggy Genie

An AI-powered food ordering assistant using Model Context Protocol (MCP).

## Project Overview

Twiggy Genie allows users to discover restaurants, explore menus,
manage carts, preview orders and track deliveries using natural
language conversations.

The system integrates an LLM with MCP tools and backend safety
guardrails to support personalized food ordering.

## Features

- User registration and JWT authentication
- Personalized dietary preferences and allergy restrictions
- Restaurant and dish discovery
- Budget and delivery ETA filtering
- Shopping cart management
- Order preview and explicit confirmation
- Double confirmation for orders above INR 2000
- Simulated order placement and tracking
- MCP tool execution traces
- Automated evaluation with 40 sample intents
- LLM token usage and latency tracking

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Axios |
| Backend | Python, FastAPI |
| Database | MongoDB Atlas |
| AI Model | GPT-OSS-120B via Groq |
| Tool Protocol | MCP |
| Authentication | JWT, bcrypt |
| Evaluation | Python, HTTPX |

## Dataset

- 120 restaurants
- 3000 dishes
- 40 sample evaluation intents

## MCP Tools

- search_restaurants
- get_menu
- add_to_cart
- view_cart
- preview_order
- place_order
- track_order
- cancel_order

Order placement through the conversational agent is controlled
by an explicit confirmation mechanism.

## Local Installation

Clone the repository:

```bash
git clone https://github.com/laxman-hub-cloud/twiggy-genie.git
cd twiggy-genie
```

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a `.env` file using `.env.example` as a reference.
Configure MongoDB, JWT and Groq credentials.

Start the backend:

```bash
uvicorn main:app --reload
```

Backend: http://127.0.0.1:8000

Swagger documentation: http://127.0.0.1:8000/docs

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

Configure VITE_API_URL to point to the backend.

## Example Prompts

- Find vegetarian food under 300 rupees.
- Suggest a light Jain lunch.
- Show my cart.
- Order something spicy without peanuts.
- Track my order.

## Automated Evaluation

From the project root, with the backend running:

```bash
python evals/evaluate.py --limit 40
```

The evaluation records:

- API execution success and errors
- Agent responses
- MCP tool execution
- Response latency
- LLM token consumption

Task-level validation and final evaluation metrics are reported
separately when available.

## Safety Guardrails

- Dietary and allergen restrictions
- Authenticated user-specific operations
- Explicit order confirmation
- Additional confirmation for high-value orders
- Closed restaurant restrictions
- Prompt injection resistance measures

## Limitations

- Orders and deliveries are simulated.
- LLM responses may occasionally be incorrect.
- External API rate limits can affect availability.
- Conversation sessions are stored in memory.
- Allergy information depends on dataset accuracy.
- Automated execution success does not guarantee task success.

## Author

Etyala Laxman

GitHub: https://github.com/laxman-hub-cloud
