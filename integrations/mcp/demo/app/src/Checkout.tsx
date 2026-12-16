import React from "react";

export function Checkout({ user, items, total, locale }) {
  const count = items.length;

  return (
    <div className="checkout">
      <h1>Checkout</h1>

      <p>Hello, {user.name}! You have {count} items.</p>

      <p>Total: {total.toLocaleString()}</p>

      <p>Order placed on {new Date().toLocaleDateString()}</p>

      <p>Estimated delivery: 03/15/2027</p>

      <p>Price: ₹{total}</p>

      <button onClick={() => alert("Are you sure you want to pay?")}>
        Pay now
      </button>

      <p>
        By continuing you agree to our <a href="/terms">Terms of Service</a>.
      </p>

      <p>Need help? Contact support.</p>
    </div>
  );
}
