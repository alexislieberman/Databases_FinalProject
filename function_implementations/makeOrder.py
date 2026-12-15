from methods import select_query_df
from shippingCalculations import shippingCalculation
from datetime import date

def to_strings(email_contents, text):
    email_contents.append(text)
    
class makeOrder():
    def __init__(self, cursor, cnx, order_num, tax_rate=0.04):
        self.cnx=cnx
        self.cursor=cursor
        self.order_num=order_num
        self.tax_rate=tax_rate
        self.email_contents=[]

    def make_order(self):
        email_df = select_query_df(self.cursor, f'''SELECT Cust_email FROM ORDERS 
                                                        WHERE Order_num={self.order_num}''')
        #check data is propogated
        if email_df.empty:
            print("ERROR: NO ORDERS IN DATABASE")
            return False, None, None

        self.cust_email= email_df['Cust_email'][0]

    #1. Check order fulfillment status
        if self.check_status():
            to_strings(self.email_contents, "Order already fulfilled")
            return False, self.cust_email, self.email_contents
        
    #2. Check quantities and invetory
        able_to_fulfill, items = self.check_inventory()
        for r in items.itertuples():
            to_strings(self.email_contents, f'''{r.Pname} (Prod {r.Prod_id}) x {r.Total_purchased}\n ({r.S_quantity}Small, {r.M_quantity}Med, {r.L_quantity}Large)''')
        
        if not able_to_fulfill:
            to_strings(self.email_contents, 'ERROR: Not enough inventory to make requested order:')
            self.cnx.rollback()
            return False, self.cust_email, self.email_contents
        
        self.items=items

    #3. Calculate subtotal
        self.subtotal = self.calc_subtotal()
        to_strings(self.email_contents, f'Subtotal: ${self.subtotal:.2f}')

    #4. Calculate tax=4%, shipping, coupons
        #tax:
        self.tax = self.calc_tax(self.subtotal)
        to_strings(self.email_contents, f'Tax: ${self.tax:.2f}')

        #shipping:
        self.shipping, self.dist = self.calc_shipping()
        if not self.shipping:
            to_strings(self.email_contents, "ERROR: Shipping has not been calculated, cannot make order.")
            self.cnx.rollback()
            return False, self.cust_email, self.email_contents
        to_strings(self.email_contents, f'Distance to zip: {self.dist:.2f}mi. \nShipping Price: ${self.shipping:.2f}. ')

        #coupons:
        self.coupon_price = self.calc_coupons()
        to_strings(self.email_contents, f'Coupons Value: ${self.coupon_price:.2f}')

    #5. Calculate total:
        self.total = self.calc_total()
        to_strings(self.email_contents, f'\nTotal: ${self.total:.2f}')

    #6. Check payment (all steps passed):
        payment_processed, self.card = self.check_payments()
        if not payment_processed:
            self.cnx.rollback()
            return False, self.cust_email, self.email_contents
        if self.card is not None:
            to_strings(self.email_contents, '\nCard accepted.')
            to_strings(self.email_contents, f"Num: {self.card['Card_num'][0]}")
            to_strings(self.email_contents, f"Exp: {self.card['Card_exp'][0]:%m-%Y}")

    #7. Decrement inventory
        self.decrement_inventory()

    #8. Commit changes, send email:
        self.update_status()
        self.cnx.commit()
        self.cursor.close()
        return True, self.cust_email, self.email_contents


    def check_status(self):
        status = select_query_df(self.cursor, f'''SELECT Order_status
                                                 FROM ORDERS
                                                 WHERE Order_num={self.order_num}''')
        return bool(status['Order_status'][0])

    
    def check_inventory(self):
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
        shipping=select_query_df(self.cursor, f'''SELECT Shipping_price, Shipping_dist
                                                FROM PRICE 
                                                WHERE Order_num={self.order_num}''')
        price, dist = shipping['Shipping_price'][0], shipping['Shipping_dist'][0]
        if price:
            price, dist = round(float(price), 2), round(float(dist),2)
        return price, dist

    def calc_coupons(self):
        #check for coupons
        val=0.0
        coupons = select_query_df(self.cursor, f'SELECT * FROM COUPON WHERE Cust_email="{self.cust_email}"')
        if len(coupons)==0:
            return val
        
        item_cats=[]
        for i in range(len(self.items)):
            item_cats.append(self.items['Cat_name'][i])

        matched = coupons[coupons['Cat_name'].isin(item_cats)]
        return round(matched['Coupon_price'].astype(float).sum(), 2)

    def calc_total(self):
        return max(0, round(self.subtotal + self.tax + self.shipping - self.coupon_price, 2))

    def check_payments(self):
        payments = select_query_df(self.cursor, f'SELECT * FROM PRICE WHERE Order_num={self.order_num}')
        if payments['Payment_type'][0] != 'credit_card':
            to_strings(self.email_contents, 'Payment type is not card. Must be processed through third party.')
            return True, None
        
        card = select_query_df(self.cursor, f'''SELECT O.Order_num, C.Email, CARD.Card_num, CARD.Card_exp
                                                FROM ORDERS AS O
                                                JOIN CUSTOMER AS C ON C.Email=O.Cust_email
                                                JOIN CARD ON C.Card_num=CARD.Card_num
                                                WHERE O.Order_num={self.order_num}''')
        if card.empty:
            to_strings(self.email_contents, "NO CARD FOUND")
            return False, None
        if len(str(card['Card_num'][0])) != 16:
            to_strings(self.email_contents, "ERROR: Card number not in correct format.")
            return False, None
        if date.today() > card['Card_exp'][0]:
            to_strings(self.email_contents, "ERROR: Card is expired.")
            return False, None

        return True, card



    def decrement_inventory(self):
        df = self.quantities_df
        for i in range(len(df)):
            self.cursor.execute(f'''UPDATE PRODUCT
                                SET Small_count = Small_count - {int(df['S_quantity'][i])},
                                    Med_count   = Med_count   - {int(df['M_quantity'][i])},
                                    Large_count = Large_count - {int(df['L_quantity'][i])}
                                WHERE Prod_id = "{df['Prod_id'][i].item()}"''')

        self.quantities_df = select_query_df(self.cursor, f'''SELECT CO.Order_num, CO.Prod_id, 
                                                                CO.S_quantity, CO.M_quantity, CO.L_quantity,
                                                                P.Small_count, P.Med_count, P.Large_count, P.Price
                                                            FROM CONSISTS_OF AS CO
                                                            JOIN PRODUCT AS P ON CO.Prod_id = P.Prod_id
                                                            WHERE CO.Order_num = {self.order_num}''')
    def update_status(self):
        self.cursor.execute(f'''UPDATE ORDERS
                                SET Order_status=1
                                WHERE Order_num={self.order_num}''')
