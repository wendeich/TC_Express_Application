import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function AccountPage() {
    const { user } = useAuth();
    const [profile, setProfile] = useState(null);
    const [phone, setPhone] = useState("");
    const [error, setError] = useState(null);
    const [msg, setMsg] = useState("");

    function load() {
        fetch(`/api/account?user_id=${user.user_id}`)
            .then(r => r.json().then(d => ({ ok: r.ok, d })))
            .then(({ ok, d }) => {
                if (!ok) throw new Error(d.error || "failed");
                setProfile(d);
                setPhone(d.Phone_Num || "");
            })
            .catch(e => setError(e.message));
    }

    useEffect(() => { load(); }, []);

    async function savePhone(e) {
        e.preventDefault();
        setMsg("");
        setError(null);
        const r = await fetch("/api/account", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ user_id: user.user_id, phone_num: phone }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setMsg("phone updated");
        load();
    }

    if (error && !profile) return <p className="page">{error}</p>;
    if (!profile) return <p className="page">loading...</p>;

    return (
        <div className="page">
            <h2>My Account</h2>
            <div className="info-box">
            <p>{profile.F_Name} {profile.L_Name}</p>
            <p>{profile.Email}</p>
            <p>role: {profile.Role}</p>
            {profile.Store_Credit != null && <p>store credit: ${Number(profile.Store_Credit).toFixed(2)}</p>}
            {profile.Employee_Num && <p>employee #: {profile.Employee_Num}</p>}
            {profile.Approval_Limit != null && <p>approval limit: ${Number(profile.Approval_Limit).toFixed(2)}</p>}

            <form onSubmit={savePhone}>
                <input value={phone} onChange={e => setPhone(e.target.value)} placeholder="phone" />
                <button type="submit">update phone</button>
            </form>
            {msg && <p>{msg}</p>}
            {error && <p>{error}</p>}
            </div>
        </div>
    );
}
