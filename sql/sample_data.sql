
-- SAMPLE DATAINSERTS
-- Users: 1-3 customers, 4 manager, 5-6 clerks
INSERT INTO USER_ACCOUNT (User_ID, F_Name, L_Name, Phone_Num, Email, Pass_Hash) VALUES
    (1, 'Mark',    'Cawili',  '403-111-0101', 'mark.cawili@example.com',   'placeholder_hash1'),
    (2, 'Jensen',   'Huang',   '403-111-0102', 'jensen.huang@example.com',   'placeholder_hash2'),
    (3, 'Poke',  'Mon',  '403-111-0103', 'poke.mon@example.com', 'placeholder_hash3'),
    (4, 'Ma', 'Gic',     '403-111-0201', 'ma.gic@cardshop.ca',   'placeholder_hash4'),
    (5, 'Big',  'Chungus',  '403-111-0202', 'big.chungus@example.com', 'placeholder_hash5'),
    (6, 'mochi',   'icecream',  '403-111-0203', 'mochi.icecream@cardshop.ca',  'placeholder_hash6');

INSERT INTO CUSTOMER (User_ID, Store_Credit) VALUES
    (1,   0.00),
    (2,  25.00),
    (3, 100.00);

INSERT INTO EMPLOYEE (User_ID, Approval_Limit, Employee_Num) VALUES
    (4, 1000.00, 'E001'),
    (5,  200.00, 'E002'),
    (6,  200.00, 'E003');

INSERT INTO MANAGER (User_ID) VALUES (4);
INSERT INTO CLERK (User_ID) VALUES (5), (6);

INSERT INTO VALUATION_RULES (Rule_ID, User_ID, Supply_Multiplier, Demand_Multiplier, Base_Margin) VALUES
    (1, 4, 1.000, 1.100, 0.300),
    (2, 4, 0.900, 1.000, 0.350);

INSERT INTO CARD_SET (Set_Code, Set_Name, Game) VALUES
    ('base1', 'Base Set',    'Pokemon'),
    ('me06',  'Delta Reign', 'Pokemon');

INSERT INTO CARD (Card_ID, Set_Code, Card_Name, Collector_Number, Rarity, External_ID) VALUES
    (1, 'base1', 'Charizard',         '4',   'Rare',                      'base1-4'),
    (2, 'base1', 'Blastoise',         '2',   'Rare',                      'base1-2'),
    (3, 'base1', 'Pikachu',           '58',  'Common',                    'base1-58'),
    (4, 'me06',  'Mega Golisopod ex', '135', 'Special Illustration Rare', 'me06-135'),
    (5, 'me06',  'Mega Rayquaza ex',  '084', 'Double Rare',               'me06-084');

-- random
INSERT INTO CARD_VARIANT (Variant_ID, Card_ID, Finish, Language) VALUES
    (1, 1, 'Holofoil', 'EN'),
    (2, 2, 'Holofoil', 'EN'),
    (3, 3, 'Normal',   'EN'),
    (4, 4, 'Holofoil', 'EN'),
    (5, 5, 'Holofoil', 'EN');

-- random
INSERT INTO CARD_MARKET_PRICE (Price_ID, Variant_ID, Market_Value, Market_High, Market_Low, Source) VALUES
    (1, 1, 420.00, 600.00, 350.00, 'TCGdex'),
    (2, 2, 160.00, 220.00, 120.00, 'TCGdex'),
    (3, 3,   3.50,   6.00,   1.50, 'TCGdex'),
    (4, 4, 115.00, 150.00,  95.00, 'TCGdex'),
    (5, 5,   7.00,  10.00,   5.00, 'Manual');


INSERT INTO PRODUCT (Product_ID, Product_Name, Price, Quantity, Image_URL) VALUES
    (1,  'Charizard - Base Set #4 (Holofoil)',              450.00,  1, 'https://assets.tcgdex.net/en/base/base1/4/high.webp'),
    (2,  'Charizard - Base Set #4 (Holofoil) PSA 9',       2200.00,  1, 'https://assets.tcgdex.net/en/base/base1/4/high.webp'),
    (3,  'Blastoise - Base Set #2 (Holofoil)',              180.00,  3, 'https://assets.tcgdex.net/en/base/base1/2/high.webp'),
    (4,  'Pikachu - Base Set #58',                            3.00,  9, 'https://assets.tcgdex.net/en/base/base1/58/high.webp'),
    (5,  'Mega Golisopod ex - Delta Reign #135/103 (SIR)',  120.00,  0, 'https://assets.tcgdex.net/en/me/me06/135/high.webp'),
    (6,  'Mega Rayquaza ex - Delta Reign #084/103',           8.00,  3, 'https://assets.tcgdex.net/en/me/me06/084/high.webp'),
    (7,  'Delta Reign Booster Pack',                          7.99, 24, NULL),
    (8,  'Delta Reign Booster Bundle',                       39.99,  2, NULL),
    (9,  'Card Sleeves (100 pack)',                          12.99, 29, NULL),
    (10, '9-Pocket Binder',                                  34.99,  5, NULL);

