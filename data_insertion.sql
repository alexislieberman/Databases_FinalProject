# *****AI GENERATED*****

USE shopping;

# COUPON is intentionally left empty: create coupons with the Coupons tab.
# Shipping originates from 65201 (Columbia, MO).

# ---------------------------------------------------------------- CARD
# Standard payment-processor test numbers. Two are bad on purpose.
INSERT INTO CARD(Card_num, Card_exp)
	VALUES
		('4111111111111111', '2028-05-31'),	# valid
		('5555555555554444', '2029-09-30'),	# valid
		('6011111111111117', '2028-01-31'),	# valid
		('5105105105105100', '2030-03-31'),	# valid
		('3530111333300000', '2028-11-30'),	# valid
		('4012888888881881', '2026-06-30'),	# EXPIRED
		('378282246310005',  '2028-12-31');	# WRONG LENGTH (15 digits)

# ---------------------------------------------------------------- CUSTOMER
# Zipcodes are real so pgeocode can compute distance, except Pat's.
INSERT INTO CUSTOMER(Email, Cname, Street_num, Street_name, Zipcode, Card_num)
	VALUES
		('joe@email.com',    'Joe Doe',       4444, 'Main St.',       '65201', '4111111111111111'),	# Columbia
		('jane@email.com',   'Jane Doe',      2222, 'Secondary St.',  '46204', '5555555555554444'),	# Indianapolis
		('maria@email.com',  'Maria Lopez',   310,  'Oak Ave.',       '63101', '6011111111111117'),	# St. Louis
		('sam@email.com',    'Sam Patel',     87,   'Elm St.',        '60601', NULL),				# Chicago
		('tom@email.com',    'Tom Reyes',     15,   'Lake Dr.',       '80202', NULL),				# Denver
		('ava@email.com',    'Ava Kim',       700,  'Cedar Ct.',      '65203', NULL),				# Columbia
		('chen@email.com',   'Wei Chen',      1500, 'Pine Rd.',       '64106', '4012888888881881'),	# Kansas City, expired card
		('olivia@email.com', 'Olivia Brooks', 902,  'Maple Ln.',      '65301', '378282246310005'),	# Sedalia, bad card number
		('noah@email.com',   'Noah Garcia',   1200, 'Pike St.',       '98101', '5105105105105100'),	# Seattle
		('lena@email.com',   'Lena Fischer',  55,   'Peachtree Rd.',  '30303', '3530111333300000'),	# Atlanta
		('pat@email.com',    'Pat Murphy',    9,    'Nowhere Ln.',    '00000', NULL);				# zip not found

# ---------------------------------------------------------------- CATEGORY
INSERT INTO CATEGORY(Cat_name, C_description, Picture)
	VALUES
		('Shirt',  'T-Shirts',         true),
		('Pants',  'Pants and jeans',  true),
		('Hat',    'Hats and beanies', false),
		('Shoes',  'Shoes and sneakers', true);

# ---------------------------------------------------------------- PRODUCT
# Stock is (Small, Med, Large). The baseball cap has 0 Medium on purpose.
INSERT INTO PRODUCT(Pname, Prod_id, P_description, Price,
					Small_count, Med_count, Large_count, Cat_name)
	VALUES
		('Blue Shirt',       1111, 'Blue T-Shirt, No sleeves',  11.50, 12, 15, 10, 'Shirt'),
		('Green Shirt',      1212, 'Green T-Shirt, Sleeves',    10.50, 10, 12, 8,  'Shirt'),
		('Black Jeans',      2001, 'Slim-fit black jeans',      39.99, 8,  10, 8,  'Pants'),
		('Khaki Chinos',     2002, 'Straight-leg chinos',       34.50, 6,  8,  6,  'Pants'),
		('Wool Beanie',      3001, 'Knit wool beanie',          14.00, 20, 20, 20, 'Hat'),
		('Baseball Cap',     3002, 'Adjustable cap',            16.25, 3,  0,  4,  'Hat'),
		('Running Shoes',    4001, 'Lightweight running shoes', 59.99, 6,  8,  6,  'Shoes'),
		('Canvas Sneakers',  4002, 'Classic canvas sneakers',   44.00, 5,  6,  5,  'Shoes');

