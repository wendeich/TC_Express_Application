CREATE DATABASE IF NOT EXISTS 471project_db;
USE 471project_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS INVENTORY_UPDATE, TRANSACTION_ITEM, PAYMENT,
    VAL_RULES_APPLICATION, TRADE_VALUATION, TRANSACTION_RETURN, TRADE, SALE,
    STORE_TRANSACTION, NON_CARD_PRODUCT, SEALED_CARD_PACK, SINGLE_CARD,
    PRODUCT, CARD_MARKET_PRICE, CARD_VARIANT, CARD, CARD_SET,
    VALUATION_RULES, CLERK, MANAGER, EMPLOYEE, CUSTOMER, USER_ACCOUNT;
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE USER_ACCOUNT (
    User_ID     INT             NOT NULL    AUTO_INCREMENT,
    F_Name      VARCHAR(50)     NOT NULL,
    L_Name      VARCHAR(50)     NOT NULL,
    Phone_Num   VARCHAR(12)     NOT NULL,
    Email       VARCHAR(100)    NOT NULL,
    Pass_Hash   VARCHAR(255)    NOT NULL,
    PRIMARY KEY (User_ID),
    CONSTRAINT email_unique UNIQUE (Email)
);

CREATE TABLE CUSTOMER (
    User_ID       INT           NOT NULL,
    Store_Credit  DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    PRIMARY KEY (User_ID),
    FOREIGN KEY (User_ID) REFERENCES USER_ACCOUNT (User_ID),
    CONSTRAINT customer_credit_notneg CHECK (Store_Credit >= 0)
);

CREATE TABLE EMPLOYEE (
    User_ID         INT           NOT NULL,
    Approval_Limit  DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    Employee_Num    VARCHAR(20)   NOT NULL,
    PRIMARY KEY (User_ID),
    FOREIGN KEY (User_ID) REFERENCES USER_ACCOUNT (User_ID),
    CONSTRAINT employee_num_unique UNIQUE (Employee_Num),
    CONSTRAINT approval_limit_notneg CHECK (Approval_Limit >= 0)
);

CREATE TABLE MANAGER (
    User_ID INT NOT NULL,
    PRIMARY KEY (User_ID),
    FOREIGN KEY (User_ID) REFERENCES EMPLOYEE (User_ID)
);

CREATE TABLE CLERK (
    User_ID INT NOT NULL,
    PRIMARY KEY (User_ID),
    FOREIGN KEY (User_ID) REFERENCES EMPLOYEE (User_ID)
);

CREATE TABLE VALUATION_RULES (
    Rule_ID            INT          NOT NULL AUTO_INCREMENT,
    User_ID            INT          NOT NULL,
    Supply_Multiplier  DECIMAL(4,3) NOT NULL DEFAULT 1.000,
    Demand_Multiplier  DECIMAL(4,3) NOT NULL DEFAULT 1.000,
    Base_Margin        DECIMAL(4,3) NOT NULL,
    PRIMARY KEY (Rule_ID),
    FOREIGN KEY (User_ID) REFERENCES MANAGER (User_ID),         -- only manager can make val_rules
    CONSTRAINT rule_supply_pos  CHECK (Supply_Multiplier > 0),  -- positive
    CONSTRAINT rule_demand_pos  CHECK (Demand_Multiplier > 0),  -- positive
    CONSTRAINT rule_margin_range CHECK (Base_Margin >= 0 AND Base_Margin < 1) -- within plausible range
);

CREATE TABLE CARD_SET (
    Set_Code  VARCHAR(20)  NOT NULL, -- dependent on API call value 
    Set_Name  VARCHAR(100) NOT NULL,
    Game      VARCHAR(50)  NOT NULL,
    PRIMARY KEY (Set_Code)
);

CREATE TABLE CARD (
    Card_ID           INT          NOT NULL AUTO_INCREMENT,
    Set_Code          VARCHAR(20)  NOT NULL,
    Card_Name         VARCHAR(100) NOT NULL, -- dependent on API call value
    Collector_Number  VARCHAR(20)  NOT NULL, -- dependent on API call value
    Rarity            VARCHAR(50)  NULL,
    External_ID       VARCHAR(50)  NULL, -- dependent on API call value
    PRIMARY KEY (Card_ID),
    FOREIGN KEY (Set_Code) REFERENCES CARD_SET (Set_Code),
    CONSTRAINT card_set_number_unique    UNIQUE (Set_Code, Collector_Number),
    CONSTRAINT card_external_id_unique   UNIQUE (External_ID)
);

