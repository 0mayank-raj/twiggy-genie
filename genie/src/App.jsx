import { useState, useEffect } from "react";
import {
  Send, ShoppingCart, Utensils, Bot, User,
  RefreshCw, LogOut, CheckCircle, AlertCircle,
  Clock, Package, MapPin, History
} from "lucide-react";
import "./App.css";

const API =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8002";

function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [tokenInput, setTokenInput] = useState("");
  const [profile, setProfile] = useState(null);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [cart, setCart] = useState(null);
  const [loading, setLoading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [checkoutReady, setCheckoutReady] = useState(false);
  const [error, setError] = useState("");
  const [orderSuccess, setOrderSuccess] = useState(null);

  // Order history states
  const [orders, setOrders] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [selectedOrder, setSelectedOrder] = useState(null);

  const headers = {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
  };

  // ----------------------------------
  // LOGIN
  // ----------------------------------

  async function login(e) {
    e.preventDefault();
    setError("");

    try {
      const response = await fetch(`${API}/profile`, {
        headers: {
          Authorization: `Bearer ${tokenInput}`,
        },
      });

      if (!response.ok) {
        throw new Error("Invalid token or login failed.");
      }

      const data = await response.json();

      localStorage.setItem("token", tokenInput);
      setToken(tokenInput);
      setProfile(data);

      const cartResponse = await fetch(`${API}/cart`, {
        headers: {
          Authorization: `Bearer ${tokenInput}`,
        },
      });

      if (cartResponse.ok) {
        setCart(await cartResponse.json());
      }

      // Load order history
      const historyResponse = await fetch(
        `${API}/orders/history`,
        {
          headers: {
            Authorization: `Bearer ${tokenInput}`,
          },
        }
      );

      if (historyResponse.ok) {
        setOrders(await historyResponse.json());
      }

      setTokenInput("");
    } catch (err) {
      setError(err.message);
    }
  }

  // ----------------------------------
  // LOGOUT
  // ----------------------------------

  function logout() {
    localStorage.removeItem("token");

    setToken("");
    setProfile(null);
    setCart(null);
    setMessages([]);
    setSessionId(null);
    setCheckoutReady(false);
    setOrderSuccess(null);
    setOrders([]);
    setSelectedOrder(null);
  }

  // ----------------------------------
  // CHAT
  // ----------------------------------

  async function sendMessage(e) {
    e.preventDefault();

    if (!input.trim() || loading || confirming) return;

    const userMessage = input.trim();

    setInput("");

    setMessages((prev) => [
      ...prev,
      {
        role: "user",
        content: userMessage,
      },
    ]);

    setLoading(true);
    setError("");
    setOrderSuccess(null);

    try {
      const response = await fetch(`${API}/chat`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          message: userMessage,
          session_id: sessionId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Chat request failed."
        );
      }

      setSessionId(data.session_id);
      setCheckoutReady(Boolean(data.checkout_ready));

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            data.response || "I couldn't generate a response.",
          tools: data.tool_events || [],
        },
      ]);

      setCart(data.cart);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // ----------------------------------
  // PLACE ORDER
  // ----------------------------------

  async function confirmOrder() {
    if (!sessionId || confirming || !checkoutReady) return;

    const confirmed = window.confirm(
      "Are you sure you want to place this order?"
    );

    if (!confirmed) return;

    setConfirming(true);
    setError("");
    setOrderSuccess(null);

    try {
      const response = await fetch(`${API}/confirm`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          session_id: sessionId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Unable to place order."
        );
      }

      setCheckoutReady(false);
      setCart(data.cart);

      const order = data.order;

      setOrderSuccess(order);

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            `Your order has been placed successfully! 🎉\n\n` +
            `Order ID: ${order.id}\n` +
            `Status: ${order.status}\n` +
            `Total: ₹${order.total_amount}`,
        },
      ]);

      // Refresh order history after successful checkout
      await refreshOrders();

    } catch (err) {
      setError(err.message);
    } finally {
      setConfirming(false);
    }
  }

  // ----------------------------------
  // REFRESH CART
  // ----------------------------------

  async function refreshCart() {
    try {
      const response = await fetch(`${API}/cart`, {
        headers,
      });

      if (response.ok) {
        setCart(await response.json());
      }
    } catch {
      setError("Unable to refresh cart.");
    }
  }

  // ----------------------------------
  // ORDER HISTORY
  // ----------------------------------

  async function refreshOrders() {
    setHistoryLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API}/orders/history`,
        {
          headers,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to fetch order history."
        );
      }

      setOrders(data);

    } catch (err) {
      setError(err.message);
    } finally {
      setHistoryLoading(false);
    }
  }

  // ----------------------------------
  // LOGIN SCREEN
  // ----------------------------------

  if (!token || !profile) {
    return (
      <div className="login-page">
        <form className="login-card" onSubmit={login}>
          <div className="brand-icon">
            <Utensils size={30} />
          </div>

          <h1>Twiggy Genie</h1>

          <p>Your AI-powered food ordering assistant</p>

          <label>JWT Access Token</label>

          <input
            type="password"
            value={tokenInput}
            onChange={(e) => setTokenInput(e.target.value)}
            placeholder="Paste your access token"
            required
          />

          {error && (
            <div className="error">{error}</div>
          )}

          <button type="submit">Connect</button>

          <small>
            Your token is stored locally in this browser.
          </small>
        </form>
      </div>
    );
  }

  // ----------------------------------
  // MAIN APPLICATION
  // ----------------------------------

  return (
    <div className="app">

      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">
            <Utensils />
          </div>

          <div>
            <h2>Twiggy Genie</h2>
            <span>AI Food Assistant</span>
          </div>
        </div>

        <div className="user-info">
          <span>{profile.city || "Your location"}</span>

          <button
            className="icon-button"
            onClick={logout}
            title="Logout"
          >
            <LogOut size={18} />
          </button>
        </div>
      </header>

      <main className="layout">

        {/* CHAT PANEL */}

        <section className="chat-panel">

          <div className="panel-heading">
            <div>
              <h2>Chat with Genie</h2>
              <p>
                Find restaurants, explore menus and manage your cart.
              </p>
            </div>
          </div>

          <div className="messages">

            {messages.length === 0 && (
              <div className="welcome">

                <div className="welcome-icon">
                  <Bot size={32} />
                </div>

                <h2>Hey! I'm Twiggy Genie.</h2>

                <p>What would you like to eat today?</p>

                <div className="suggestions">

                  <button
                    onClick={() =>
                      setInput(
                        "Find vegetarian restaurants in Bengaluru"
                      )
                    }
                  >
                    Find vegetarian restaurants
                  </button>

                  <button
                    onClick={() => setInput("Show me the menu")}
                  >
                    Explore the menu
                  </button>

                  <button
                    onClick={() => setInput("Show my cart")}
                  >
                    View my cart
                  </button>

                </div>
              </div>
            )}

            {messages.map((message, index) => (

              <div
                className={`message ${message.role}`}
                key={index}
              >

                <div className="avatar">
                  {message.role === "user"
                    ? <User size={18} />
                    : <Bot size={18} />}
                </div>

                <div className="message-body">

                  <div className="message-content">
                    {message.content}
                  </div>

                  {message.tools?.length > 0 && (

                    <div className="tool-events">

                      <strong>Agent activity</strong>

                      {message.tools.map((tool, i) => (

                        <details key={i}>

                          <summary>
                            {tool.type === "tool_call" ? "⚙️ " : "✓ "}
                            {tool.name} —{" "}
                            {tool.type === "tool_call"
                              ? "Called"
                              : "Result"}
                          </summary>

                          <pre>
                            {typeof (
                              tool.arguments || tool.result
                            ) === "string"
                              ? (tool.arguments || tool.result)
                              : JSON.stringify(
                                  tool.arguments || tool.result,
                                  null,
                                  2
                                )}
                          </pre>

                        </details>
                      ))}

                    </div>
                  )}

                </div>
              </div>
            ))}

            {loading && (
              <div className="loading">
                Genie is thinking...
              </div>
            )}

          </div>

          {/* CHECKOUT */}

          {checkoutReady && (

            <div className="checkout-box">

              <div>
                <CheckCircle size={20} />
                <strong>Order preview ready</strong>
              </div>

              <p>
                Review your order in the conversation before placing it.
              </p>

              <button
                onClick={confirmOrder}
                disabled={confirming || loading}
              >
                {confirming
                  ? "Placing your order..."
                  : "Confirm & Place Order"}
              </button>

            </div>
          )}

          {/* ORDER SUCCESS */}

          {orderSuccess && (

            <div className="success-message">
              <CheckCircle size={18} />

              Order #{orderSuccess.id} placed successfully!
            </div>
          )}

          {error && (

            <div className="error chat-error">
              <AlertCircle size={16} />
              {error}
            </div>
          )}

          <form
            className="chat-input"
            onSubmit={sendMessage}
          >

            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask Genie anything about food..."
              disabled={loading || confirming}
            />

            <button
              type="submit"
              disabled={
                loading || confirming || !input.trim()
              }
            >
              <Send size={19} />
            </button>

          </form>

        </section>

        {/* RIGHT SIDEBAR */}

        <aside className="cart-panel">

          {/* CART */}

          <div className="cart-heading">

            <div>
              <ShoppingCart size={21} />
              <h2>Your Cart</h2>
            </div>

            <button
              className="icon-button"
              onClick={refreshCart}
              title="Refresh cart"
            >
              <RefreshCw size={17} />
            </button>

          </div>

          {cart?.items?.length > 0 ? (

            <>
              <div className="cart-items">

                {cart.items.map((item, index) => (

                  <div
                    className="cart-item"
                    key={item.id || index}
                  >

                    <div>
                      <strong>
                        {item.dish_name ||
                          item.name ||
                          item.dish_id}
                      </strong>

                      <span>
                        Quantity: {item.quantity}
                      </span>
                    </div>

                    <strong>
                      ₹
                      {Number(
                        item.unit_price * item.quantity
                      ).toFixed(2)}
                    </strong>

                  </div>
                ))}

              </div>

              <div className="cart-total">
                <span>Items in cart</span>
                <strong>{cart.items.length}</strong>
              </div>

              <div className="cart-status">
                <CheckCircle size={16} />
                {cart.status || "Active"}
              </div>

            </>

          ) : (

            <div className="empty-cart">
              <ShoppingCart size={35} />
              <h3>Your cart is empty</h3>
              <p>Ask Genie to find something delicious.</p>
            </div>

          )}

          {/* PROFILE */}

          <div className="profile-card">

            <h3>Your food preferences</h3>

            <p>
              Diet: <strong>{profile.diet || "Not set"}</strong>
            </p>

            <p>
              Allergens:{" "}
              <strong>
                {profile.allergens?.join(", ") || "None"}
              </strong>
            </p>

            <p>
              Budget:{" "}
              <strong>
                ₹{profile.budget ?? "Not set"}
              </strong>
            </p>

          </div>

          {/* ORDER HISTORY */}

          <div className="order-history">

            <div className="history-heading">

              <div className="history-title">
                <History size={19} />
                <h3>Order History</h3>
              </div>

              <button
                className="icon-button"
                onClick={refreshOrders}
                disabled={historyLoading}
                title="Refresh orders"
              >
                <RefreshCw
                  size={17}
                  className={historyLoading ? "spinning" : ""}
                />
              </button>

            </div>

            {historyLoading ? (

              <p className="no-orders">
                Loading orders...
              </p>

            ) : orders.length === 0 ? (

              <div className="no-orders">
                <Package size={30} />
                <p>No previous orders found.</p>
              </div>

            ) : (

              orders.map((order) => (

                <div
                  className="history-card"
                  key={order.id}
                >

                  <div className="history-card-top">

                    <strong>Order #{order.id}</strong>

                    <span
                      className={`order-status ${order.status.toLowerCase()}`}
                    >
                      {order.status}
                    </span>

                  </div>

                  <p className="history-date">
                    {new Date(
                      order.created_at
                    ).toLocaleString()}
                  </p>

                  <div className="history-details">

                    <p>
                      Items: {order.items.length}
                    </p>

                    <p>
                      Total: ₹
                      {Number(order.total_amount).toFixed(2)}
                    </p>

                    <p className="delivery-address">
                      <MapPin size={13} />
                      {order.delivery_address}
                    </p>

                    <p>
                      <Clock size={13} />
                      ETA: {order.eta_minutes} minutes
                    </p>

                  </div>

                  <button
                    className="details-button"
                    onClick={() =>
                      setSelectedOrder(
                        selectedOrder === order.id
                          ? null
                          : order.id
                      )
                    }
                  >
                    {selectedOrder === order.id
                      ? "Hide Details"
                      : "View Details"}
                  </button>

                  {selectedOrder === order.id && (

                    <div className="order-items-details">

                      <strong>Ordered Items</strong>

                      {order.items.map((item, index) => (

                        <div
                          key={index}
                          className="order-detail-item"
                        >

                          <span>
                            {item.dish_name} × {item.quantity}
                          </span>

                          <span>
                            ₹
                            {(
                              item.unit_price * item.quantity
                            ).toFixed(2)}
                          </span>

                        </div>
                      ))}

                      <hr />

                      <strong>
                        Total: ₹
                        {Number(order.total_amount).toFixed(2)}
                      </strong>

                    </div>
                  )}

                </div>
              ))

            )}

          </div>

        </aside>

      </main>
    </div>
  );
}

export default App;
