const STAFF = ["clerk", "manager"];

// when roles = null, this means ANYBODY (including not logged in) can access the page.
export const MENU = [
    { label: "Product Catalog",                 path: "/products",                  roles: null },
    { label: "My Account",                      path: "/account",           roles: ["customer", "clerk", "manager"] },
    { label: "My Cart",                         path: "/cart",              roles: ["customer"] },
    { label: "Order History",                   path: "/orders",            roles: ["customer"] },
    { label: "Sale Processing",                 path: "/sales",             roles: STAFF },
    { label: "Trade Management",                path: "/trades",            roles: STAFF },
    { label: "Returns",                         path: "/returns",           roles: STAFF },
    { label: "Inventory Management",            path: "/inventory",         roles: STAFF },
    { label: "Catalogue Pricing/Management",    path: "/catalogue",         roles: STAFF },
    { label: "Employee Administration",         path: "/employees",         roles: ["manager"] },
    { label: "Valuation Rules",                 path: "/valuation-rules",   roles: ["manager"] },
]