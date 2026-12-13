import pandas as pd

def select_query_df(cursor, query):
    cursor.execute(query)
    cols = [d[0] for d in cursor.description]
    return pd.DataFrame(cursor.fetchall(), columns=cols)

def checkInventory(cursor):
    return select_query_df(cursor, f'''SELECT Pname, Prod_id, Small_count, Med_count, Large_count, 
                                            Small_count+Med_count+Large_count AS Total_count
                                        FROM PRODUCT''')
