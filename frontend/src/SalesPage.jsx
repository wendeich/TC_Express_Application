import { useState } from "react";
import { useAuth } from "./AuthContext";

export default function SalesPage() {
    const { user } = useAuth();
    const [customerId, setCustomerId] = useState("");
    const [productId, setProductId] = useState("");
    const [qty, setQty] = useState("1");
    const [txnId, setTxnId] = useState("");
    const [payType, setPayType] = useState("CASH");
    const [payAmt, setPayAmt] = useState("");
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);

    async function createSale(e) {
        e.preventDefault();
        setError(null);
        setResult(null);
        const r = await fetch("/api/sales", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                customer_id: Number(customerId),
                employee_id: user.user_id,
                items: [{ product_id: Number(productId), quantity: Number(qty) }],
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        setTxnId(String(d.transaction_id));
        setPayAmt(String(d.total_amount));
    }

    async function completeSale(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/transactions/${txnId}/complete`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                employee_id: user.user_id,
                payments: [{ payment_type: payType, amount_paid: Number(payAmt) }],
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    async function voidTxn(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/transactions/${txnId}/void`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: user.user_id }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    return (
        <div className="page">
            <h2>Sale Processing</h2>

            <div className="info-box">
            <form onSubmit={createSale}>
                <h3>Create Sale</h3>
                <input value={customerId} onChange={e => setCustomerId(e.target.value)} placeholder="customer id" />
                <input value={productId} onChange={e => setProductId(e.target.value)} placeholder="product id" />
                <input value={qty} onChange={e => setQty(e.target.value)} placeholder="qty" />
                <button type="submit">create</button>
            </form>
            </div>

            <div className="info-box">
            <form onSubmit={completeSale}>
                <h3>Complete Sale</h3>
                <input value={txnId} onChange={e => setTxnId(e.target.value)} placeholder="transaction id" />
                <select value={payType} onChange={e => setPayType(e.target.value)}>
                    <option value="CASH">CASH</option>
                    <option value="CARD">CARD</option>
                    <option value="STORE_CREDIT">STORE_CREDIT</option>
                </select>
                <input value={payAmt} onChange={e => setPayAmt(e.target.value)} placeholder="amount" />
                <button type="submit">complete</button>
            </form>
            </div>

            <div className="info-box">
            <form onSubmit={voidTxn}>
                <h3>Void Transaction</h3>
                <input value={txnId} onChange={e => setTxnId(e.target.value)} placeholder="transaction id" />
                <button type="submit">void</button>
            </form>
            </div>

            {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
            {error && <p>{error}</p>}
        </div>
    );
}