CREATE TABLE CARD_VARIANT (
    Variant_ID  INT         NOT NULL AUTO_INCREMENT,
    Card_ID     INT         NOT NULL,
    Finish      VARCHAR(30) NOT NULL DEFAULT 'Normal', -- Holo, Holofoil, Reverse Holofoil etc...
    Language    VARCHAR(10) NOT NULL DEFAULT 'EN',
    PRIMARY KEY (Variant_ID),
    FOREIGN KEY (Card_ID) REFERENCES CARD (Card_ID),
    CONSTRAINT variant_unique UNIQUE (Card_ID, Finish, Language) -- variants can have different finishes and languages
);

CREATE TABLE CARD_MARKET_PRICE (
    Price_ID        INT           NOT NULL AUTO_INCREMENT,
    Variant_ID      INT           NOT NULL,
    Market_Value    DECIMAL(10,2) NOT NULL,
    Market_High     DECIMAL(10,2) NULL,
    Market_Low      DECIMAL(10,2) NULL,
    Source          VARCHAR(50)   NOT NULL,            -- DB it came from or manual entry
    Last_Updated    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Price_ID),
    FOREIGN KEY (Variant_ID) REFERENCES CARD_VARIANT (Variant_ID),
    CONSTRAINT price_value_notneg    CHECK (Market_Value >= 0),
    CONSTRAINT price_high_notneg     CHECK (Market_High >= 0),
    CONSTRAINT price_low_notneg      CHECK (Market_Low >= 0)
);

CREATE TABLE PRODUCT (
    Product_ID    INT           NOT NULL AUTO_INCREMENT,
    Product_Name  VARCHAR(200)  NOT NULL,
    Price         DECIMAL(10,2) NOT NULL,
    Quantity      INT           NOT NULL DEFAULT 0,
    Image_URL     VARCHAR(500)  NULL,
    PRIMARY KEY (Product_ID),
    CONSTRAINT product_price_notneg      CHECK (Price >= 0),
    CONSTRAINT product_quantity_notneg   CHECK (Quantity >= 0)
);

CREATE TABLE SINGLE_CARD (
    Product_ID       INT           NOT NULL,
    Variant_ID       INT           NOT NULL,
    Grading_Company  VARCHAR(3)    NULL,
    Grade            DECIMAL(3,1)  NULL,
    PRIMARY KEY (Product_ID),
    FOREIGN KEY (Product_ID) REFERENCES PRODUCT (Product_ID),
    FOREIGN KEY (Variant_ID) REFERENCES CARD_VARIANT (Variant_ID),
    CONSTRAINT single_company_valid   CHECK (Grading_Company IS NULL OR Grading_Company IN ('PSA','BGS')),
    CONSTRAINT single_grade_range CHECK (Grade IS NULL OR (Grade >= 1 AND Grade <= 10))
);

CREATE TABLE SEALED_CARD_PACK (
    Product_ID  INT         NOT NULL,
    Pack_Type   VARCHAR(50) NOT NULL,
    PRIMARY KEY (Product_ID),
    FOREIGN KEY (Product_ID) REFERENCES PRODUCT (Product_ID)
);

CREATE TABLE NON_CARD_PRODUCT (
    Product_ID  INT         NOT NULL,
    Category    VARCHAR(50) NOT NULL,
    PRIMARY KEY (Product_ID),
    FOREIGN KEY (Product_ID) REFERENCES PRODUCT (Product_ID)
);

CREATE TABLE STORE_TRANSACTION (
    Transaction_ID    INT           NOT NULL AUTO_INCREMENT,
    Customer_ID       INT           NOT NULL,
    Employee_ID       INT           NULL,
    Transaction_Date  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    Total_Amount      DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    Status            VARCHAR(10)   NOT NULL DEFAULT 'PENDING',
    Receipt_No        VARCHAR(30)   NULL, -- random gen
    PRIMARY KEY (Transaction_ID),
    FOREIGN KEY (Customer_ID) REFERENCES CUSTOMER (User_ID),
    FOREIGN KEY (Employee_ID) REFERENCES EMPLOYEE (User_ID),
    CONSTRAINT receipt_no_unique UNIQUE (Receipt_No),
    CONSTRAINT transaction_status_valid CHECK (Status IN ('PENDING','COMPLETED','VOIDED')),
    CONSTRAINT completed_has_employee CHECK (Status = 'PENDING' OR Employee_ID IS NOT NULL)
);

CREATE TABLE SALE (
    Transaction_ID INT NOT NULL,
    PRIMARY KEY (Transaction_ID),
    FOREIGN KEY (Transaction_ID) REFERENCES STORE_TRANSACTION (Transaction_ID)
);

