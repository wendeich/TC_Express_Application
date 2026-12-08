import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";
import ErrorBox from "./ErrorBox";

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
    const [sales, setSales] = useState([]);
    const [filter, setFilter] = useState("PENDING");
    const [inventory, setInventory] = useState([]);
    const [search, setSearch] = useState("");
    const [toast, setToast] = useState(null);

    function showToast(message) {
        setToast(message);
        setTimeout(() => setToast(null), 2500);
    }

    function loadInventory() {
        fetch("/api/inventory")
            .then(r => r.json())
            .then(d => setInventory(Array.isArray(d) ? d : []))
            .catch(() => setInventory([]));
    }

    useEffect(() => { loadInventory(); }, []);

    function loadSales() {
        const qs = filter ? `&status=${filter}` : "";
        fetch(`/api/sales?employee_id=${user.user_id}${qs}`)
            .then(r => r.json())
            .then(d => setSales(Array.isArray(d) ? d : []))
            .catch(() => setSales([]));
    }

    useEffect(() => { loadSales(); }, [filter]);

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
        loadSales();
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
        showToast("Sale approved!");
        loadSales();
        loadInventory();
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
        loadSales();
    }

    const shown = inventory.filter(p =>
        p.Product_Name.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <div className="page">
            <h2>Sale Processing</h2>
            {toast && <div className="toast">{toast}</div>}
            <div className="info-box">
                <h3>Sales</h3>
                <p>Processing a sale fills in the fields under "Complete Sale".</p>
                <select value={filter} onChange={e => setFilter(e.target.value)}>
                    <option value="PENDING">PENDING</option>
                    <option value="COMPLETED">COMPLETED</option>
                    <option value="VOIDED">VOIDED</option>
                    <option value="">ALL</option>
                </select>

                {sales.length === 0 ? <p>No sales found.</p> : (
                    <table className="data-table">
                        <thead>
                            <tr><th>Order</th><th>Customer</th><th>Source</th><th>Items</th>
                            <th>Total</th><th>Status</th><th></th></tr>
                        </thead>
                        <tbody>
                            {sales.map(s => (
                                <tr key={s.Transaction_ID}>
                                    <td>#{s.Transaction_ID}</td>
                                    <td>{s.Customer_Name} (#{s.Customer_ID})</td>
                                    <td>{s.Employee_ID ? "In store" : "Online Cart"}</td>
                                    <td>{s.Item_Count}</td>
                                    <td>${Number(s.Total_Amount).toFixed(2)}</td>
                                    <td>
                                        <span className={`badge status-${s.Status.toLowerCase()}`}>
                                            {s.Status[0] + s.Status.slice(1).toLowerCase()}
                                        </span>
                                    </td>
                                    <td>
                                        {s.Status === "PENDING" && (
                                            <button type="button" onClick={() => {
                                                setTxnId(String(s.Transaction_ID));
                                                setPayAmt(String(s.Total_Amount));
                                            }}>Process</button>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
            <div className="info-box wide">
                <form onSubmit={createSale}>
                    <h3>Create Sale</h3>
                    <input value={customerId} onChange={e => setCustomerId(e.target.value)} placeholder="customer id" />
                    <input value={productId} onChange={e => setProductId(e.target.value)} placeholder="product id" />
                    <input value={qty} onChange={e => setQty(e.target.value)} placeholder="qty" />
                    <button type="submit">create</button>
                </form>

                <h4>Pick a product</h4>
                <input value={search} onChange={e => setSearch(e.target.value)} placeholder="search products" />
                <div className="picker">
                    <table className="data-table">
                        <thead>
                            <tr><th>ID</th><th>Product</th><th>Stock</th><th></th></tr>
                        </thead>
                        <tbody>
                            {shown.map(p => (
                                <tr key={p.Product_ID}
                                    className={String(p.Product_ID) === productId ? "selected-row" : ""}>
                                    <td>{p.Product_ID}</td>
                                    <td>{p.Product_Name}</td>
                                    <td>{p.Quantity}</td>
                                    <td>
                                        <button type="button"
                                                disabled={Number(p.Quantity) === 0}
                                                onClick={() => setProductId(String(p.Product_ID))}>
                                            Select
                                        </button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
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

            {error && <ErrorBox message={error} onClose={() => setError(null)} />}
        </div>
    );
}
