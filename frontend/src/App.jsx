import ProductList from "./ProductList";
import "./App.css";
import { Link, Route, Routes } from "react-router-dom";
import { useAuth } from "./AuthContext";
import LoginPage from "./LoginPage";
import Gatekeeper from "./Gatekeeper";
import Homepage from "./Homepage";
import AccountPage from "./AccountPage";
import CartPage from "./CartPage";
import OrdersPage from "./OrdersPage";
import SalesPage from "./SalesPage";
import TradesPage from "./TradesPage";
import ReturnsPage from "./ReturnsPage";
import InventoryPage from "./InventoryPage";
import CataloguePage from "./CataloguePage";
import EmployeesPage from "./EmployeesPage";
import ValuationRulesPage from "./ValuationRulesPage";
import RegisterPage from "./RegisterPage";

export default function App() {
  const { user, logout } = useAuth();
  
  return (
    <div>
      <header className="header">
        <Link to="/" className="logo">
          <img src="/logo.png" alt="Card Shop Logo" className="logo-img" />
          TC Express
        </Link>
        <nav className="topbar_right">
          {user ? (
            <>
              <span>Welcome, {user.name}!</span>
              <button onClick={logout}>Logout</button>
            </>
          ) : (
            <Link to="/login">Login</Link>
          )}
        </nav>
      </header>


      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<Homepage />} />
        <Route path="/products" element={<ProductList />} />

        <Route path="/account" element={
          <Gatekeeper roles={["customer", "clerk", "manager"]}><AccountPage /></Gatekeeper>} />
        <Route path="/cart" element={
          <Gatekeeper roles={["customer"]}><CartPage /></Gatekeeper>} />
        <Route path="/orders" element={
          <Gatekeeper roles={["customer"]}><OrdersPage /></Gatekeeper>} />
        <Route path="/sales" element={
          <Gatekeeper roles={["clerk", "manager"]}><SalesPage /></Gatekeeper>} />
        <Route path="/trades" element={
          <Gatekeeper roles={["clerk", "manager"]}><TradesPage /></Gatekeeper>} />
        <Route path="/returns" element={
          <Gatekeeper roles={["clerk", "manager"]}><ReturnsPage /></Gatekeeper>} />
        <Route path="/inventory" element={
          <Gatekeeper roles={["clerk", "manager"]}><InventoryPage /></Gatekeeper>} />
        <Route path="/catalogue" element={
          <Gatekeeper roles={["clerk", "manager"]}><CataloguePage /></Gatekeeper>} />
        <Route path="/employees" element={
          <Gatekeeper roles={["manager"]}><EmployeesPage /></Gatekeeper>} />
        <Route path="/valuation-rules" element={
          <Gatekeeper roles={["manager"]}><ValuationRulesPage /></Gatekeeper>} />
        <Route path="/register" element={<RegisterPage />} />
      </Routes>
    </div>
  );
}