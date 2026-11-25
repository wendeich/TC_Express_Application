import ProductList from "./ProductList";
import "./App.css";
import { Link, Route, Routes } from "react-router-dom";
import { useAuth } from "./AuthContext";
import LoginPage from "./LoginPage";
import Gatekeeper from "./Gatekeeper";
import Homepage from "./Homepage";
import WipFlag from "./wipFlag";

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

      <Link to="/">Home</Link>

      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<Homepage />} />
        <Route path="/products" element={<ProductList />} />

        <Route path="/account" element={
          <Gatekeeper roles={["customer", "clerk", "manager"]}><WipFlag title="My Account" /></Gatekeeper>} />
        <Route path="/cart" element={
          <Gatekeeper roles={["customer"]}><WipFlag title="My Cart" /></Gatekeeper>} />
        <Route path="/orders" element={
          <Gatekeeper roles={["customer"]}><WipFlag title="Order History" /></Gatekeeper>} />
        <Route path="/sales" element={
          <Gatekeeper roles={["clerk", "manager"]}><WipFlag title="Sale Processing" /></Gatekeeper>} />
        <Route path="/trades" element={
          <Gatekeeper roles={["clerk", "manager"]}><WipFlag title="Trade Management" /></Gatekeeper>} />
        <Route path="/returns" element={
          <Gatekeeper roles={["clerk", "manager"]}><WipFlag title="Returns" /></Gatekeeper>} />
        <Route path="/inventory" element={
          <Gatekeeper roles={["clerk", "manager"]}><WipFlag title="Inventory Management" /></Gatekeeper>} />
        <Route path="/catalogue" element={
          <Gatekeeper roles={["clerk", "manager"]}><WipFlag title="Catalogue Management" /></Gatekeeper>} />
        <Route path="/employees" element={
          <Gatekeeper roles={["manager"]}><WipFlag title="Employee Administration" /></Gatekeeper>} />
        <Route path="/valuation-rules" element={
          <Gatekeeper roles={["manager"]}><WipFlag title="Valuation Rules" /></Gatekeeper>} />
      </Routes>
    </div>
  );
}