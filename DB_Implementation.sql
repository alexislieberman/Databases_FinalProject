DROP DATABASE IF EXISTS shopping;
CREATE DATABASE shopping;
USE shopping;

# ZIP table created due to zipcode -> state transitive dependency (maintain 3NF)
CREATE TABLE ZIP(
	Zipcode			CHAR(5)		PRIMARY KEY
		CHECK (Zipcode REGEXP '^[0-9]{5}$'),
	State			VARCHAR(2)	NOT NULL
		CHECK (State REGEXP '^[A-Z]{2}$'));

# CARD table created due to card details transitive dependency (maintain 3NF)
CREATE TABLE CARD(
	Card_num	VARCHAR(16)		PRIMARY KEY,
    Card_exp	DATE			NOT NULL);
        
CREATE TABLE CUSTOMER(
	Email		VARCHAR(100)	PRIMARY KEY
		CHECK (Email LIKE '%_@_%._%'),
	Cname		VARCHAR(50)		NOT NULL,
    Street_num		INT,
    Street_name		VARCHAR(50),
    Zipcode			CHAR(5),
	CONSTRAINT fk_customer_zip
        FOREIGN KEY (Zipcode) REFERENCES ZIP(Zipcode)
        ON UPDATE CASCADE
        ON DELETE SET NULL,
    Card_num	VARCHAR(16),
	CONSTRAINT fk_customer_card
        FOREIGN KEY (Card_num) REFERENCES CARD(Card_num)
        ON UPDATE CASCADE
        ON DELETE SET NULL);
        
 CREATE TABLE ORDERS(
	Order_num	INT				PRIMARY KEY,
    Num_items 	INT,
    Cust_email	VARCHAR(100) 	NOT NULL,
    CONSTRAINT fk_orders_cust_email
		FOREIGN KEY(Cust_email)	REFERENCES CUSTOMER(Email)
        ON UPDATE CASCADE
        ON DELETE RESTRICT);
	
CREATE TABLE CATEGORY(
	Cat_name		VARCHAR(30) 	PRIMARY KEY,
    C_description	VARCHAR(100),
    Picture			BOOLEAN);
    
CREATE TABLE PRODUCT(
	Pname			VARCHAR(50)		NOT NULL,
    Prod_id			INT				PRIMARY KEY,
    P_description	VARCHAR(100),
    Price			DECIMAL(10,2)	NOT NULL,
    Small_count		INT,
    Med_count		INT,
    Large_count		INT,
    Cat_name		VARCHAR(30),
    CONSTRAINT fk_product_cat_name
		FOREIGN KEY(Cat_name) REFERENCES CATEGORY(Cat_name)
        ON DELETE SET NULL
        ON UPDATE CASCADE);

CREATE TABLE PRICE(
	Order_num		INT				PRIMARY KEY,
	Subtotal		DECIMAL(10,2)	NOT NULL,
    Shipping		DECIMAL(10,2),
    Payment_type	VARCHAR(20) 	NOT NULL,
    Total			FLOAT,			# derived in script
		CHECK (payment_type IN ('credit_card', 'apple_pay', 'PayPal', 'other')),
	CONSTRAINT fk_price_order_num
		FOREIGN KEY (Order_num) REFERENCES ORDERS(Order_num)
		ON DELETE CASCADE
        ON UPDATE CASCADE);
    
CREATE TABLE CONSISTS_OF(
	Order_num		INT,
    Prod_id			INT,
    L_quantity		INT,
    M_quantity		INT,
    S_quantity		INT,
	PRIMARY KEY(Order_num, Prod_id),
	CONSTRAINT fk_consists_of_order_num
		FOREIGN KEY (Order_num) REFERENCES ORDERS(Order_num)
		ON DELETE CASCADE
        ON UPDATE CASCADE,
	CONSTRAINT fk_consists_of_prod_id
		FOREIGN KEY (Prod_id) REFERENCES PRODUCT(Prod_id)
		ON DELETE CASCADE
        ON UPDATE CASCADE);
        
CREATE TABLE COUPON(
	Order_num		INT,
    Coupon_price	DECIMAL(10,2),
    PRIMARY KEY(Order_num, Coupon_price),
	CONSTRAINT fk_coupon_order_num
		FOREIGN KEY (Order_num) REFERENCES ORDERS(Order_num)
		ON DELETE CASCADE
        ON UPDATE CASCADE);
        
-- INSERTING VALUES --

INSERT INTO ZIP(Zipcode, State)
	VALUES
		(65201, 'MO'),
        (46060, 'IN');
   
INSERT INTO CARD(Card_num, Card_exp)
	VALUES
		('1111222233334444', '2027-05-31'),
        ('4444333322221111', '2028-09-30');
        
INSERT INTO CUSTOMER(Email, Cname, Street_num, Street_name, Zipcode, Card_num)
	VALUES
		('joe@email.com', 'Joe Doe', 4444, 'Main St.', 65201, 1111222233334444),
        ('jane@email.com', 'Jane Doe', 2222, 'Secondary St.', 46060, 4444333322221111);
	
INSERT INTO ORDERS(Order_num, Num_items, Cust_email)
	VALUES
		(1111, 4, 'joe@email.com'),
        (2222, 2, 'jane@email.com');

INSERT INTO CATEGORY(Cat_name, C_description, Picture)
	VALUES
		('Shirt', 'T-Shirt', true);

INSERT INTO PRODUCT(Pname, Prod_id, P_description, Price, 
					Small_count, Med_count, Large_count, Cat_name)	
	VALUES
		('Green Shirt', 1212, 'Green T-Shirt, Sleeves', 10.50,
		4, 5, 6, 'Shirt'),
		('Blue Shirt', 1111, 'Blue T-Shirt, No sleeves', 11.50,
		4, 5, 6, 'Shirt');
        
INSERT INTO PRICE(Order_num, Subtotal, Shipping, Payment_type, total)
	VALUES
		(1111, 35, null, 'credit_card', null),
        (2222, 20, null, 'PayPal', null);

INSERT INTO CONSISTS_OF(Order_num, Prod_id, L_quantity, M_quantity, S_quantity)
	VALUES
		(1111, 1212, 4, 0, 0),
        (1111, 1111, 2, 1, 0),
        (2222, 1212, 1, 0, 0),
        (2222, 1111, 2, 0, 0);
        
INSERT INTO COUPON(Order_num, Coupon_price)
	VALUES
		(1111, 3.5);


        
    
    


 