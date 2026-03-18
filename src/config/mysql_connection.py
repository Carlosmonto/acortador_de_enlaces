import pymysql

def get_mysql_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='carlos1999',
        database='acortador_de_enlaces',
        cursorclass=pymysql.cursors.DictCursor
    )