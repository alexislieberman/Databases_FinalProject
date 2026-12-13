import pandas as pd
import pgeocode
from datetime import date


def select_query_df(cursor, query):
    cursor.execute(query)
    cols = [d[0] for d in cursor.description]
    return pd.DataFrame(cursor.fetchall(), columns=cols)



class makeOrder():
    def __init__(self, cursor, cnx, order_num, tax_rate=0.04):
        self.cnx=cnx
        self.cursor=cursor
        self.order_num=order_num
        self.tax_rate=tax_rate
        self.email_contents=[]

    def to_strings_print(self, text):
        self.email_contents.append(text)

    def log_items(self, items):
        for r in items.itertuples():
            self.to_strings_print(f'''{r.Pname} (Prod {r.Prod_id}) x {r.Total_purchased} ({r.S_quantity}Small, {r.M_quantity}Med, {r.L_quantity}Large)''')
            print('\n')
    
    def make_order(self):
        try:
            self.cust_email = select_query_df(self.cursor, f'SELECT Cust_email FROM ORDERS WHERE Order_num={self.order_num}')['Cust_email'][0]
        #1. Check quantities and invetory
            able_to, items = self.check_quantities_v_inventory()
            if not able_to:
                self.to_strings_print('ERROR: Not enough inventory to make requested order:')
                self.log_items(items)
                self.cnx.rollback()
                return False, self.cust_email, self.email_contents
            else:
                self.to_strings_print("Enough inventory!")
                self.log_items(items)
                self.items=items

        #2. Calculate subtotal
            self.subtotal = self.calc_subtotal()
            self.to_strings_print(f'Subtotal: ${self.subtotal:.2f}')

        #3. Calculate tax=4%, shipping, coupons
            #tax:
            self.tax = self.calc_tax(self.subtotal)
            self.to_strings_print(f'Tax: ${self.tax:.2f}')

            #shipping:
            self.shipping, self.dist = self.calc_shipping()
            if not self.shipping:
                self.to_strings_print("ERROR: Zipcode not found.")
                self.cnx.rollback()
                return False, self.cust_email, self.email_contents

            
            self.to_strings_print(f'Distance to zip: {self.dist:.2f} miles, Shipping Price: ${self.shipping:.2f}')

            #coupons:
            self.coupon_price = self.calc_coupons()
            self.to_strings_print(f'Coupon Price: ${self.coupon_price:.2f}')

        #4. Check payment, get customer email (all steps passed):
            payment_processed, self.card = self.check_payments()
            if not payment_processed:
                self.cnx.rollback()
                return False, self.cust_email, self.email_contents
            if self.card is not None:
                self.to_strings_print('Card accepted.')
                self.to_strings_print([self.card['Card_num'][0], self.card['Card_exp'][0]])

        #5. Calculate total:
            self.total = self.calc_total_update_price()
            self.to_strings_print(f'Total: ${self.total:.2f}')

        #6. Decrement inventory
            self.decrement_inventory()

        #7. Commit changes, send email:
            self.cnx.commit()
            self.cursor.close()
            self.cnx.close()
            return True, self.cust_email, self.email_contents
        

        except Exception:
            self.cnx.rollback()
            raise


    def check_quantities_v_inventory(self):
        self.quantities_df = select_query_df(self.cursor, f'''SELECT CO.Order_num, CO.Prod_id, 
                                                                    CO.S_quantity, CO.M_quantity, CO.L_quantity,
                                                                    P.Small_count, P.Med_count, P.Large_count, P.Price
                                                                    FROM CONSISTS_OF AS CO
                                                                    JOIN PRODUCT AS P ON CO.Prod_id = P.Prod_id
                                                                    WHERE CO.Order_num = {self.order_num}''')
        items = select_query_df(self.cursor, f'''SELECT P.Pname, CO.Prod_id, P.Cat_name, CO.S_quantity, CO.M_quantity, CO.L_quantity,
                                                    CO.S_quantity+CO.M_quantity+CO.L_quantity AS Total_purchased
                                                    FROM ORDERS AS O 
                                                    JOIN CONSISTS_OF AS CO 
                                                    ON  CO.Order_num=O.Order_num
                                                    JOIN PRODUCT AS P
                                                    ON P.Prod_id=CO.Prod_id
                                                    JOIN CATEGORY AS C
                                                    ON C.Cat_name=P.Cat_name
                                                    WHERE O.Order_num={self.order_num}''')
        if self.quantities_df.empty:
            return False, items
    
        for i in range(len(self.quantities_df)):
            if (self.quantities_df['Small_count'][i] < self.quantities_df['S_quantity'][i] or
                self.quantities_df['Med_count'][i] < self.quantities_df['M_quantity'][i] or
                self.quantities_df['Large_count'][i] < self.quantities_df['L_quantity'][i]):
                return False, items
            return True, items



    def calc_subtotal(self):
        df = self.quantities_df
        subtotal=0
        for i in range(len(df)):
            subtotal += df['S_quantity'][i]*df['Price'][i]
            subtotal += df['M_quantity'][i]*df['Price'][i]
            subtotal += df['L_quantity'][i]*df['Price'][i]
        self.cursor.execute(f'UPDATE PRICE SET Subtotal={subtotal} WHERE Order_num={self.order_num}')
        return float(subtotal)

    def calc_tax(self, subtotal):
        return subtotal*self.tax_rate

    def calc_shipping(self):
        cust_zipcode = select_query_df(self.cursor, f'''SELECT Order_num, Cust_email, Zipcode
                                                        FROM ORDERS AS O 
                                                        JOIN CUSTOMER AS C ON C.Email=O.Cust_email
                                                        WHERE Order_num={self.order_num}''')['Zipcode']

        dist = pgeocode.GeoDistance('US').query_postal_code(str(cust_zipcode[0]), '65201')
        dist = dist*0.6213712 #convert to miles

        dist_edges = {25 : 5,
                    100 : 10,
                    200 : 20,
                    500 : 30,
                    1000 : 50}

        shipping=False
        for distance, price in dist_edges.items():
            if dist<distance:
                shipping = price
                break
        
        if shipping:
            self.cursor.execute(f'UPDATE PRICE SET Shipping = {shipping} WHERE Order_num={self.order_num}')
        return round(shipping, 2), round(dist,2)

    def calc_coupons(self):
        #check for coupons
        val=0.0
        coupons = select_query_df(self.cursor, f'SELECT * FROM COUPON WHERE Order_num={self.order_num}')
        if(len(coupons)==0):
            return val
        
        item_cats=[]
        for i in range(len(self.items)):
            item_cats.append(self.items['Cat_name'][i])

        matched = coupons[coupons['Cat_name'].isin(item_cats)]
        return round(float(matched['Coupon_price'].astype(float).sum()), 2)

    def calc_total_update_price(self):
        total = self.subtotal + self.tax + self.shipping - self.coupon_price
        return round(total,2)

    def check_payments(self):
        payments = select_query_df(self.cursor, f'SELECT * FROM PRICE WHERE Order_num={self.order_num}')
        if payments['Payment_type'][0] != 'credit_card':
            self.to_strings_print('Payment type is not card. Must be processed through third party.')
            return True, None
        
        card = select_query_df(self.cursor, f'''SELECT O.Order_num, C.Email, CARD.Card_num, CARD.Card_exp
                                                FROM ORDERS AS O
                                                JOIN CUSTOMER AS C ON C.Email=O.Cust_email
                                                JOIN CARD ON C.Card_num=CARD.Card_num
                                                WHERE O.Order_num={self.order_num}''')
        if len(str(card['Card_num'][0])) != 16:
            self.to_strings_print("ERROR: Card number not in correct format.")
            return False, None
        if date.today() > card['Card_exp'][0]:
            self.to_strings_print("ERROR: Card is expired.")
            return False, None

        return True, card



    def decrement_inventory(self):
        df = self.quantities_df
        for i in range(len(df)):
            self.cursor.execute(
                '''UPDATE PRODUCT
                SET Small_count = Small_count - %s,
                    Med_count   = Med_count   - %s,
                    Large_count = Large_count - %s
                WHERE Prod_id = %s''',
                (int(df['S_quantity'][i]), int(df['M_quantity'][i]),
                int(df['L_quantity'][i]), df['Prod_id'][i].item())
    )
        self.quantities_df = select_query_df(self.cursor, f'''SELECT CO.Order_num, CO.Prod_id, 
                                                            CO.S_quantity, CO.M_quantity, CO.L_quantity,
                                                            P.Small_count, P.Med_count, P.Large_count, P.Price
                                                            FROM CONSISTS_OF AS CO
                                                            JOIN PRODUCT AS P ON CO.Prod_id = P.Prod_id
                                                            WHERE CO.Order_num = {self.order_num}''')

        


