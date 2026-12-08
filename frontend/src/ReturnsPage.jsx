import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";
import ErrorBox from "./ErrorBox";


export default function ReturnsPage() {
    const { user } = useAuth();
    const [receipt, setReceipt] = useState("");
    const [sale, setSale] = useState(null);
    const [productId, setProductId] = useState("");
    const [qty, setQty] = useState("1");
    const [reason, setReason] = useState("");
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);
    const [receipts, setReceipts] = useState([]);
    const [returnQty, setReturnQty] = useState({});

    function loadReceipts() {
        fetch (`/api/sales?employee_id=${user.user_id}&status=COMPLETED`)
            .then(r => r.json())
            .then(d => setReceipts(Array.isArray(d) ? d.filter(s => s.Receipt_No) : []))
            .catch(() => setReceipts([]));
    }

    useEffect(() => { loadReceipts(); }, []);

    async function doLookup(receiptNo) {
        setError(null);
        setResult(null);
        const r = await fetch(`/api/returns/${encodeURIComponent(receiptNo)}`);
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); setSale(null); return; }
        setReturnQty({});
        setSale(d);
    }

    function lookup(e) {
        e.preventDefault();
        doLookup(receipt);
    }

    async function processReturn(e) {
        e.preventDefault();
        setError(null);
        const items = Object.entries(returnQty)
            .filter(([, q]) => Number(q) > 0)
            .map(([pid, q]) => ({ product_id: Number(pid), quantity: Number(q) }));
        if (!items.length === 0) { setError("Return quantity must be for at least one item"); return; }


        const r = await fetch("/api/returns", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                receipt_no: receipt,
                employee_id: user.user_id,
                reason: reason || null,
                items,
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        setSale(null);
        loadReceipts();
    }

    const refund = (sale?.items || []).reduce(
    (sum, i) => sum + Number(i.Unit_Price) * Number(returnQty[i.Product_ID] || 0), 0);

    return (
        <div className="page">
            <h2>Returns</h2>
            <div className="info-box">
                <p>Lookup a sale by receipt number, then process a return for one or more items.</p>
                <p>Customers may only process one set of returns per sale. Repeated returns are not allowed.</p>
            </div>
                        <div className="info-box wide">
                <h3>Completed sales</h3>
                <div className="picker">
                    <table className="data-table">
                        <thead>
                            <tr><th>Receipt</th><th>Customer</th><th>Date</th><th>Total</th><th></th></tr>
                        </thead>
                        <tbody>
                            {receipts.map(s => (
                                <tr key={s.Transaction_ID}
                                    className={s.Receipt_No === receipt ? "selected-row" : ""}>
                                    <td>{s.Receipt_No}</td>
                                    <td>{s.Customer_Name}</td>
                                    <td>{new Date(s.Transaction_Date).toLocaleDateString()}</td>
                                    <td>${Number(s.Total_Amount).toFixed(2)}</td>
                                    <td>
                                        {s.Already_Returned ? (
                                            <span className="badge status-voided">Returned</span>
                                        ) : (
                                            <button type="button" onClick={() => {
                                                setReceipt(s.Receipt_No);
                                                doLookup(s.Receipt_No);
                                            }}>Select</button>
                                        )}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
            <div className="info-box">   
            <form onSubmit={lookup}>
                <input value={receipt} onChange={e => setReceipt(e.target.value)} placeholder="or type a receipt no" />
                <button type="submit">lookup</button>
            </form>
                         
            {sale && (
                <form onSubmit={processReturn}>
                    <h3>Return items from sale #{sale.transaction.Transaction_ID}</h3>
                    {sale.already_returned && <p>This sale has already been returned.</p>}
                    <table className="data-table">
                        <thead>
                            <tr><th>Product</th><th>Sold</th><th>Price</th><th>Return qty</th></tr>
                        </thead>
                        <tbody>
                            {(sale.items || []).map(i => (
                                <tr key={i.Line_No}>
                                    <td>{i.Product_Name || i.Product_ID}</td>
                                    <td>{i.Transaction_Quantity}</td>
                                    <td>${Number(i.Unit_Price).toFixed(2)}</td>
                                    <td>
                                        <input type="number" min="0" max={i.Transaction_Quantity}
                                               value={returnQty[i.Product_ID] ?? "0"}
                                               onChange={e => setReturnQty({ ...returnQty, [i.Product_ID]: e.target.value })} />
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                    <input value={reason} onChange={e => setReason(e.target.value)} placeholder="reason (optional)" />
                    <p><strong>Refund: ${refund.toFixed(2)}</strong></p>
                    <button type="submit">Process return</button>
                </form>
            )}
            </div>

            {error && <ErrorBox message={error} onClose={() => setError(null)} />}
        </div>
    );
}
