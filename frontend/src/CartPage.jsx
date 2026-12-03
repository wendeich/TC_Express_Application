import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function CartPage() {
    const { user } = useAuth();
    const [cart, setCart] = useState(null);
    const [productId, setProductId] = useState("");
    const [qty, setQty] = useState("1");
    const [error, setError] = useState(null);

    function load() {
        fetch(`/api/cart?customer_id=${user.user_id}`)
            .then(r => r.json().then(d => ({ ok: r.ok, d })))
            .then(({ ok, d }) => {
                if (!ok) throw new Error(d.error || "failed");
                setCart(d);
            })
            .catch(e => setError(e.message));
    }

    useEffect(() => { load(); }, []);

    async function addItem(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/cart", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                customer_id: user.user_id,
                product_id: Number(productId),
                quantity: Number(qty),
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setCart(d);
        setProductId("");
        setQty("1");
    }

    async function removeLine(lineNo) {
        setError(null);
        const r = await fetch(`/api/cart/${lineNo}`, {
            method: "DELETE",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ customer_id: user.user_id }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setCart(d);
    }

    if (error && !cart) return <p className="page">{error}</p>;
    if (!cart) return <p className="page">loading...</p>;

    return (
        <div className="page">
            <h2>My Cart</h2>
            {(cart.items || []).length === 0 && <p>cart empty</p>}
            {(cart.items || []).map(item => (
                <div key={item.Line_No}>
                    <p>{item.Product_Name} x{item.Transaction_Quantity} @ ${Number(item.Unit_Price).toFixed(2)}</p>
                    <button onClick={() => removeLine(item.Line_No)}>remove</button>
                </div>
            ))}
            <p>total: ${Number(cart.total || 0).toFixed(2)}</p>

            <form onSubmit={addItem}>
                <input value={productId} onChange={e => setProductId(e.target.value)} placeholder="product id" />
                <input value={qty} onChange={e => setQty(e.target.value)} placeholder="qty" />
                <button type="submit">add</button>
            </form>
            {error && <p>{error}</p>}
        </div>
    );
}
