import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function InventoryPage() {
    const { user } = useAuth();
    const [items, setItems] = useState([]);
    const [productId, setProductId] = useState("");
    const [qty, setQty] = useState("1");
    const [history, setHistory] = useState([]);
    const [error, setError] = useState(null);
    const [msg, setMsg] = useState("");

    function load() {
        fetch("/api/inventory")
            .then(r => r.json())
            .then(setItems)
            .catch(e => setError(e.message));
    }

    useEffect(() => { load(); }, []);

    async function restock(e) {
        e.preventDefault();
        setError(null);
        setMsg("");
        const r = await fetch(`/api/products/${productId}/restock`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ quantity: Number(qty), employee_id: user.user_id }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setMsg(`restocked, now ${d.new_quantity}`);
        load();
    }

    async function loadHistory(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/products/${productId}/history`);
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setHistory(d);
    }

    return (
        <div className="page">
            <h2>Inventory Management</h2>
            <div className="info-box">
            <h3>Current Inventory</h3>
            {items.map((p, i) => (
                <p key={i}>{p.Product_Name}: {p.Quantity}</p>
            ))}
            </div>

            <form onSubmit={restock}>
                <h3>Restock Product</h3>
                <input value={productId} onChange={e => setProductId(e.target.value)} placeholder="product id" />
                <input value={qty} onChange={e => setQty(e.target.value)} placeholder="qty" />
                <button type="submit">restock</button>
            </form>

            <form onSubmit={loadHistory}>
                <button type="submit">history for product id above</button>
            </form>
            {history.map(h => (
                <p key={h.Update_ID}>
                    #{h.Update_ID} product {h.Product_ID} change {h.Quantity_Change} @ {h.Update_Time}
                </p>
            ))}

            {msg && <p>{msg}</p>}
            {error && <p>{error}</p>}
        </div>
    );
}
