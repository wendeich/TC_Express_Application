import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";

export default function EmployeesPage() {
    const { user } = useAuth();
    const [employees, setEmployees] = useState([]);
    const [fName, setFName] = useState("");
    const [lName, setLName] = useState("");
    const [phone, setPhone] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [empNum, setEmpNum] = useState("");
    const [role, setRole] = useState("clerk");
    const [limit, setLimit] = useState("200");
    const [editId, setEditId] = useState("");
    const [newLimit, setNewLimit] = useState("");
    const [error, setError] = useState(null);
    const [result, setResult] = useState(null);

    function load() {
        fetch(`/api/employees?manager_id=${user.user_id}`)
            .then(r => r.json().then(d => ({ ok: r.ok, d })))
            .then(({ ok, d }) => {
                if (!ok) throw new Error(d.error || "failed");
                setEmployees(d);
            })
            .catch(e => setError(e.message));
    }

    useEffect(() => { load(); }, []);

    async function addEmployee(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch("/api/employees", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                manager_id: user.user_id,
                f_name: fName,
                l_name: lName,
                phone_num: phone,
                email,
                password,
                employee_num: empNum,
                role,
                approval_limit: Number(limit),
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        load();
    }

    async function updateLimit(e) {
        e.preventDefault();
        setError(null);
        const r = await fetch(`/api/employees/${editId}/approval_limit`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                manager_id: user.user_id,
                approval_limit: Number(newLimit),
            }),
        });
        const d = await r.json();
        if (!r.ok) { setError(d.error || "failed"); return; }
        setResult(d);
        load();
    }

    return (
        <div className="page">
            <h2>Employee Administration</h2>
            <div className="info-box">
            <h3>Current Employees</h3>
            {employees.map(emp => (
                <p key={emp.User_ID}>
                    #{emp.User_ID} {emp.F_Name} {emp.L_Name} ({emp.Role}) limit ${Number(emp.Approval_Limit).toFixed(2)}
                </p>
            ))}
            </div>

            <form onSubmit={addEmployee}>
                <h3>Add Employee</h3>
                <input value={fName} onChange={e => setFName(e.target.value)} placeholder="first" />
                <input value={lName} onChange={e => setLName(e.target.value)} placeholder="last" />
                <input value={phone} onChange={e => setPhone(e.target.value)} placeholder="phone" />
                <input value={email} onChange={e => setEmail(e.target.value)} placeholder="email" />
                <input value={password} onChange={e => setPassword(e.target.value)} placeholder="password" />
                <input value={empNum} onChange={e => setEmpNum(e.target.value)} placeholder="employee num" />
                <select value={role} onChange={e => setRole(e.target.value)}>
                    <option value="clerk">clerk</option>
                    <option value="manager">manager</option>
                </select>
                <input value={limit} onChange={e => setLimit(e.target.value)} placeholder="approval limit" />
                <button type="submit">add</button>
            </form>

            
            <h3>Update Approval Limit</h3>
            <form onSubmit={updateLimit}>
                <input value={editId} onChange={e => setEditId(e.target.value)} placeholder="user id" />
                <input value={newLimit} onChange={e => setNewLimit(e.target.value)} placeholder="new limit" />
                <button type="submit">update</button>
            </form>
            

            {result && <pre>{JSON.stringify(result, null, 2)}</pre>}
            {error && <p>{error}</p>}
        </div>
    );
}
