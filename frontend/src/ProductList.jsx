import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from './AuthContext';

function ProductCard({ p }) {
    const { user } = useAuth();
    const [qty, setQty] = useState("1");
    const [msg, setMsg] = useState("");

    async function addToCart() {
        setMsg("");
        try {
            // TODO: match the URL and field names to what CartPage uses
            const r = await fetch("/api/cart", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    customer_id: user.user_id,
                    product_id: p.Product_ID,
                    quantity: Number(qty),
                }),
            });
            const d = await r.json();
            if (!r.ok) { setMsg(d.error || "Couldn't add to cart"); return; }
            setMsg("Added to cart!");
        } catch {
            setMsg("Couldn't add to cart");
        }
    }

    const inStock = p.Quantity > 0;

    return (
        <div className="card product-card">
            {p.Image_URL && <img src={p.Image_URL} alt={p.Product_Name} width="150" />}
            <h3>{p.Product_Name}</h3>
            <p>${Number(p.Price).toFixed(2)}</p>
            <p>{inStock ? `${p.Quantity} in stock` : "Out of stock"}</p>

            <div className="card-bottom">
                {user?.role === "customer" && inStock && (
                    <div className="add-to-cart">
                        <input type="number" min="1" max={p.Quantity}
                               value={qty} onChange={e => setQty(e.target.value)} />
                        <button type="button" onClick={addToCart}>Add to cart</button>
                    </div>
                )}
                {!user && inStock && <p><Link to="/login">Log in to add to cart</Link></p>}
                {msg && <p>{msg}</p>}
            </div>
        </div>
    );
}

export default function ProductList() {
    const [products, setProducts] = useState([]);
    const [error, setError] = useState(null);

    useEffect(() => {
        fetch('/api/products')
            .then(response => {
                if (!response.ok) {
                    throw new Error(`Network response was not ok. Returned: ${response.status}`);
                }
                return response.json();
            })
            .then(setProducts)
            .catch(error => setError(error.message));
    }, []);

    if (error) return <p className="page">Couldn't load products: {error}</p>;

    return (
      <div className="grid">
        {products.map(p => <ProductCard key={p.Product_ID} p={p} />)}
      </div>
  );
}