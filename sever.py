import socket
import threading
import json
import sqlite3

HOST = '127.0.0.1'
PORT = 65432
DB_NAME = "cinema.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    # Bảng Users
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT, is_admin INTEGER)''')
    # Bảng Movies
    c.execute('''CREATE TABLE IF NOT EXISTS movies 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, price INTEGER, 
                  time TEXT, room TEXT, poster TEXT, trailer TEXT)''')
    # Bảng Bookings
    c.execute('''CREATE TABLE IF NOT EXISTS bookings 
                 (id INTEGER PRIMARY KEY AUTOINCREMENT, user TEXT, movie_id INTEGER, 
                  seat_index INTEGER, combo_pop INTEGER, combo_water INTEGER, total_price INTEGER)''')
    
    # Tạo Admin và User mẫu
    c.execute("SELECT count(*) FROM users")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO users VALUES ('admin', '123', 1)")
        c.execute("INSERT INTO users VALUES ('khach', '123', 0)")
        
    # Tạo Phim mẫu (Có link trailer)
    c.execute("SELECT count(*) FROM movies")
    if c.fetchone()[0] == 0:
        c.execute("INSERT INTO movies (title, price, time, room, poster, trailer) VALUES (?,?,?,?,?,?)",
                  ("Mai (2024)", 100000, "18:00", "Rạp 1", "mai.jpg", "https://www.youtube.com/watch?v=link1"))
        c.execute("INSERT INTO movies (title, price, time, room, poster, trailer) VALUES (?,?,?,?,?,?)",
                  ("Đào, Phở và Piano", 80000, "20:00", "Rạp 2", "dao.png", "https://www.youtube.com/watch?v=link2"))
        
    conn.commit()
    conn.close()
    print("Database ready.")

def handle_client(conn, addr):
    print(f"Connected: {addr}")
    try:
        while True:
            data = conn.recv(8192) # Tăng buffer để nhận dữ liệu lớn
            if not data: break
            
            req = json.loads(data.decode('utf-8'))
            cmd = req.get('command')
            resp = {'status': 'fail', 'message': 'Unknown'}
            
            db = sqlite3.connect(DB_NAME)
            c = db.cursor()

            if cmd == 'LOGIN':
                c.execute("SELECT is_admin FROM users WHERE username=? AND password=?", (req['username'], req['password']))
                row = c.fetchone()
                if row: resp = {'status': 'success', 'is_admin': row[0]}
                else: resp = {'status': 'fail', 'message': 'Sai thông tin!'}

            elif cmd == 'REGISTER':
                try:
                    c.execute("INSERT INTO users VALUES (?, ?, 0)", (req['username'], req['password']))
                    db.commit()
                    resp = {'status': 'success', 'message': 'Đăng ký thành công!'}
                except: resp = {'status': 'fail', 'message': 'Tài khoản đã tồn tại!'}

            elif cmd == 'GET_MOVIES':
                c.execute("SELECT * FROM movies")
                movies = [dict(zip([d[0] for d in c.description], row)) for row in c.fetchall()]
                resp = {'status': 'success', 'data': {str(m['id']): m for m in movies}}

            elif cmd == 'GET_SEATS':
                c.execute("SELECT seat_index FROM bookings WHERE movie_id=?", (req['movie_id'],))
                taken = [r[0] for r in c.fetchall()]
                seats = [1 if i in taken else 0 for i in range(20)]
                resp = {'status': 'success', 'seats': seats}

            elif cmd == 'BOOK_SEAT':
                c.execute("SELECT * FROM bookings WHERE movie_id=? AND seat_index=?", (req['movie_id'], req['seat_index']))
                if c.fetchone():
                    resp = {'status': 'fail', 'message': 'Ghế đã bị đặt!'}
                else:
                    c.execute("INSERT INTO bookings (user, movie_id, seat_index, combo_pop, combo_water, total_price) VALUES (?,?,?,?,?,?)",
                              (req['username'], req['movie_id'], req['seat_index'], req['pop'], req['water'], req['total']))
                    db.commit()
                    resp = {'status': 'success', 'message': 'Thành công!'}

            elif cmd == 'GET_HISTORY': # Lịch sử cá nhân
                c.execute('''SELECT b.id, m.title, b.seat_index, b.total_price 
                             FROM bookings b JOIN movies m ON b.movie_id = m.id 
                             WHERE b.user=? ORDER BY b.id DESC''', (req['username'],))
                data = [{'title': r[1], 'seat': r[2], 'price': r[3]} for r in c.fetchall()]
                resp = {'status': 'success', 'data': data}

            elif cmd == 'GET_ALL_HISTORY': # [MỚI] Admin xem tất cả
                c.execute('''SELECT b.id, b.user, m.title, b.seat_index, b.total_price 
                             FROM bookings b JOIN movies m ON b.movie_id = m.id 
                             ORDER BY b.id DESC''')
                data = [{'id': r[0], 'user': r[1], 'title': r[2], 'seat': r[3], 'price': r[4]} for r in c.fetchall()]
                resp = {'status': 'success', 'data': data}

            elif cmd == 'ADD_MOVIE':
                c.execute("INSERT INTO movies (title, price, time, room, poster, trailer) VALUES (?,?,?,?,?,?)",
                          (req['title'], req['price'], req['time'], req['room'], req['poster'], req['trailer']))
                db.commit()
                resp = {'status': 'success'}

            db.close()
            conn.sendall(json.dumps(resp).encode('utf-8'))
    except Exception as e: print(e)
    finally: conn.close()

if __name__ == "__main__":
    init_db()
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen()
    print("Server (Ultimate Version) is running...")
    while True:
        conn, addr = server.accept()
        threading.Thread(target=handle_client, args=(conn, addr)).start()