from methods import select_query_df

class offerCouponForSH():
    def __init__(self, cnx, cursor, email, percentage=0.1):
        self.cnx=cnx
        self.cursor=cursor
        self.email=email
        self.percentage=percentage


    def offerCouponBasedOnSearch(self):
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

        self.cnx.commit()
        self.cursor.close()
        return coupon_offered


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
        return coupons