def checkInventory(cursor):
    return select_query_df(cursor, f'''SELECT Pname, Prod_id, Small_count, Med_count, Large_count, 
                                        Small_count+Med_count+Large_count AS Total_count
                                        FROM PRODUCT''')


class offerCouponForSH():
    def __init__(self, cnx, cursor, email, percentage=0.1):
        self.cnx=cnx
        self.cursor=cursor
        self.email=email
        self.percentage=percentage


    def offerCouponBasedOnSH(self):
        search_history=self.customerSearchHistCategories()

        item_cats_price = {}
        for order_num, group in search_history.dropna(subset=['Order_num']).groupby('Order_num'):
            item_cats_price[int(order_num)] = group[['Cat_name', 'Price']].values.tolist()

        for order, cat_price in item_cats_price.items():
            coupon_offered=self.offerCoupon(order, cat_price)

        if coupon_offered:
            print("Coupons successfully added.")
        else:
            print("No related coupons to be added.")

        self.cursor.commit()
        self.cursor.close()
        self.cnx.close()

        


    def customerSearchHistCategories(self):
        df=select_query_df(self.cursor, f'''SELECT O.Order_num, P.Cat_name, P.Price
                                            FROM SEARCH_HISTORY AS SH
                                            JOIN PRODUCT AS P ON SH.Prod_id=P.Prod_id
                                            JOIN ORDERS AS O ON O.Cust_email=SH.Cust_email
                                            WHERE SH.Cust_email = "{self.email}"''')
        df['Price'] = df['Price'].astype(float)
        return df[['Cat_name', 'Price', 'Order_num']]


    def offerCoupon(self, order, item_cats_price):
        coupons=[]
        for i in range(len(item_cats_price)):
            coupon=[order, item_cats_price[i][0], round(self.percentage*item_cats_price[i][1],2)]
            coupons.append(coupon)
            self.cursor.execute(f'''INSERT INTO COUPON (Order_num, Cat_name, Coupon_price) 
                                VALUES ({coupon[0]}, "{coupon[1]}", {coupon[2]})
                                ON DUPLICATE KEY UPDATE Coupon_price = VALUES(Coupon_price)''')
        return len(coupons)