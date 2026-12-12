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
        #print(text)
        self.email_contents.append(text)
    
    def make_order(self):
        try:
        #1. Check quantities and invetory
            able_to, items = self.check_quantities_v_inventory()
            if not able_to:
                self.to_strings_print('ERROR: Not enough inventory to make requested order.')
                self.log_items(items)
                self.cnx.rollback()
                return False
            else:
                self.to_strings_print("Enough inventory!")
                self.log_items(items)

        #2. Calculate subtotal
            subtotal = self.calc_subtotal()
            self.to_strings_print(f'Subtotal: {subtotal}')

        #3. Calculate tax=4%, shipping, coupons
            #tax:
            tax = self.calc_tax(subtotal)
            self.to_strings_print(f'Tax: ${tax}')

            #shipping:
            shipping, dist = self.calc_shipping()
            if not shipping:
                self.to_strings_print("ERROR: Zipcode not found.")
                self.cnx.rollback()
                return False

            
            self.to_strings_print(f'Distance to zip: {dist} miles, Shipping Price: ${shipping}')

            #coupons:
            coupon_price = self.calc_coupons()
            self.to_strings_print(f'Coupon Price: ${coupon_price}')

        #4. Check payment, get customer email (all steps passed):
            payment_processed, card, cust_email = self.check_payments()
            if not payment_processed:
                self.cnx.rollback()
                return False
            if card is not None:
                self.to_strings_print('Card accepted.')
                self.to_strings_print([card['Card_num'][0], card['Card_exp'][0]])

        #5. Calculate total:
            total=self.calc_total_update_price(subtotal, tax, shipping, coupon_price)
            self.to_strings_print(f'Total: ${total}')

        #6. Decrement inventory
            self.decrement_inventory()

        #7. Commit changes, send email:
            self.cnx.commit()
            return cust_email, self.email_contents
        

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
        items = select_query_df(self.cursor, f'''SELECT P.Pname, CO.Prod_id, CO.S_quantity+CO.M_quantity+CO.L_quantity AS Total_purchased
                                                    FROM ORDERS AS O 
                                                    JOIN CONSISTS_OF AS CO 
                                                    ON  CO.Order_num=O.Order_num
                                                    JOIN PRODUCT AS P
                                                    ON P.Prod_id=CO.Prod_id
                                                    JOIN CATEGORY AS C
                                                    ON C.Cat_name=P.Cat_name
                                                    WHERE O.Order_num={self.order_num}''')
        df = self.quantities_df

        if df.empty:
            return False, items
    
        for i in range(len(df)):
            if (df['Small_count'][i] < df['S_quantity'][i] or
                df['Med_count'][i] < df['M_quantity'][i] or
                df['Large_count'][i] < df['L_quantity'][i]):
                return False, items
            return True, items

    def log_items(self, items):
        for r in items.itertuples():
            self.to_strings_print(f"{r.Pname} (Prod {r.Prod_id}) x {r.Total_purchased}")
        print('\n')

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
        return shipping, dist

    def calc_coupons(self):
        #check for coupons
        coupons = select_query_df(self.cursor, f'SELECT * FROM COUPON WHERE Order_num={self.order_num}')
        if len(coupons) > 0:
            return float(coupons['Coupon_price'][0])
        return 0

    def calc_total_update_price(self, subtotal, tax, shipping, coupon_price):
        total = subtotal + tax + shipping - coupon_price
        self.cursor.execute(f'UPDATE PRICE SET Total={total} WHERE Order_num={self.order_num}')
        return total

    def check_payments(self):
        payments = select_query_df(self.cursor, f'SELECT * FROM PRICE WHERE Order_num={self.order_num}')
        cust_email = select_query_df(self.cursor, f'SELECT Cust_email FROM ORDERS WHERE Order_num={self.order_num}')['Cust_email'][0]

        if payments['Payment_type'][0] != 'credit_card':
            self.to_strings_print('Payment type is not card. Must be processed through third party.')
            return True, None, cust_email
        
        card = select_query_df(self.cursor, f'''SELECT O.Order_num, C.Email, CARD.Card_num, CARD.Card_exp
                                                FROM ORDERS AS O
                                                JOIN CUSTOMER AS C ON C.Email=O.Cust_email
                                                JOIN CARD ON C.Card_num=CARD.Card_num
                                                WHERE O.Order_num={self.order_num}''')
        if len(str(card['Card_num'][0])) != 16:
            self.to_strings_print("ERROR: Card number not in correct format.")
            return False, None, None
        if date.today() > card['Card_exp'][0]:
            self.to_strings_print("ERROR: Card is expired.")
            return False, None, None

        return True, card, cust_email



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

        




