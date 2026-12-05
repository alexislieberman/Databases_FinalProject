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
    Payment_type	VARCHAR(20) 	NOT NULL
		CHECK (payment_type IN ('credit_card', 'apple_pay', 'PayPal', 'other')),
	CONSTRAINT fk_price_order_num
		FOREIGN KEY (Order_num) REFERENCES ORDERS(Order_num)
		ON DELETE CASCADE
        ON UPDATE CASCADE);
    
CREATE TABLE CONSISTS_OF(
	Order_num		INT,
    Prod_id			INT,
    Quantity		INT,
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
        
	
        
    
    
	
 
 
 