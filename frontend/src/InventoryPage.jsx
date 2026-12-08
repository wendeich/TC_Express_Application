import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";
import ErrorBox from "./ErrorBox";

function stockStatus(qty) {
    if (qty === 0) return { text: "Out of Stock", cls: "stock-out" };
    if (qty <= 2) return { text: "Low Stock", cls: "stock-low" };
    return { text: "In Stock", cls: "stock-ok" };
}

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
                <table className="data-table">
                    <thead>
                        <tr><th>ID</th><th>Product</th><th>Quantity</th><th>Status</th></tr>
                    </thead>
                    <tbody>
                        {items.map((p, i) => {
                            const qty = Number(p.Quantity);
                            const status = stockStatus(qty);
                            return (
                                <tr key={p.Product_ID}>
                                    <td>{p.Product_ID}</td>
                                    <td>{p.Product_Name}</td>
                                    <td>{qty}</td>
                                    <td><span className={`badge ${status.cls}`}>{status.text}</span></td>
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>

            <form onSubmit={restock}>
                <h3>Restock Product</h3>
                <label>Product ID
                    <input value={productId} onChange={e => setProductId(e.target.value)} required />
                </label>
                <label>Quantity
                    <input type="number" min="1" value={qty} onChange={e => setQty(e.target.value)} required />
                </label>
                <button type="submit">Restock</button>
                <button type="button" onClick={loadHistory}>View history</button>
            </form>
            <div className="info-box">
                <h3>Restock History</h3>
                <p>View the history of restocks for a product by entering its ID and clicking "View history".</p>    
                {history.length > 0 && (
                    <table className="data-table">
                        <thead>
                            <tr><th>Update</th><th>Product</th><th>Change</th><th>When</th></tr>
                        </thead>
                        <tbody>
                            {history.map(h => (
                                <tr key={h.Update_ID}>
                                    <td>#{h.Update_ID}</td>
                                    <td>{h.Product_ID}</td>
                                    <td className={h.Quantity_Change > 0 ? "change-up" : "change-down"}>
                                        {h.Quantity_Change > 0 ? "+" : ""}{h.Quantity_Change}
                                    </td>
                                    <td>{new Date(h.Update_Time).toLocaleString()}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>

            {error && <ErrorBox message={error} onClose={() => setError(null)} />}
        </div>
    );
}