CREATE TABLE TRADE (
    Transaction_ID   INT           NOT NULL,
    Approver_ID      INT           NULL,
    Offer_Amount     DECIMAL(10,2) NOT NULL,
    Approval_Status  VARCHAR(10)   NOT NULL DEFAULT 'PENDING',
    PRIMARY KEY (Transaction_ID),
    FOREIGN KEY (Transaction_ID) REFERENCES STORE_TRANSACTION (Transaction_ID),
    FOREIGN KEY (Approver_ID)    REFERENCES EMPLOYEE (User_ID),
    CONSTRAINT trade_status_valid CHECK (Approval_Status IN ('PENDING','APPROVED','REJECTED')),
    CONSTRAINT trade_offer_notneg CHECK (Offer_Amount >= 0),
    CONSTRAINT trade_has_approver CHECK (Approval_Status = 'PENDING' OR Approver_ID IS NOT NULL)
);

CREATE TABLE TRANSACTION_RETURN (
    Transaction_ID  INT          NOT NULL,
    Sale_ID         INT          NOT NULL,
    Reason          VARCHAR(255) NULL,
    PRIMARY KEY (Transaction_ID),
    FOREIGN KEY (Transaction_ID) REFERENCES STORE_TRANSACTION (Transaction_ID),
    FOREIGN KEY (Sale_ID)        REFERENCES SALE (Transaction_ID),
    CONSTRAINT return_sale_id_unique UNIQUE (Sale_ID)
);

CREATE TABLE TRADE_VALUATION (
    Valuation_ID     INT      NOT NULL AUTO_INCREMENT,
    Transaction_ID   INT      NOT NULL,
    Valuation_Notes  TEXT     NULL, -- large strings for TEXT
    PRIMARY KEY (Valuation_ID),
    FOREIGN KEY (Transaction_ID) REFERENCES TRADE (Transaction_ID),
    CONSTRAINT trade_valuation_unique UNIQUE (Transaction_ID)
);

CREATE TABLE VAL_RULES_APPLICATION (
    Valuation_ID  INT NOT NULL,
    Rule_ID       INT NOT NULL,
    PRIMARY KEY (Valuation_ID, Rule_ID),
    FOREIGN KEY (Valuation_ID) REFERENCES TRADE_VALUATION (Valuation_ID),
    FOREIGN KEY (Rule_ID)      REFERENCES VALUATION_RULES (Rule_ID)
);

CREATE TABLE PAYMENT (
    Payment_ID      INT           NOT NULL AUTO_INCREMENT,
    Transaction_ID  INT           NOT NULL,
    Payment_Type    VARCHAR(12)   NOT NULL,
    Amount_Paid     DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (Payment_ID),
    FOREIGN KEY (Transaction_ID) REFERENCES STORE_TRANSACTION (Transaction_ID),
    CONSTRAINT payment_type_valid CHECK (Payment_Type IN ('CASH','CARD','STORE_CREDIT')), -- anything else?
    CONSTRAINT payment_amount_pos CHECK (Amount_Paid > 0)
);

CREATE TABLE TRANSACTION_ITEM (
    Item_ID               INT           NOT NULL AUTO_INCREMENT,
    Line_No               INT           NOT NULL,
    Transaction_ID        INT           NOT NULL,
    Product_ID            INT           NOT NULL,
    Transaction_Quantity  INT           NOT NULL,
    Item_Direction        VARCHAR(3)    NOT NULL,      -- IN or OUT 
    Unit_Price            DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (Item_ID),
    FOREIGN KEY (Transaction_ID) REFERENCES STORE_TRANSACTION (Transaction_ID),
    FOREIGN KEY (Product_ID)     REFERENCES PRODUCT (Product_ID),
    CONSTRAINT item_transaction_unique UNIQUE (Transaction_ID, Line_No),
    CONSTRAINT item_direction_valid CHECK (Item_Direction IN ('IN','OUT')),
    CONSTRAINT item_line_pos        CHECK (Line_No > 0),
    CONSTRAINT item_qty_pos         CHECK (Transaction_Quantity > 0),
    CONSTRAINT item_price_notneg    CHECK (Unit_Price >= 0)
);