INSERT INTO SINGLE_CARD (Product_ID, Variant_ID, Grading_Company, Grade) VALUES
    (1, 1, NULL,  NULL),
    (2, 1, 'PSA', 9.0),
    (3, 2, NULL,  NULL),
    (4, 3, NULL,  NULL),
    (5, 4, NULL,  NULL),
    (6, 5, NULL,  NULL);

INSERT INTO SEALED_CARD_PACK (Product_ID, Pack_Type) VALUES
    (7, 'Booster Pack'),
    (8, 'Booster Bundle');

INSERT INTO NON_CARD_PRODUCT (Product_ID, Category) VALUES
    (9,  'Sleeves'),
    (10, 'Binder');

-- Transactions:
--  1 = in-store sale
--  2 = completed trade, clerk-approved
--  3 = pending trade over clerk limit; for manager approval
--  4 = completed partial return of sale 1
--  5 = online order in the cart
INSERT INTO STORE_TRANSACTION (Transaction_ID, Customer_ID, Employee_ID, Total_Amount, Status, Receipt_No) VALUES
    (1, 1, 5,    18.99, 'COMPLETED', 'R-000001'),
    (2, 2, 5,    10.00, 'COMPLETED', 'R-000002'),
    (3, 3, 6,     0.00, 'PENDING',   NULL),
    (4, 1, 6,     3.00, 'COMPLETED', 'R-000004'),
    (5, 2, NULL, 36.96, 'PENDING',   NULL);

INSERT INTO SALE (Transaction_ID) VALUES (1), (5);

INSERT INTO TRADE (Transaction_ID, Approver_ID, Offer_Amount, Approval_Status) VALUES
    (2, 5,    110.00, 'APPROVED'),
    (3, NULL, 300.00, 'PENDING');    -- over clerk limit

INSERT INTO TRANSACTION_RETURN (Transaction_ID, Sale_ID, Reason) VALUES
    (4, 1, 'Customer bought wayyyy too much Pikachu');

INSERT INTO TRADE_VALUATION (Valuation_ID, Transaction_ID, Valuation_Notes) VALUES
    (1, 2, 'Blastoise NM, store holds 2 copies!; supply multiplier applied.'),
    (2, 3, 'RAW Charizard in good condition for PSA 9 Charizard, CRAZY!; high-value!!!!');

INSERT INTO VAL_RULES_APPLICATION (Valuation_ID, Rule_ID) VALUES
    (1, 1),
    (2, 1),
    (2, 2);

INSERT INTO TRANSACTION_ITEM (Item_ID, Line_No, Transaction_ID, Product_ID, Transaction_Quantity, Item_Direction, Unit_Price) VALUES
    (1, 1, 1, 4, 2, 'OUT',    3.00),
    (2, 2, 1, 9, 1, 'OUT',   12.99),
    (3, 1, 2, 3, 1, 'IN',   110.00),
    (4, 2, 2, 5, 1, 'OUT',  120.00),
    (5, 1, 3, 1, 1, 'IN',   300.00),
    (6, 2, 3, 2, 1, 'OUT', 2200.00),
    (7, 1, 4, 4, 1, 'IN',     3.00),
    (8, 1, 5, 7, 3, 'OUT',    7.99),
    (9, 2, 5, 9, 1, 'OUT',   12.99); 

INSERT INTO PAYMENT (Payment_ID, Transaction_ID, Payment_Type, Amount_Paid) VALUES
    (1, 1, 'CASH', 10.00),
    (2, 1, 'CARD',  8.99),
    (3, 2, 'CASH', 10.00);

INSERT INTO INVENTORY_UPDATE (Update_ID, Product_ID, Item_ID, User_ID, Quantity_Change) VALUES
    (1, 4, 1,    5, -2),
    (2, 9, 2,    5, -1),
    (3, 3, 3,    5,  1),
    (4, 5, 4,    5, -1),
    (5, 4, 7,    6,  1),
    (6, 7, NULL, 4, 24);               -- case of booster packs; manual restock

