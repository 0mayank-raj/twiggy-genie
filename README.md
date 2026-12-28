# Twiggy Genie

### AI-Powered Food Ordering Assistant Using LangGraph and Model Context Protocol (MCP)

Twiggy Genie is an AI-powered food ordering application that allows users to discover restaurants, explore menus, manage their carts, and place orders through natural language conversations.

It combines a conversational AI agent with a FastAPI backend, MCP tools, and a React frontend to provide an end-to-end food ordering experience.

The application supports user authentication, personalized food preferences, dietary filtering, allergen awareness, budget-based recommendations, and order management.

## 🚀 Live Demo

**Live Application:** https://twiggy-genie-frontend-qsm9.onrender.com

**Backend API:** https://twiggy-genie-backend-vn0h.onrender.com

**MCP Server:** https://twiggy-genie-mcp-bo29.onrender.com

## ✨ Features

- **AI-Powered Conversational Ordering:** Find restaurants and order food using natural language.
- **Restaurant Discovery:** Search restaurants based on city, ratings, and food preferences.
- **Menu Exploration:** Retrieve restaurant menus and dish details.
- **Personalized Recommendations:** Consider dietary preferences, allergens, and budget.
- **User Authentication:** Email/password registration and login with JWT authentication.
- **Persistent Sessions:** Restore authenticated sessions across page refreshes.
- **Shopping Cart:** Add and manage food items.
- **Order Preview:** Review items, total price, delivery address, and estimated delivery time before ordering.
- **Order Confirmation:** Explicit user confirmation before placing an order.
- **Order History:** View previously placed orders.
- **Multi-Device Access:** Access the same account, cart, and order history across devices.

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, FastAPI |
| AI Agent | LangGraph |
| LLM Integration | Google Gemini, Groq |
| Tool Integration | Model Context Protocol (MCP) |
| Database | PostgreSQL, Neon |
| ORM | SQLAlchemy |
| Authentication | JWT, bcrypt |
| Deployment | Render |
| Version Control | Git, GitHub |

## 🏗️ System Architecture

Twiggy Genie consists of four main application components:

1. **React Frontend:** Provides the user interface for authentication, chat, cart management, and order history.
2. **AI Agent Gateway:** Handles conversational requests and coordinates the LangGraph agent.
3. **MCP Server:** Exposes food-ordering operations as tools that the AI agent can invoke.
4. **FastAPI Backend:** Handles authentication, user profiles, restaurants, menus, carts, and orders using PostgreSQL.

### Architecture Diagram

```mermaid
flowchart TD
    A[User] --> B[React Frontend]
    B --> C[AI Agent Gateway - FastAPI]
    C --> D[LangGraph AI Agent]
    D --> E[MCP Server]
    E --> F[FastAPI Backend]
    F --> G[(Neon PostgreSQL)]

    D --> H[Google Gemini / Groq]
    F --> I[Authentication - JWT]
    F --> J[Restaurant and Menu Services]
    F --> K[Cart and Order Management]
```

## AI Agent and MCP Workflow

Twiggy Genie uses LangGraph to coordinate the conversational AI workflow.

Instead of directly performing database operations, the agent uses MCP tools to interact with the food-ordering system.

The workflow:

1. User submits a natural language request.
2. The AI agent interprets the request.
3. The agent retrieves the user's food preferences.
4. It searches restaurants and retrieves relevant menus.
5. The user can add selected dishes to the cart.
6. The agent generates an order preview.
7. The user explicitly confirms the order.
8. The backend processes and stores the order.

### MCP Tools

The MCP server provides tools for operations such as:

- `get_user_profile`
- `search_restaurants`
- `get_menu`
- `add_to_cart`
- `view_cart`
- `preview_order`
- Order placement

These tools allow the AI agent to interact with the backend through structured operations.

## Database

Twiggy Genie uses PostgreSQL for persistent application data.

The database manages:

- Users
- User profiles
- Restaurants
- Dishes
- Carts
- Cart items
- Orders
- Order items
- Order confirmations

Neon PostgreSQL is used for the deployed application, allowing users to access their account and order history across devices.

## 🧠 AI Agent Workflow

Twiggy Genie uses LangGraph to orchestrate an AI-powered food ordering workflow. The agent understands user requests and invokes MCP tools to perform operations through the backend.

### Workflow Architecture

```mermaid
flowchart TD
    A["User Request"] --> B["React Frontend"]
    B --> C["AI Agent Gateway"]
    C --> D["LangGraph Agent"]

    D <--> E["Google Gemini / Groq"]

    D --> F["MCP Server"]
    F --> G["MCP Tools"]

    G --> H["FastAPI Backend"]
    H --> I[("Neon PostgreSQL")]

    I --> H
    H --> G
    G --> F
    F --> D
    D --> C
    C --> B
    B --> J["Response to User"]
