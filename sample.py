import pandas as pd
from pathlib import Path
p=Path('input')
def save(name,cols,rows):
    pd.DataFrame(rows,columns=cols.split()).to_csv(p/(name+'.csv'),index=False)
r=range(1,41)
cities=['Chennai','Hyderabad','Bengaluru','Pune']
save('customers','customer_id customer_name email city registration_date',[(i,'Customer '+str(i),f'user{i}@example.org',cities[i%4],'2025-03-01') for i in r])
save('stores','store_id store_name city region',[(i,['Web','Mobile','Outlet'][i%3]+str(i),cities[i%4],'West' if i%4==3 else 'South') for i in r])
save('products','product_id product_name category standard_price active_flag',[(i,['Tea','Soap','Rice'][i%3]+str(i),['food','Care','Food'][i%3],50+i,int(i!=40)) for i in r])
cols='order_id order_date customer_id product_id quantity unit_price discount store_id'
def row(i):
    k=(i-1)%40+1
    return [f'O{i}',f'2026-12-{i%23+1:02}',k,k,1+i%4,50+k,5,k]
a=[row(i) for i in r]
for i,j,v in [(0,4,'three'),(1,1,'bad'),(2,3,99),(3,0,'O5'),(5,6,999),(6,2,'')]:
    a[i][j]=v
save('sales_orders',cols,a)
save('batch2',cols,[row(i) for i in range(21,61)])
save('missing',cols.replace(' discount',''),[x[:6]+x[7:] for x in a])
save('clean',cols,[row(i) for i in range(81,120)])
