import { useState } from "react";
import { useAuth } from "./AuthContext";

export default function ReturnsPage() {
    const { user } = useAuth();
    const [receipt, setReceipt] = useState("");
    const [sale, setSale] = useState(null);
    const [productId, setProductId] = useState("");
    const [qty, setQty] = useState("1");
    const [reason, setReason] = useState("");
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);

    async function lookup(e) {
        e.preventDefault();
        setError(null);
        setResult(null);
        const r = await fetch(`/api/returns/${encodeURIComponent(receipt)}`);
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); setSale(null); return; }
        setSale(d);
    }

    async function processReturn(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/returns", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                receipt_no: receipt,
                employee_id: user.user_id,
                reason: reason || null,
                items: [{ product_id: Number(productId), quantity: Number(qty) }],
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    return (
        <div className="page">
            <h2>Returns</h2>
            <div className="info-box">
                <p>Lookup a sale by receipt number, then process a return for one or more items.</p>
            </div>
            <form onSubmit={lookup}>
                <input value={receipt} onChange={e => setReceipt(e.target.value)} placeholder="receipt no" />
                <button type="submit">lookup</button>
            </form>
            
            {sale && (
                <div>
                    <p>sale #{sale.transaction.Transaction_ID} — already returned? {String(sale.already_returned)}</p>
                    {(sale.items || []).map(i => (
                        <p key={i.Item_ID || i.Line_No}>
                            {i.Product_Name || i.Product_ID} x{i.Transaction_Quantity} @ ${Number(i.Unit_Price).toFixed(2)}
                        </p>
                    ))}
                </div>
            )}

            <form onSubmit={processReturn}>
                <h3>Process Return</h3>
                <input value={productId} onChange={e => setProductId(e.target.value)} placeholder="product id" />
                <input value={qty} onChange={e => setQty(e.target.value)} placeholder="qty" />
                <input value={reason} onChange={e => setReason(e.target.value)} placeholder="reason" />
                <button type="submit">return</button>
            </form>

            {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
            {error && <p>{error}</p>}
        </div>
    );
}
