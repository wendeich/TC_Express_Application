import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function OrdersPage() {
    const { user } = useAuth();
    const [orders, setOrders] = useState([]);
    const [error, setError] = useState(null);

    useEffect(() => {
        fetch(`/api/orders?customer_id=${user.user_id}`)
            .then(r => r.json().then(d => ({ ok: r.ok, d })))
            .then(({ ok, d }) => {
                if (!ok) throw new Error(d.error || "failed");
                setOrders(d);
            })
            .catch(e => setError(e.message));
    }, []);

    if (error) return <p className="page">{error}</p>;

    return (
        <div className="page">
            <h2>Order History</h2>
            <div className="info-box">
            {orders.length === 0 && <p>no orders yet</p>}
            {orders.length > 0 && (
                <table className="data-table">
                    <thead>
                        <tr><th>Order</th><th>Date</th><th>Type</th><th>Items</th><th>Total</th><th>Status</th></tr>
                    </thead>
                    <tbody>
                        {orders.map(o => (
                            <tr key={o.Transaction_ID}>
                                <td>
                                    #{o.Transaction_ID}
                                    {o.Receipt_No && <div><small>{o.Receipt_No}</small></div>}
                                </td>
                                <td>{new Date(o.Transaction_Date).toLocaleDateString()}</td>
                                <td>{o.Type}</td>
                                <td>
                                    {(o.items || []).map(i => (
                                        <div key={i.Line_No}>
                                            {i.Product_Name} ×{i.Transaction_Quantity}
                                        </div>
                                    ))}
                                </td>
                                <td>${Number(o.Total_Amount).toFixed(2)}</td>
                                <td>
                                    <span className={`badge status-${o.Status.toLowerCase()}`}>
                                        {o.Status[0] + o.Status.slice(1).toLowerCase()}
                                    </span>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            )}
            </div>
        </div>
    );
}
