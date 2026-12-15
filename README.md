# Databases_FinalProject

ShippingCalculations must be ran for each order. It is calculated based on order size and distance to zipcode from 65201 (must import pgeocode)

offerCoupons looks at search history and offers coupons based on a percentage to specific categories

MakeOrder looks at all elements of an order: 
    #1. Check order fulfillment status
    #2. Check quantities and inventory
    #3. Calculate subtotal
    #4. Calculate tax=4%, shipping, coupons
        #tax
        #shipping
        #coupons
    #5. Calculate total
    #6. Check payment (all steps passed)
    #7. Decrement inventory
    #8. Commit changes, send email


AI-GENERATED UI:
The UI does no business logic. It collects inputs, calls your classes exactly
as written, and shows whatever they print and return (or the traceback).

    Calc Shipping -> shippingCalculation(cnx, cursor, order_num).calc_shipping()
    Process Order -> makeOrder(cursor, cnx, order_num).make_order()
    Coupons       -> offerCouponForSH(cnx, cursor, email, percentage).offerCouponBasedOnSearch()

Run from the folder holding makeOrder.py, shippingCalculations.py,
offerCoupon.py and methods.py: 
    pip install --upgrade mysql-connector-python pandas pgeocode
    python shopping_ui_mysql.py
