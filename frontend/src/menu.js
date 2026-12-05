const STAFF = ["clerk", "manager"];

// when roles = null, this means ANYBODY (including not logged in) can access the page.
export const MENU = [
    { label: "Product Catalog",              path: "/products",        roles: null,                             icon: "/public/catalog.png" },
    { label: "My Account",                   path: "/account",         roles: ["customer", "clerk", "manager"], icon: "/public/account.png" },
    { label: "My Cart",                      path: "/cart",            roles: ["customer"],                     icon: "/public/cart.png" },
    { label: "Order History",                path: "/orders",          roles: ["customer"],                     icon: "/public/orders.png" },
    { label: "Sale Processing",              path: "/sales",           roles: STAFF,                            icon: "/public/sales.png" },
    { label: "Trade Management",             path: "/trades",          roles: STAFF,                            icon: "/public/trades.png" },
    { label: "Returns",                      path: "/returns",         roles: STAFF,                            icon: "/public/returns.png" },
    { label: "Inventory Management",         path: "/inventory",       roles: STAFF,                            icon: "/public/inventory.png" },
    { label: "Catalogue Pricing/Management", path: "/catalogue",       roles: STAFF,                            icon: "/public/pricing.png" },
    { label: "Employee Administration",      path: "/employees",       roles: ["manager"],                      icon: "/public/employees.png" },
    { label: "Valuation Rules",              path: "/valuation-rules", roles: ["manager"],                      icon: "/public/rules.png" },
]