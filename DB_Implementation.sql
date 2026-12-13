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
    Shipping_price	DECIMAL(10,2),  #determined by distance and package size
    Shipping_dist	DECIMAL(10,2),
    Payment_type	VARCHAR(20) 	NOT NULL,
    CONSTRAINT chk_payment_type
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
        
CREATE TABLE SEARCH_HISTORY(
	Cust_email		VARCHAR(100),
    Prod_id			INT,
    PRIMARY KEY(Cust_email, Prod_id),
    CONSTRAINT fk_search_cust_email
		FOREIGN KEY (Cust_email) REFERENCES CUSTOMER(Email)
		ON DELETE CASCADE 
        ON UPDATE CASCADE,
	CONSTRAINT fk_search_prod_id
		FOREIGN KEY (Prod_id) REFERENCES PRODUCT(Prod_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE);
    
        
CREATE TABLE COUPON(
	Order_num		INT,
	Cat_name		VARCHAR(30),
    Coupon_price	DECIMAL(10,2),
    PRIMARY KEY(Order_num, Cat_name),
	CONSTRAINT fk_coupon_order_num
		FOREIGN KEY (Order_num) REFERENCES ORDERS(Order_num)
		ON DELETE CASCADE
        ON UPDATE CASCADE,
	CONSTRAINT fk_coupon_category_name
		FOREIGN KEY (Cat_name) REFERENCES CATEGORY(Cat_name)
        ON DELETE CASCADE
        ON UPDATE CASCADE);
        
-- INSERTING VALUES *AI generated--
-- INSERTING VALUES --

# Real US ZIPs, since pgeocode needs them to compute distance
INSERT INTO ZIP(Zipcode, State)
	VALUES
		('65201', 'MO'),	# Columbia (ships from here)
		('65203', 'MO'),
		('65101', 'MO'),	# Jefferson City
		('63101', 'MO'),	# St. Louis
		('64106', 'MO'),	# Kansas City
		('60601', 'IL'),	# Chicago
		('46204', 'IN'),	# Indianapolis
		('80202', 'CO');	# Denver

INSERT INTO CARD(Card_num, Card_exp)
	VALUES
		('1111222233334444', '2027-05-31'),	# valid
		('4444333322221111', '2028-09-30'),	# valid
		('5555666677778888', '2029-01-31'),	# valid
		('9999000011112222', '2026-06-30'),	# expired
		('12345678', '2028-01-31');			# wrong length

INSERT INTO CUSTOMER(Email, Cname, Street_num, Street_name, Zipcode, Card_num)
	VALUES
		('joe@email.com', 'Joe Doe', 4444, 'Main St.', '65201', '1111222233334444'),
		('jane@email.com', 'Jane Doe', 2222, 'Secondary St.', '46204', '4444333322221111'),
		('maria@email.com', 'Maria Lopez', 310, 'Oak Ave.', '63101', '5555666677778888'),
		('sam@email.com', 'Sam Patel', 87, 'Elm St.', '60601', NULL),
		('chen@email.com', 'Wei Chen', 1500, 'Pine Rd.', '64106', '9999000011112222'),
		('olivia@email.com', 'Olivia Brooks', 902, 'Maple Ln.', '65101', '12345678'),
		('tom@email.com', 'Tom Reyes', 15, 'Lake Dr.', '80202', NULL),
		('ava@email.com', 'Ava Kim', 700, 'Cedar Ct.', '65203', NULL);

INSERT INTO ORDERS(Order_num, Num_items, Cust_email)
	VALUES
		(1001, 5, 'joe@email.com'),		# credit card, coupon
		(1002, 4, 'jane@email.com'),	# credit card, coupon
		(1003, 4, 'maria@email.com'),	# credit card, no coupon
		(1004, 6, 'sam@email.com'),		# PayPal, coupon
		(1005, 9, 'tom@email.com'),		# apple_pay, farthest shipping tier
		(1006, 1, 'ava@email.com'),		# other, nearby
		(1007, 2, 'chen@email.com'),	# fails: expired card
		(1008, 1, 'olivia@email.com'),	# fails: bad card number
		(1009, 11, 'joe@email.com');	# fails: not enough inventory

INSERT INTO CATEGORY(Cat_name, C_description, Picture)
	VALUES
		('Shirt', 'T-Shirt', true),
		('Pants', 'Pants and jeans', true),
		('Hat', 'Hats and beanies', false);

INSERT INTO PRODUCT(Pname, Prod_id, P_description, Price,
					Small_count, Med_count, Large_count, Cat_name)
	VALUES
		('Blue Shirt', 1111, 'Blue T-Shirt, No sleeves', 11.50,
		4, 5, 6, 'Shirt'),
		('Green Shirt', 1212, 'Green T-Shirt, Sleeves', 10.50,
		4, 5, 6, 'Shirt'),
		('Black Jeans', 2001, 'Slim-fit black jeans', 39.99,
		3, 6, 4, 'Pants'),
		('Khaki Chinos', 2002, 'Straight-leg chinos', 34.50,
		2, 4, 3, 'Pants'),
		('Wool Beanie', 3001, 'Knit wool beanie', 14.00,
		10, 10, 10, 'Hat'),
		('Baseball Cap', 3002, 'Adjustable cap', 16.25,
		1, 0, 2, 'Hat');

# Subtotal is a 0 placeholder (NOT NULL); script fills Subtotal and Shipping
INSERT INTO PRICE(Order_num, Subtotal, Shipping_price, Shipping_dist, Payment_type)
	VALUES
		(1001, 0, null, null, 'credit_card'),
		(1002, 0, null, null, 'credit_card'),
		(1003, 0, null, null, 'credit_card'),
		(1004, 0, null, null, 'PayPal'),
		(1005, 0, null, null, 'apple_pay'),
		(1006, 0, null, null, 'other'),
		(1007, 0, null, null, 'credit_card'),
		(1008, 0, null, null, 'credit_card'),
		(1009, 0, null, null, 'credit_card');

# Columns are (Order_num, Prod_id, L, M, S)
INSERT INTO CONSISTS_OF(Order_num, Prod_id, L_quantity, M_quantity, S_quantity)
	VALUES
		(1001, 1111, 2, 1, 0),
		(1001, 3001, 0, 0, 2),
		(1002, 1212, 1, 1, 1),
		(1002, 2001, 1, 0, 0),
		(1003, 2002, 0, 2, 1),
		(1003, 3002, 1, 0, 0),
		(1004, 1111, 0, 2, 2),
		(1004, 2001, 0, 1, 1),
		(1005, 3001, 3, 3, 3),
		(1006, 1212, 0, 1, 0),
		(1007, 2001, 1, 1, 0),
		(1008, 3001, 1, 0, 0),
		(1009, 1111, 10, 0, 0),	# only 6 large in stock
		(1009, 3001, 1, 0, 0);

INSERT INTO SEARCH_HISTORY(Cust_email, Prod_id)
	VALUES
		('joe@email.com', 1111),
		('joe@email.com', 2001),
		('jane@email.com', 1212),
		('maria@email.com', 2002),
		('sam@email.com', 1111),
		('tom@email.com', 3001);


        
    
    


 