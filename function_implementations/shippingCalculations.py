from methods import select_query_df
import pgeocode



class shippingCalculation():
    def __init__(self, cnx, cursor, order_num, ship_from='65201'):
        self.cnx=cnx
        self.cursor=cursor
        self.order_num=order_num
        self.ship_from=ship_from


    def calc_shipping(self):
        if self.check_status():
            print("Order already fulfilled")
            return None, None
        distance, cost = self.find_distance_cost()
        if cost is None:
            return distance, cost
        self.cost = round(self.add_size_bonus(cost),2)
        self.cursor.execute(f'''UPDATE PRICE 
                                SET Shipping_price={self.cost}, Shipping_dist={distance} 
                                WHERE Order_num={self.order_num}''')
        self.cnx.commit()
        self.cursor.close()
        return self.cost, round(distance,2)

    def check_status(self):
        status = select_query_df(self.cursor, f'''SELECT Order_status
                                                 FROM ORDERS
                                                 WHERE Order_num={self.order_num}''')

        if status.empty:
            print("order not found.")
            return True
        return bool(status['Order_status'][0])

    def find_distance_cost(self):
        #       dist        cost
        edges = {25    :    5,
                100    :    10,
                200    :    20,
                500    :    30,
                1000   :    50,
                10000  :    100}
        
        zipcode = select_query_df(self.cursor, f'''SELECT Order_num, Cust_email, Zipcode
                                                    FROM ORDERS AS O 
                                                    JOIN CUSTOMER AS C ON C.Email=O.Cust_email
                                                    WHERE Order_num={self.order_num}''')['Zipcode'][0]
        #calculate distance to shipping location
        dist = pgeocode.GeoDistance('US').query_postal_code(str(zipcode), self.ship_from) * 0.6213712 #convert km to miles
        cost=None
        for distance, price in edges.items():
            if dist<distance:
                cost=price
                break
        if cost==0:
            print('ERROR: ZIPCODE not found. Please ship elsewhere')
            return None, None
        return round(dist,2), round(cost,2)


    def add_size_bonus(self, cost):
        order_count = select_query_df(self.cursor, f'''SELECT Num_items
                                                    FROM ORDERS
                                                    WHERE Order_num={self.order_num}''')
        if order_count['Num_items'][0]>5:
            cost *= 2 #twice the shipping cost for an order over 5 items
        
        order_size = select_query_df(self.cursor, f'''SELECT L_quantity, M_quantity, S_quantity
                                                      FROM CONSISTS_OF
                                                      WHERE Order_num={self.order_num}''')
        initial=cost
        for i in range(len(order_size)):
            initial +=  cost*order_size['L_quantity'][i]*0.05  #0.05 bonus
            initial +=  cost*order_size['M_quantity'][i]*0.025 #0.025 bonus
            initial +=  cost*order_size['S_quantity'][i]*0.01  #0.01 bonus

        return initial
        

        