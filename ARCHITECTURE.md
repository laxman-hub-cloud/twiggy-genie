
# Twiggy Genie - System Architecture

## Architecture Overview

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F --> B[FastAPI Backend]
    B --> A[JWT Authentication]
    A --> G[Genie Agent]
    G <--> L[Groq LLM]
    G <--> C[MCP Client]
    C <--> M[MCP Server]
    E[External MCP Client] <--> M
    M --> S[Safety Guardrails]
    S --> T[Commerce Services]
    T <--> D[(MongoDB Atlas)]
    T --> O[Order Simulator]
```

## Components

### 1. Frontend

React-based interface for registration, login, profile
management, chat and MCP tool execution visualization.

### 2. Authentication

JWT-based authentication and bcrypt password hashing.
User identity is used to isolate carts and orders.

### 3. AI Agent

The agent loads authenticated user preferences and uses
the Groq LLM to interpret natural language requests.

The agent discovers available MCP tools and executes
permitted tools using structured arguments.

### 4. MCP Server

The MCP server exposes food commerce operations through
a Streamable HTTP interface.

External authenticated MCP clients can access the same
commerce capabilities.

### 5. Commerce Services

Responsible for restaurant discovery, menu retrieval,
cart management, order previews and order operations.

### 6. Safety Guardrails

Dietary preferences, allergens, restaurant availability
and confirmation requirements are enforced through
backend checks and agent instructions.

### 7. Database

MongoDB Atlas stores restaurant data, dishes, users,
carts and orders.

### 8. Order Simulator

Simulates the following delivery lifecycle:

PLACED -> ACCEPTED -> PREPARING ->
OUT_FOR_DELIVERY -> DELIVERED

## Order Confirmation Flow

```mermaid
flowchart TD
    A[User Request] --> B[Search Suitable Dishes]
    B --> C[Validate Constraints]
    C --> D[Add to Cart]
    D --> E[Generate Order Preview]
    E --> F{User Confirms?}
    F -->|No| G[Do Not Place Order]
    F -->|Yes| H{Total Above INR 2000?}
    H -->|Yes| I[Request Second Confirmation]
    I --> J{Confirmed Again?}
    J -->|No| G
    J -->|Yes| K[Place Order]
    H -->|No| K
    K --> L[Order Simulator]
```

## Evaluation Pipeline

The evaluation script creates fresh test users,
submits dataset intents through the chat API and
records responses, tool traces, latency and token usage.

## Security

- JWT bearer authentication
- Password hashing
- User-specific cart and order operations
- Restricted agent tool access
- Explicit confirmation controller
- Environment-based secret configuration

## Known Limitations

- In-memory conversation sessions
- Simulated delivery operations
- External LLM availability and rate limits
- Dataset-dependent allergen information
- Task-level evaluation requires additional validation
