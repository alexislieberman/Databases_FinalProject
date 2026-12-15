from methods import select_query_df

class offerCouponForSH():
    def __init__(self, cnx, cursor, email, percentage=0.1):
        self.cnx=cnx
        self.cursor=cursor
        self.email=email
        self.percentage=percentage


    def offerCouponBasedOnSearch(self):
        search_history=self.customerSearchHistCategories()
        if search_history is False:
            return

        # one coupon per searched category, based on most expensive item
        cat_price = (search_history.groupby('Cat_name')['Price']
                            .max().reset_index().values.tolist())

        coupons_offered = self.offerCoupon(cat_price)
        if len(coupons_offered)>0:
            print("Coupons successfully added.")
        else:
            print("No related coupons to be added.")

        self.cnx.commit()
        self.cursor.close()
        return coupons_offered


    def customerSearchHistCategories(self):
        df=select_query_df(self.cursor, f'''SELECT SH.Prod_id, P.Cat_name, P.Price
                                            FROM SEARCH_HISTORY AS SH
                                            JOIN PRODUCT AS P ON SH.Prod_id=P.Prod_id
                                            WHERE SH.Cust_email = "{self.email}"''')
        if df.empty:
            print("EMAIL NOT FOUND")
            return False
        df['Price'] = df['Price'].astype(float)
        return df[['Cat_name', 'Price', 'Prod_id']]


    def offerCoupon(self, item_cats_price):
        coupons=[]
        for cat, price in item_cats_price:
            value = round(self.percentage * price, 2)
            coupons.append([self.email, cat, value])
            self.cursor.execute(f'''INSERT INTO COUPON (Cust_email, Cat_name, Coupon_price) 
                                    VALUES ("{self.email}", "{cat}", {value})
                                    ON DUPLICATE KEY UPDATE Coupon_price = VALUES(Coupon_price)''')
        return coupons