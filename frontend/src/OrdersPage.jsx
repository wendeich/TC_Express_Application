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
            {orders.length === 0 && <p>no orders yet</p>}
            {orders.map(o => (
                <div key={o.Transaction_ID} style={{ marginBottom: "1em" }}>
                    <p>#{o.Transaction_ID} {o.Type} — {o.Status} — ${Number(o.Total_Amount).toFixed(2)}</p>
                    <p>{o.Transaction_Date}{o.Receipt_No ? ` | ${o.Receipt_No}` : ""}</p>
                    {(o.items || []).map(i => (
                        <p key={i.Line_No}>
                            {i.Item_Direction} {i.Product_Name} x{i.Transaction_Quantity} @ ${Number(i.Unit_Price).toFixed(2)}
                        </p>
                    ))}
                </div>
            ))}
        </div>
    );
}
