import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function CartPage() {
    const { user } = useAuth();
    const [cart, setCart] = useState(null);
    const [productId, setProductId] = useState("");
    const [qty, setQty] = useState("1");
    const [error, setError] = useState(null);

    function load() {
        fetch(`/api/cart?customer_id=${user.user_id}`)
            .then(r => r.json().then(d => ({ ok: r.ok, d })))
            .then(({ ok, d }) => {
                if (!ok) throw new Error(d.error || "failed");
                setCart(d);
            })
            .catch(e => setError(e.message));
    }

    useEffect(() => { load(); }, []);

    async function addItem(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/cart", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                customer_id: user.user_id,
                product_id: Number(productId),
                quantity: Number(qty),
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setCart(d);
        setProductId("");
        setQty("1");
    }

    async function removeLine(lineNo) {
        setError(null);
        const r = await fetch(`/api/cart/${lineNo}`, {
            method: "DELETE",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ customer_id: user.user_id }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setCart(d);
    }

    if (error && !cart) return <p className="page">{error}</p>;
    if (!cart) return <p className="page">loading...</p>;

    const items = cart.items || [];

    return (
        <div className="page">
            <h2>My Cart</h2>
            <div className="info-box">
            {(cart.items || []).length === 0 && <p>cart empty</p>}
            {items.length === 0 ? (
                <p>Your cart is empty.</p>
            ) : (
                <>
                    <table className="data-table">
                        <thead>
                            <tr><th>Product</th><th>Qty</th><th>Price</th><th>Subtotal</th><th></th></tr>
                        </thead>
                        <tbody>
                            {items.map(item => (
                                <tr key={item.Line_No}>
                                    <td>{item.Product_Name}</td>
                                    <td>{item.Transaction_Quantity}</td>
                                    <td>${Number(item.Unit_Price).toFixed(2)}</td>
                                    <td>${(Number(item.Unit_Price) * item.Transaction_Quantity).toFixed(2)}</td>
                                    <td><button onClick={() => removeLine(item.Line_No)}>Remove</button></td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    <p><strong>Total: ${Number(cart.total || 0).toFixed(2)}</strong></p>
                </>
            )}
            </div>
        </div>
    );
}
