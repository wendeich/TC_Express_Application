import { Link } from "react-router-dom";
import { useAuth } from "./AuthContext";
import { MENU } from "./menu";

export default function Homepage() {
    const { user } = useAuth();

    const visibleMenuItems = MENU.filter(
        (item) => !item.roles || (user && item.roles.includes(user.role))
    );

    return (
        <div className="page">
            {user ? (
                <h2>Welcome to TC Express, {user.name}!</h2>
            ) : (
                <p><Link to="/login">Log in</Link> or browse the online catalog below!</p>
            )}
            <div className="grid">
                {visibleMenuItems.map((item) => (
                    <Link key={item.path} to={item.path} className="card">
                        {item.icon && <img src={item.icon} alt="" className="card-icon-img" />}
                        <h3>{item.label}</h3>
                    </Link>
                ))}
            </div>
        </div>
    );
}