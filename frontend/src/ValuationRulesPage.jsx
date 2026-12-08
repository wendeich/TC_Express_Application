import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";
import ErrorBox from "./ErrorBox";

const EXAMPLE_PRICE = 100;

function offer(price, margin, demand, supply) {
    return price * (1 - margin) * demand * supply;
}

export default function ValuationRulesPage() {
    const { user } = useAuth();
    const [rules, setRules] = useState([]);
    const [margin, setMargin] = useState("0.3");
    const [demand, setDemand] = useState("1");
    const [supply, setSupply] = useState("1");
    const [error, setError] = useState(null);
    const [result, setResult] = useState(null);

    function load() {
        fetch("/api/rules")
            .then(r => r.json())
            .then(setRules)
            .catch(e => setError(e.message));
    }

    useEffect(() => { load(); }, []);

    async function addRule(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/rules", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                manager_id: user.user_id,
                base_margin: Number(margin),
                demand_multiplier: Number(demand),
                supply_multiplier: Number(supply),
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        load();
    }
    
    const preview = offer(EXAMPLE_PRICE, Number(margin), Number(demand), Number(supply));
    return (
        <div className="page">
            <h2>Valuation Rules</h2>
            <div className="info-box">
                <p><strong>Offer = Market Price x (1 - Margin) x Demand x Supply</strong></p>
                <p>Demand: High 1.10 | Normal 1.00 | Low 0.90</p>
                <p>Supply: 0-2 Copies 1.10 | 3-5 Copies 1.00 | 6+ Copies 0.90</p>
            </div>

            <div className="info-box wide">
                <h3>Current Rules</h3>
                <table className="rules-table">
                    <thead>
                        <tr><th>Rule</th><th>Margin</th><th>Demand</th><th>Supply</th><th>Offer on ${EXAMPLE_PRICE.toFixed(2)}</th><th></th></tr>
                    </thead>
                    <tbody>
                        
                        {rules.map(rule => {
                            const m = Number(rule.Base_Margin);
                            const d = Number(rule.Demand_Multiplier);
                            const s = Number(rule.Supply_Multiplier);
                            
                            

                            return (
                                <tr key={rule.Rule_ID}>
                                    <td>#{rule.Rule_ID}</td>
                                    <td>{+(m * 100).toFixed(1)}%</td>
                                    <td>{d.toFixed(2)}</td>
                                    <td>{s.toFixed(2)}</td>
                                    <td>${offer(EXAMPLE_PRICE, m, d, s).toFixed(2)}</td>
                                    <td>{rule.Is_Default && <strong>Default</strong>}</td>
                                </tr>
                            );
                        })}
                    </tbody>
                </table>
            </div>

            <form onSubmit={addRule}>
                <h3>Add Rule</h3>
                <label>Margin:
                    <input type="number" step="0.01" min="0.01" max="0.99" required 
                        value={margin} onChange={e => setMargin(e.target.value)} />
                </label>
                <label>Demand:
                    <input type="number" step="0.01" min="0.01" required 
                        value={demand} onChange={e => setDemand(e.target.value)} />
                </label>
                <label>Supply:
                    <input type="number" step="0.01" min="0.01" max="2" required 
                        value={supply} onChange={e => setSupply(e.target.value)} />
                    <small>0-2 copies: 1.10 | 3-5 copies: 1.00 | 6+ copies: 0.90</small>
                </label>
                <button type="submit">Add Rule</button>
            </form>

            {Number.isFinite(preview) && (
                <p>Preview Offer Ex.: A $100 Card → ${preview.toFixed(2)} offer</p>
            )}

            {error && <ErrorBox message={error} onClose={() => setError(null)} />}
        </div>
    );
}