# ---------------------------------------------------------------- ORDERS
# Num_items = total of S+M+L across the order's CONSISTS_OF rows.
INSERT INTO ORDERS(Order_num, Num_items, Cust_email, Order_status)
	VALUES
		(1001, 5,  'joe@email.com',    false),	# success, credit card, nearest shipping tier
		(1002, 4,  'jane@email.com',   false),	# success, credit card, 2 coupons apply
		(1003, 4,  'maria@email.com',  false),	# success, credit card, 2 coupons apply
		(1004, 6,  'sam@email.com',    false),	# success, PayPal, over 5 items (shipping doubled)
		(1005, 9,  'tom@email.com',    false),	# success, apple_pay, over 5 items, coupon stored but not applicable
		(1006, 1,  'ava@email.com',    false),	# success, payment 'other', nearby
		(1007, 2,  'chen@email.com',   false),	# FAILS: expired card
		(1008, 1,  'olivia@email.com', false),	# FAILS: card number wrong length
		(1009, 13, 'joe@email.com',    false),	# FAILS: not enough Large Blue Shirts
		(1010, 3,  'noah@email.com',   false),	# success, farthest shipping tier
		(1011, 3,  'lena@email.com',   false),	# success, no search history -> no coupons
		(1012, 1,  'pat@email.com',    false),	# FAILS at Calc Shipping: zip not found
		(1013, 2,  'olivia@email.com', false),	# success, PayPal, mid shipping tier
		(1014, 1,  'jane@email.com',   false),	# FAILS: 0 Medium baseball caps in stock
		(1015, 1,  'sam@email.com',    true);	# already fulfilled

# ---------------------------------------------------------------- PRICE
# Subtotal is a 0 placeholder (NOT NULL); the scripts fill Subtotal and Shipping.
# 1015 is already fulfilled, so it has real values.
INSERT INTO PRICE(Order_num, Subtotal, Shipping_price, Shipping_dist, Payment_type)
	VALUES
		(1001, 0, NULL, NULL, 'credit_card'),
		(1002, 0, NULL, NULL, 'credit_card'),
		(1003, 0, NULL, NULL, 'credit_card'),
		(1004, 0, NULL, NULL, 'PayPal'),
		(1005, 0, NULL, NULL, 'apple_pay'),
		(1006, 0, NULL, NULL, 'other'),
		(1007, 0, NULL, NULL, 'credit_card'),
		(1008, 0, NULL, NULL, 'credit_card'),
		(1009, 0, NULL, NULL, 'credit_card'),
		(1010, 0, NULL, NULL, 'credit_card'),
		(1011, 0, NULL, NULL, 'credit_card'),
		(1012, 0, NULL, NULL, 'PayPal'),
		(1013, 0, NULL, NULL, 'PayPal'),
		(1014, 0, NULL, NULL, 'credit_card'),
		(1015, 10.50, 30.30, 325.00, 'PayPal');

# ---------------------------------------------------------------- CONSISTS_OF
# Columns are (Order_num, Prod_id, L, M, S)
INSERT INTO CONSISTS_OF(Order_num, Prod_id, L_quantity, M_quantity, S_quantity)
	VALUES
		(1001, 1111, 2,  1, 0),
		(1001, 3001, 0,  0, 2),
		(1002, 1212, 1,  1, 1),
		(1002, 2001, 1,  0, 0),
		(1003, 2002, 0,  2, 1),
		(1003, 3002, 1,  0, 0),
		(1004, 1111, 0,  2, 2),
		(1004, 2001, 0,  1, 1),
		(1005, 3001, 3,  3, 3),
		(1006, 1212, 0,  1, 0),
		(1007, 2001, 1,  1, 0),
		(1008, 3001, 1,  0, 0),
		(1009, 1111, 12, 0, 0),		# only 10 Large in stock
		(1009, 3001, 1,  0, 0),
		(1010, 4001, 1,  1, 0),
		(1010, 4002, 0,  0, 1),
		(1011, 4002, 0,  2, 0),
		(1011, 1212, 0,  0, 1),
		(1012, 1111, 0,  1, 0),
		(1013, 2002, 0,  0, 2),
		(1014, 3002, 0,  1, 0),		# 0 Medium in stock
		(1015, 1212, 0,  0, 1);

# ---------------------------------------------------------------- SEARCH_HISTORY
INSERT INTO SEARCH_HISTORY(Cust_email, Prod_id)
	VALUES
		('joe@email.com',   1111),	# Shirt
		('joe@email.com',   2001),	# Pants
		('jane@email.com',  1212),	# Shirt
		('jane@email.com',  2002),	# Pants
		('maria@email.com', 2002),	# Pants
		('maria@email.com', 3001),	# Hat
		('sam@email.com',   1111),	# Shirt
		('sam@email.com',   3001),	# Hat
		('tom@email.com',   4001),	# Shoes
		('noah@email.com',  4001),	# Shoes
		('noah@email.com',  4002),	# Shoes
		('chen@email.com',  2001);	# Pants
