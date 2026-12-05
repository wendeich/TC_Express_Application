import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function TradesPage() {
    const { user } = useAuth();
    const [pending, setPending] = useState([]);
    const [customerId, setCustomerId] = useState("");
    const [inId, setInId] = useState("");
    const [outId, setOutId] = useState("");
    const [ruleId, setRuleId] = useState("");
    const [txnId, setTxnId] = useState("");
    const [payType, setPayType] = useState("CASH");
    const [payAmt, setPayAmt] = useState("0");
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);

    function loadPending() {
        fetch("/api/trades/pending")
            .then(r => r.json())
            .then(setPending)
            .catch(e => setError(e.message));
    }

    useEffect(() => { loadPending(); }, []);

    async function createTrade(e) {
        e.preventDefault();
        setError(null);
        const body = {
            customer_id: Number(customerId),
            employee_id: user.user_id,
            items_in: [{ product_id: Number(inId) }],
            items_out: outId ? [{ product_id: Number(outId) }] : [],
        };
        if (ruleId) body.rule_id = Number(ruleId);
        const r = await fetch("/api/trades", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        setTxnId(String(d.transaction_id));
        loadPending();
    }

    async function doAction(path, extra = {}) {
        setError(null);
        const r = await fetch(`/api/trades/${txnId}${path}`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(extra),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        loadPending();
    }

    return (
        <div className="page">
            <h2>Trade Management</h2>

            <div className="info-box">
            <h3>Pending Trades:</h3>
            {pending.length === 0 && <p>none</p>}
            {pending.map(t => (
                <p key={t.Transaction_ID}>
                    #{t.Transaction_ID} offer ${Number(t.Offer_Amount).toFixed(2)} — {t.Approval_Status}
                    {" "}
                    <button onClick={() => setTxnId(String(t.Transaction_ID))}>select</button>
                </p>
            ))}
            </div>

            <form onSubmit={createTrade}>
                <h3>Create Trade</h3>
                <input value={customerId} onChange={e => setCustomerId(e.target.value)} placeholder="customer id" />
                <input value={inId} onChange={e => setInId(e.target.value)} placeholder="product in" />
                <input value={outId} onChange={e => setOutId(e.target.value)} placeholder="product out (optional)" />
                <input value={ruleId} onChange={e => setRuleId(e.target.value)} placeholder="rule id (optional)" />
                <button type="submit">create</button>
            </form>

            <h3>Selected Transaction: {txnId || "(none)"}</h3>
            <input value={txnId} onChange={e => setTxnId(e.target.value)} placeholder="transaction id" />
            <button onClick={() => doAction("/approve", { approver_id: user.user_id })}>approve</button>
            <button onClick={() => doAction("/reject", { approver_id: user.user_id })}>reject</button>
            <button onClick={() => doAction("/complete", {
                employee_id: user.user_id,
                payments: Number(payAmt) > 0 ? [{ payment_type: payType, amount_paid: Number(payAmt) }] : [],
            })}>complete</button>
            <select value={payType} onChange={e => setPayType(e.target.value)}>
                <option value="CASH">CASH</option>
                <option value="CARD">CARD</option>
                <option value="STORE_CREDIT">STORE_CREDIT</option>
            </select>
            <input value={payAmt} onChange={e => setPayAmt(e.target.value)} placeholder="pay amount" />

            {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
            {error && <p>{error}</p>}
        </div>
    );
}
