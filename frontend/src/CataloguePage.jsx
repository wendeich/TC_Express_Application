import { useState } from "react";
import { useAuth } from "./AuthContext";
import ErrorBox from "./ErrorBox";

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
    const [imported, setImported] = useState(null);
    const [toast, setToast] = useState(null);

    function showToast(message) {
        setToast(message);
        setTimeout(() => setToast(null), 2500);
    }

    async function search(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/tcgdex/search?name=${encodeURIComponent(name)}`);
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResults(d.results || []);
    }
    
    /* helper for card variant market value */
    const suggested = v =>
        v.market_value == null ? "" : Number(v.market_value).toFixed(2);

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
        setImported(d);
        if (d.variants && d.variants.length === 1) {
            const v = d.variants[0];
            setVariantId(String(v.variant_id));
            setPrice(suggested(v));
        }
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
        showToast(`added product ${d.product_id}`);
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
            {toast && <div className="toast">{toast}</div>}
            <div className="info-box wide">
                <form onSubmit={search}>
                    <h3>TCGdex Search</h3>
                    <input value={name} onChange={e => setName(e.target.value)} placeholder="card name" />
                    <button type="submit">search</button>
                </form>

                {results.length > 0 && (
                    <div className="picker">
                        <table className="data-table">
                            <thead>
                                <tr><th>Card</th><th>ID</th><th></th></tr>
                            </thead>
                            <tbody>
                                {results.map((c, i) => {
                                    const id = c.id || c.external_id;
                                    return (
                                        <tr key={i}>
                                            <td>{c.name || c.card_name}</td>
                                            <td>{id}</td>
                                            <td><button type="button" onClick={() => setExternalId(id)}>Use</button></td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
            
            <div className="info-box">
            <form onSubmit={importCard}>
                <h3>Import Card</h3>
                <label>External ID: 
                    <input value={externalId} onChange={e => setExternalId(e.target.value)} placeholder="e.g. si1-1" />
                </label>                
                <button type="submit">import</button>
            </form>
            {imported && imported.variants && (
                <>
                    <h4>Imported: {imported.card_name}</h4>
                    <table className="data-table">
                        <thead>
                            <tr><th>Variant ID</th><th>Finish</th><th>Price</th><th></th></tr>
                        </thead>
                        <tbody>
                            {imported.variants.map(v => (
                                <tr key={v.variant_id}>
                                    <td>{v.variant_id}</td>
                                    <td>{v.finish}</td>
                                    <td>{suggested(v)}</td>
                                    <td>
                                        <button type="button" onClick={() => {
                                            setVariantId(String(v.variant_id));
                                            setPrice(suggested(v));
                                        }}>Use</button>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </>
            )}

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
            </div>

            {error && <ErrorBox message={error} onClose={() => setError(null)} />}
        </div>
    );
}
