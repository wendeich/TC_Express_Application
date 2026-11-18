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