import { useEffect, useState } from "react";
import { useAuth } from "./AuthContext";
import ErrorBox from "./ErrorBox";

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
            <div className="info-box wide">
                <h3>Current Employees</h3>
                <table className="data-table">
                    <thead>
                        <tr><th>ID</th><th>Name</th><th>Role</th><th>Approval limit</th></tr>
                    </thead>
                    <tbody>
                        {employees.map(emp => (
                            <tr key={emp.User_ID}>
                                <td>{emp.User_ID}</td>
                                <td>{emp.F_Name} {emp.L_Name}</td>
                                <td>{emp.Role}</td>
                                <td>${Number(emp.Approval_Limit).toFixed(2)}</td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            <form onSubmit={addEmployee}>
                <h3>Add Employee</h3>
                <label>First name
                    <input value={fName} onChange={e => setFName(e.target.value)} />
                </label>
                <label>Last name
                    <input value={lName} onChange={e => setLName(e.target.value)} />
                </label>
                <label>Phone
                    <input value={phone} onChange={e => setPhone(e.target.value)} />
                </label>
                <label>Email
                    <input value={email} onChange={e => setEmail(e.target.value)} />
                </label>
                <label>Password
                    <input value={password} onChange={e => setPassword(e.target.value)} />
                </label>
                <label>Employee number
                    <input value={empNum} onChange={e => setEmpNum(e.target.value)} />
                </label>
                <label>Role
                    <select value={role} onChange={e => setRole(e.target.value)}>
                        <option value="clerk">clerk</option>
                        <option value="manager">manager</option>
                    </select>
                </label>
                <label>Approval limit ($)
                    <input value={limit} onChange={e => setLimit(e.target.value)} />
                </label>
                <button type="submit">add</button>
            </form>

            
            <h3>Update Approval Limit</h3>
            <form onSubmit={updateLimit}>
                <label>Employee ID
                    <input value={editId} onChange={e => setEditId(e.target.value)} />
                </label>
                <label>New limit ($)
                    <input value={newLimit} onChange={e => setNewLimit(e.target.value)} />
                </label>
                <button type="submit">update</button>
            </form>
            

            {error && <ErrorBox message={error} onClose={() => setError(null)} />}
        </div>
    );
}
