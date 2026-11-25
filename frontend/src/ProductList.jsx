import { useState, useEffect } from 'react';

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
      {products.map(p => (
        <div className="card" key={p.Product_ID}>
          {p.Image_URL && <img src={p.Image_URL} alt={p.Product_Name} width="150" />}
          <h3>{p.Product_Name}</h3>
          <p>${Number(p.Price).toFixed(2)}</p>
          <p>{p.Quantity > 0 ? `${p.Quantity} in stock` : "Out of stock"}</p>
        </div>
      ))}
    </div>
  );
}