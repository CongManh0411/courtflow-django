# Dự phòng driver PyMySQL trên Windows nếu không cài được mysqlclient (Rủi ro #7)
try:
    import MySQLdb  # noqa: F401
except ImportError:
    try:
        import pymysql

        pymysql.install_as_MySQLdb()
    except ImportError:
        pass
