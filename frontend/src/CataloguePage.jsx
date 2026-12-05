import { useState } from "react";
import { useAuth } from "./AuthContext";

export default function CataloguePage() {
    const { user } = useAuth();
    const [name, setName] = useState("");
    const [results, setResults] = useState([]);
    const [externalId, setExternalId] = useState("");
    const [variantId, setVariantId] = useState("");
    const [price, setPrice] = useState("");
    const [productId, setProductId] = useState("");
    const [newPrice, setNewPrice] = useState("");
    const [packName, setPackName] = useState("");
    const [packType, setPackType] = useState("");
    const [packPrice, setPackPrice] = useState("");
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);

    async function search(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/tcgdex/search?name=${encodeURIComponent(name)}`);
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResults(d.results || []);
    }

    async function importCard(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/cards/import", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ external_id: externalId }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    async function addCardProduct(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/products/cards", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ variant_id: Number(variantId), price: Number(price) }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    async function updatePrice(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/products/${productId}/price`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ employee_id: user.user_id, price: Number(newPrice) }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    async function addPack(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/products", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                employee_id: user.user_id,
                product_name: packName,
                price: Number(packPrice),
                quantity: 0,
                product_type: "pack",
                pack_type: packType,
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
    }

    return (
        <div className="page">
            <h2>Catalogue Management</h2>

            <form onSubmit={search}>
                <h3>TCGdex Search</h3>
                <input value={name} onChange={e => setName(e.target.value)} placeholder="card name" />
                <button type="submit">search</button>
            </form>
            {results.map((c, i) => (
                <p key={i}>
                    {c.name || c.card_name || JSON.stringify(c)}
                    {c.id || c.external_id ? ` (${c.id || c.external_id})` : ""}
                </p>
            ))}

            <form onSubmit={importCard}>
                <h3>Import Card</h3>
                <input value={externalId} onChange={e => setExternalId(e.target.value)} placeholder="external id" />
                <button type="submit">import</button>
            </form>

            <form onSubmit={addCardProduct}>
                <h3>Add Card as Product</h3>
                <input value={variantId} onChange={e => setVariantId(e.target.value)} placeholder="variant id" />
                <input value={price} onChange={e => setPrice(e.target.value)} placeholder="price" />
                <button type="submit">add</button>
            </form>

            <form onSubmit={updatePrice}>
                <h3>Update Shelf Price</h3>
                <input value={productId} onChange={e => setProductId(e.target.value)} placeholder="product id" />
                <input value={newPrice} onChange={e => setNewPrice(e.target.value)} placeholder="new price" />
                <button type="submit">update</button>
            </form>

            <form onSubmit={addPack}>
                <h3>Add Pack Product</h3>
                <input value={packName} onChange={e => setPackName(e.target.value)} placeholder="name" />
                <input value={packType} onChange={e => setPackType(e.target.value)} placeholder="pack type" />
                <input value={packPrice} onChange={e => setPackPrice(e.target.value)} placeholder="price" />
                <button type="submit">add pack</button>
            </form>

            {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
            {error && <p>{error}</p>}
        </div>
    );
}
