
import { useState } from "react";
import { Link,  useNavigate } from "react-router-dom";
import { useAuth } from "./AuthContext";

export default function RegisterPage() {
    const [fields, setFields] = useState({
        f_name: "",
        l_name: "",
        phone_num: "",
        email: "",
        password: "",
    });
    const [error, setError] = useState(null);
    const [loading, setLoading] = useState(false);
    const { register } = useAuth();
    const navigate = useNavigate();

    function handleChange(event) {
        setFields((prevFields) => ({
            ...prevFields,
            [event.target.name]: event.target.value,
        }));
    }
    
    async function handleSubmit(event) {
        event.preventDefault();  // prevent browser from loading default page
        setError("");
        setLoading(true);

        try {
            await register(fields);
            navigate("/");  // redirect to home page after successful registration 
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    return (
        <form className="page" onSubmit={handleSubmit}>
            <h2>Register</h2>
            <input name="f_name" type="text" placeholder="First Name" value={fields.f_name} onChange={handleChange} required />
            <input name="l_name" type="text" placeholder="Last Name" value={fields.l_name} onChange={handleChange} required />
            <input name="phone_num" type="tel" placeholder="Phone Number" value={fields.phone_num} onChange={handleChange} required />
            <input name="email" type="email" placeholder="Email" value={fields.email} onChange={handleChange} required />
            <input name="password" type="password" placeholder="Password" value={fields.password} onChange={handleChange} required />
            <button type="submit" disabled={loading}>
                {loading ? "Registering..." : "Register"}
            </button>
            {error && <p style={{ color: "crimson" }}>{error}</p>}
            <p>Already have an account with us? <Link to="/login">Log in</Link></p>
        </form>
    );
}