CREATE TABLE INVENTORY_UPDATE (
    Update_ID        INT      NOT NULL AUTO_INCREMENT,
    Product_ID       INT      NOT NULL,
    Item_ID          INT      NULL,         -- if null then it was manually updated
    User_ID          INT      NOT NULL,
    Quantity_Change  INT      NOT NULL,
    Update_Time      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (Update_ID),
    FOREIGN KEY (Product_ID) REFERENCES PRODUCT (Product_ID),
    FOREIGN KEY (Item_ID)    REFERENCES TRANSACTION_ITEM (Item_ID),
    FOREIGN KEY (User_ID)    REFERENCES EMPLOYEE (User_ID),
    CONSTRAINT update_item_unique UNIQUE (Item_ID),
    CONSTRAINT update_change_nonzero CHECK (Quantity_Change <> 0)
);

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
    ('BS',  'Base Set', 'Pokemon'),
    ('DLR', 'Delta Reign', 'Pokemon');

INSERT INTO CARD (Card_ID, Set_Code, Card_Name, Collector_Number, Rarity, External_ID) VALUES
    (1, 'BS',  'Charizard',    '4',   'Rare', 'base1-4'),
    (2, 'BS',  'Blastoise',    '2',   'Rare', 'base1-2'),
    (3, 'BS',  'Pikachu',      '58',  'Common',                    'base1-58'),
    (4, 'DLR', 'Mega Golisopod ex', '135/103', 'Special Illustration Rare', 'sir-135/103'),
    (5, 'DLR', 'Mega Rayquaza ex', '084/103', 'Double Rare', 'sir-084/103');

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
    (5,  'Mega Golisopod ex - Delta Reign #135/103 (SIR)',  120.00,  0, NULL),
    (6,  'Mega Rayquaza ex - Delta Reign #084/103',           8.00,  3, NULL),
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

-- SAMPLE UPDATES

-- Manager approves trade 3, adds manager ID to the TRADE and changes the status
UPDATE TRADE
   SET Approver_ID = 4, Approval_Status = 'APPROVED'
 WHERE Transaction_ID = 3;

-- Processes trade 3: use of store credit and card for customer id 3
START TRANSACTION;
INSERT INTO PAYMENT (Payment_ID, Transaction_ID, Payment_Type, Amount_Paid) VALUES
    (4, 3, 'STORE_CREDIT',  100.00),
    (5, 3, 'CARD',         1800.00);
UPDATE CUSTOMER SET Store_Credit = Store_Credit - 100.00 WHERE User_ID = 3;
INSERT INTO INVENTORY_UPDATE (Update_ID, Product_ID, Item_ID, User_ID, Quantity_Change) VALUES
    (7, 1, 5, 6,  1),
    (8, 2, 6, 6, -1);
-- stocks gains and loses 1
UPDATE PRODUCT SET Quantity = Quantity + 1 WHERE Product_ID = 1;
UPDATE PRODUCT SET Quantity = Quantity - 1 WHERE Product_ID = 2;
UPDATE STORE_TRANSACTION
   SET Status = 'COMPLETED', Total_Amount = 1900.00, Receipt_No = 'R01'
 WHERE Transaction_ID = 3;
COMMIT;

-- external db updating price 
UPDATE CARD_MARKET_PRICE
   SET Market_Value = 435.00, Market_High = 610.00, Market_Low = 360.00,
       Last_Updated = CURRENT_TIMESTAMP
 WHERE Variant_ID = 1;

-- change selling price
UPDATE PRODUCT SET Price = 475.00 WHERE Product_ID = 1;

-- raise clerk's approval limit
UPDATE EMPLOYEE SET Approval_Limit = 300.00 WHERE User_ID = 6;

-- customer updates phone number
UPDATE USER_ACCOUNT SET Phone_Num = '403-111-2222' WHERE User_ID = 2;

-- Manual restock and apply for prodyuct 8
INSERT INTO INVENTORY_UPDATE (Update_ID, Product_ID, Item_ID, User_ID, Quantity_Change) VALUES
    (9, 8, NULL, 4, 6);
UPDATE PRODUCT SET Quantity = Quantity + 6 WHERE Product_ID = 8;

-- SAMPLE DELETE
-- pending order, remove an item from cart (5)
DELETE FROM TRANSACTION_ITEM
 WHERE Transaction_ID = 5 AND Line_No = 2
   AND Transaction_ID IN (SELECT Transaction_ID FROM STORE_TRANSACTION
                           WHERE Status = 'PENDING');
UPDATE STORE_TRANSACTION SET Total_Amount = 23.97 WHERE Transaction_ID = 5;

-- add and delete
INSERT INTO PRODUCT (Product_ID, Product_Name, Price, Quantity) VALUES
    (11, 'product cardmat - duplicate entry', 24.99, 0);
INSERT INTO NON_CARD_PRODUCT (Product_ID, Category) VALUES (11, 'cardmat');
-- delete children first
DELETE FROM NON_CARD_PRODUCT WHERE Product_ID = 11;
DELETE FROM PRODUCT WHERE Product_ID = 11;
