import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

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

    return (
        <div className="page">
            <h2>Valuation Rules</h2>
            {rules.map(rule => (
                <p key={rule.Rule_ID}>
                    #{rule.Rule_ID} margin {rule.Base_Margin} demand {rule.Demand_Multiplier} supply {rule.Supply_Multiplier}
                    {rule.Is_Default ? " (default)" : ""}
                </p>
            ))}

            <form onSubmit={addRule}>
                <p>add rule</p>
                <input value={margin} onChange={e => setMargin(e.target.value)} placeholder="base margin" />
                <input value={demand} onChange={e => setDemand(e.target.value)} placeholder="demand" />
                <input value={supply} onChange={e => setSupply(e.target.value)} placeholder="supply" />
                <button type="submit">add</button>
            </form>

            {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
            {error && <p>{error}</p>}
        </div>
    );
}
