import ProductList from "./ProductList";
import "./App.css";
import { Route, Routes } from "react-router-dom";
import { useAuth } from "./AuthContext";
import LoginPage from "./LoginPage";
import Gatekeeper from "./Gatekeeper";

export default function App() {
  const { user, logout } = useAuth();
  
  return (
    <div>
      <h1 className="page">Card Shop</h1>

      {user && (
        <p className="page">
          {user.name} ({user.role}) <button onClick={logout}>Logout</button>
        </p>
      )}

      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <Gatekeeper>
              <ProductList />   
            </Gatekeeper>
          }
          />
      </Routes>
    </div>
  );
}