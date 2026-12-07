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
    const [products, setProducts] = useState([]);
    const [itemsIn, setItemsIn] = useState([]);    // cards the customer brings
    const [search, setSearch] = useState("");
    const [rules, setRules] = useState([]);
    const [itemsOut, setItemsOut] = useState([]);   // cards the store gives back

function giveCard(p) {
    const existing = itemsOut.find(i => i.product_id === p.Product_ID);
    if (existing) {
        setItemsOut(itemsOut.map(i =>
            i.product_id === p.Product_ID ? { ...i, quantity: i.quantity + 1 } : i));
    } else {
        setItemsOut([...itemsOut, {
            product_id: p.Product_ID,
            name: p.Product_Name,
            stock: Number(p.Quantity),
            quantity: 1,
        }]);
    }
}

function changeOutQty(productId, quantity) {
    setItemsOut(itemsOut.map(i =>
        i.product_id === productId ? { ...i, quantity } : i));
}

function removeOut(productId) {
    setItemsOut(itemsOut.filter(i => i.product_id !== productId));
}

    function loadRules() {
        fetch("/api/rules")
            .then(r => r.json())
            .then(d => setRules(Array.isArray(d) ? d : []))
            .catch(() => setRules([]));
    }

    function loadProducts() {
        fetch("/api/inventory")
            .then(r => r.json())
            .then(d => setProducts(Array.isArray(d) ? d : []))
            .catch(() => setProducts([]));
    }

    function addCard(p) {
        const existing = itemsIn.find(i => i.product_id === p.Product_ID);
        if (existing) {
            setItemsIn(itemsIn.map(i => 
            i.product_id === p.Product_ID ? { ...i, quantity: i.quantity + 1 } : i));
        } else {
            setItemsIn([...itemsIn, { product_id: p.Product_ID, name: p.Product_Name, quantity: 1 }]);
        }
    }

    function changeQty(productId, quantity) {
        setItemsIn(itemsIn.map(i =>
            i.product_id === productId ? { ...i, quantity } : i));
    }

    function removeCard(productId) {
        setItemsIn(itemsIn.filter(i => i.product_id !== productId));
    }

    function loadPending() {
        fetch("/api/trades/pending")
            .then(r => r.json())
            .then(setPending)
            .catch(e => setError(e.message));
    }

    useEffect(() => { 
        loadPending();
        loadProducts();
        loadRules();
     }, []);

    async function createTrade(e) {
        e.preventDefault();
        if (itemsIn.length === 0) {
            setError("Pick at least one card the customer is bringing in");
            return;
        }
        setError(null);
        const body = {
            customer_id: Number(customerId),
            employee_id: user.user_id,
            items_in: itemsIn.map(i => ({ product_id: i.product_id, quantity: i.quantity })),            
            items_out: itemsOut.map(i => ({ product_id: i.product_id, quantity: i.quantity })),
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
        setItemsIn([]);
        setItemsOut([]);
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

            <div className="info-box wide">
                <h3>Customer brings:</h3>
                <p>
                    Card not in the store?{" "}
                    <a href="/catalogue" target="_blank" rel="noreferrer">Add it on the Catalogue page</a>
                    {" "}then{" "}
                    <button type="button" onClick={loadProducts}>refresh products</button>
                </p>
                <input value={search} onChange={e => setSearch(e.target.value)} placeholder="search products" />
                <div className="picker">
                    <table className="data-table">
                        <thead>
                            <tr><th>ID</th><th>Product</th><th>Stock</th><th></th></tr>
                        </thead>
                        <tbody>
                            {products
                                .filter(p => p.Product_Name.toLowerCase().includes(search.toLowerCase()))
                                .map(p => (
                                    <tr key={p.Product_ID}>
                                        <td>{p.Product_ID}</td>
                                        <td>{p.Product_Name}</td>
                                        <td>{p.Quantity}</td>
                                        <td>
                                            <button type="button" onClick={() => addCard(p)}>Customer brings</button>
                                            {" "}
                                            <button type="button" disabled={Number(p.Quantity) <= 0} onClick={() => giveCard(p)}>
                                                {Number(p.Quantity) <= 0 ? "Out" : "Store gives"}
                                            </button>
                                        </td>
                                    </tr>
                                ))}
                        </tbody>
                    </table>
                </div>
                {itemsIn.length > 0 && (
                    <>
                        <h4>Selected</h4>
                        <table className="data-table">
                            <tbody>
                                {itemsIn.map(i => (
                                    <tr key={i.product_id}>
                                        <td>{i.name}</td>
                                        <td>
                                            <input type="number" min="1" value={i.quantity}
                                                onChange={e => changeQty(i.product_id, Number(e.target.value))} />
                                        </td>
                                        <td><button type="button" onClick={() => removeCard(i.product_id)}>Remove</button></td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </>
                )}
                {itemsOut.length > 0 && (
                    <>
                        <h4>Store gives</h4>
                        <table className="data-table">
                            <tbody>
                                {itemsOut.map(i => (
                                    <tr key={i.product_id}>
                                        <td>{i.name}</td>
                                        <td>
                                            <input type="number" min="1" max={i.stock} value={i.quantity}
                                                onChange={e => changeOutQty(i.product_id, Number(e.target.value))} />
                                        </td>
                                        <td><button type="button" onClick={() => removeOut(i.product_id)}>Remove</button></td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </>
                )}
            </div>
            

            <form onSubmit={createTrade}>
                <h3>Create Trade</h3>
                <input value={customerId} onChange={e => setCustomerId(e.target.value)} placeholder="customer id" />
                <select value={ruleId} onChange={e => setRuleId(e.target.value)}>
                <option value="">Use default rule</option>
                {rules.map(r => (
                    <option key={r.Rule_ID} value={r.Rule_ID}>
                        #{r.Rule_ID} · margin {+(Number(r.Base_Margin) * 100).toFixed(1)}%
                        · demand {Number(r.Demand_Multiplier).toFixed(2)}
                        · supply {Number(r.Supply_Multiplier).toFixed(2)}
                    </option>
                ))}
                </select>
                <button type="submit">create</button>
            </form>

            <h3>Selected Trade: {txnId || "(none)"}</h3>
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
