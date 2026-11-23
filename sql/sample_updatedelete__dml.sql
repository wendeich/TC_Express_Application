USE 471project_db;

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