import socket
import json
import tkinter as tk
from tkinter import messagebox, Toplevel, simpledialog, ttk
from PIL import Image, ImageTk 
import os
import webbrowser # Để mở trailer

HOST = '127.0.0.1'
PORT = 65432

# --- BẢNG MÀU DARK THEME ---
COLOR_BG = "#141414"           
COLOR_CARD = "#1f1f1f"         
COLOR_ACCENT = "#E50914"       
COLOR_HOVER = "#b00710"        
COLOR_TEXT = "#FFFFFF"         
COLOR_TEXT_SUB = "#B3B3B3"     
COLOR_VIP = "#DBA506"          

class CinemaClient:
    def __init__(self, root):
        self.root = root
        self.root.title("CGV CINEMA PREMIUM")
        self.root.geometry("1200x850")
        self.root.configure(bg=COLOR_BG)
        
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.client_socket.connect((HOST, PORT))
        except:
            messagebox.showerror("Lỗi", "Không kết nối được Server!")
            root.destroy()
            return

        self.username = None
        self.is_admin = 0
        self.movies_data = {}

        self.show_login_screen()

    def send_request(self, data):
        try:
            self.client_socket.sendall(json.dumps(data).encode('utf-8'))
            return json.loads(self.client_socket.recv(8192).decode('utf-8'))
        except: return {}

    # --- HÀM TẠO NÚT ĐẸP ---
    def create_button(self, parent, text, cmd, bg=COLOR_ACCENT, width=15, font=("Helvetica", 10, "bold")):
        btn = tk.Button(parent, text=text, bg=bg, fg="white", font=font, 
                        relief="flat", activebackground=COLOR_HOVER, activeforeground="white",
                        cursor="hand2", command=cmd, width=width, pady=8)
        btn.bind("<Enter>", lambda e: btn.config(bg=COLOR_HOVER if bg == COLOR_ACCENT else "#666"))
        btn.bind("<Leave>", lambda e: btn.config(bg=bg))
        return btn

    # --- 1. MÀN HÌNH LOGIN ---
    def show_login_screen(self):
        self.clear_window()
        bg_frame = tk.Frame(self.root, bg=COLOR_BG)
        bg_frame.pack(fill=tk.BOTH, expand=True)

        login_frame = tk.Frame(bg_frame, bg="black", padx=60, pady=60)
        login_frame.place(relx=0.5, rely=0.5, anchor="center")
        
        tk.Frame(login_frame, bg=COLOR_ACCENT, height=2).pack(fill=tk.X, pady=(0, 20)) # Line đỏ
        tk.Label(login_frame, text="ĐĂNG NHẬP", font=("Helvetica", 24, "bold"), fg=COLOR_TEXT, bg="black").pack(pady=(0, 30))

        tk.Label(login_frame, text="Tài khoản", font=("Arial", 10), fg=COLOR_TEXT_SUB, bg="black").pack(anchor="w")
        entry_user = tk.Entry(login_frame, width=35, font=("Arial", 12), bg="#333", fg="white", relief="flat")
        entry_user.pack(pady=(5, 20), ipady=5)

        tk.Label(login_frame, text="Mật khẩu", font=("Arial", 10), fg=COLOR_TEXT_SUB, bg="black").pack(anchor="w")
        entry_pwd = tk.Entry(login_frame, show="•", width=35, font=("Arial", 12), bg="#333", fg="white", relief="flat")
        entry_pwd.pack(pady=(5, 30), ipady=5)

        def login():
            u, p = entry_user.get(), entry_pwd.get()
            resp = self.send_request({'command': 'LOGIN', 'username': u, 'password': p})
            if resp.get('status') == 'success':
                self.username = u
                self.is_admin = resp.get('is_admin', 0)
                self.show_main_interface()
            else:
                messagebox.showerror("Lỗi", resp.get('message'))

        def register():
            u, p = entry_user.get(), entry_pwd.get()
            if not u or not p: return
            resp = self.send_request({'command': 'REGISTER', 'username': u, 'password': p})
            messagebox.showinfo("Thông báo", resp.get('message'))

        self.create_button(login_frame, "ĐĂNG NHẬP", login, width=30).pack(pady=5)
        tk.Button(login_frame, text="Đăng ký tài khoản mới", bg="black", fg="#999", 
                  relief="flat", cursor="hand2", font=("Arial", 9, "underline"), command=register).pack(pady=10)

    # --- 2. GIAO DIỆN CHÍNH (Có nút Trailer & Admin) ---
    def show_main_interface(self):
        self.clear_window()
        
        # Header
        header = tk.Frame(self.root, bg="black", height=70, padx=20)
        header.pack(fill=tk.X)
        tk.Label(header, text="CGV CINEMAS", font=("Impact", 28), fg=COLOR_ACCENT, bg="black").pack(side=tk.LEFT)
        
        user_panel = tk.Frame(header, bg="black")
        user_panel.pack(side=tk.RIGHT)
        tk.Label(user_panel, text=f"Hi, {self.username}", font=("Arial", 12, "bold"), fg="white", bg="black").pack(side=tk.LEFT, padx=15)
        
        # [QUAN TRỌNG] Nút ADMIN
        if self.is_admin:
            self.create_button(user_panel, "👑 QUẢN LÝ", self.show_all_history, bg=COLOR_VIP, width=12).pack(side=tk.LEFT, padx=5)
            tk.Button(user_panel, text="+ THÊM PHIM", bg="#333", fg="white", font=("Arial", 9, "bold"), relief="flat", command=self.admin_add_movie).pack(side=tk.LEFT, padx=5)

        tk.Button(user_panel, text="LỊCH SỬ", bg="#333", fg="white", font=("Arial", 9), relief="flat", command=self.show_my_history).pack(side=tk.LEFT, padx=5)
        tk.Button(user_panel, text="LOGOUT", bg=COLOR_ACCENT, fg="white", font=("Arial", 9, "bold"), relief="flat", command=self.show_login_screen).pack(side=tk.LEFT, padx=5)

        tk.Frame(self.root, bg="#333", height=1).pack(fill=tk.X) # Line

        # Grid Phim
        container = tk.Frame(self.root, bg=COLOR_BG)
        container.pack(fill=tk.BOTH, expand=True, padx=40, pady=30)
        self.movie_grid = tk.Frame(container, bg=COLOR_BG)
        self.movie_grid.pack(fill=tk.BOTH, expand=True)
        self.load_movies()

    def load_movies(self):
        for w in self.movie_grid.winfo_children(): w.destroy()
        resp = self.send_request({'command': 'GET_MOVIES'})
        self.movies_data = resp.get('data', {})
        
        r, c = 0, 0
        for m_id, info in self.movies_data.items():
            self.create_movie_card(m_id, info, r, c)
            c += 1
            if c >= 4: c=0; r+=1

    def create_movie_card(self, m_id, info, r, c):
        card = tk.Frame(self.movie_grid, bg=COLOR_CARD, padx=10, pady=10)
        card.grid(row=r, column=c, padx=15, pady=15, sticky="nsew")
        
        # Poster
        try:
            path = os.path.join(os.path.dirname(os.path.abspath(__file__)), info['poster'])
            if os.path.exists(path):
                img = ImageTk.PhotoImage(Image.open(path).resize((180, 270)))
                lbl = tk.Label(card, image=img, bg=COLOR_CARD); lbl.image = img
                lbl.pack()
            else: tk.Label(card, text="NO POSTER", width=22, height=16, bg="#000", fg="#555").pack()
        except: pass

        tk.Label(card, text=info['title'].upper(), font=("Arial", 11, "bold"), fg="white", bg=COLOR_CARD, wraplength=180).pack(pady=(10, 5))
        tk.Label(card, text=f"{info['price']:,} đ", font=("Arial", 12, "bold"), fg=COLOR_VIP, bg=COLOR_CARD).pack(pady=5)

        # [QUAN TRỌNG] Nút Trailer & Đặt vé
        btn_row = tk.Frame(card, bg=COLOR_CARD)
        btn_row.pack(pady=10)

        if info.get('trailer'):
            tk.Button(btn_row, text="▶ Trailer", font=("Arial", 9), bg="#333", fg="white", relief="flat",
                      command=lambda: webbrowser.open(info['trailer'])).pack(side=tk.LEFT, padx=5)

        self.create_button(btn_row, "ĐẶT VÉ", lambda: self.open_booking(m_id), width=10, font=("Arial", 9, "bold")).pack(side=tk.LEFT)

    # --- 3. ĐẶT VÉ (Màn hình 3D) ---
    def open_booking(self, m_id):
        curr_movie = self.movies_data[m_id]
        bw = Toplevel(self.root)
        bw.title(f"BOOKING: {curr_movie['title']}")
        bw.geometry("1100x700")
        bw.configure(bg=COLOR_BG)

        main = tk.Frame(bw, bg=COLOR_BG); main.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        left = tk.Frame(main, bg=COLOR_BG); left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Màn hình chiếu 3D
        cv = tk.Canvas(left, width=600, height=80, bg=COLOR_BG, highlightthickness=0)
        cv.pack(pady=(0, 30))
        cv.create_polygon(50, 10, 550, 10, 500, 70, 100, 70, fill="#333", outline="#555")
        cv.create_text(300, 40, text="MÀN HÌNH / SCREEN", fill="white", font=("Arial", 10, "bold"))

        seat_container = tk.Frame(left, bg=COLOR_BG); seat_container.pack()
        
        # Sidebar phải
        right = tk.Frame(main, bg="#1a1a1a", width=350, padx=20, pady=20)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(20, 0)); right.pack_propagate(False)
        
        tk.Label(right, text=curr_movie['title'], font=("Helvetica", 18, "bold"), fg="white", bg="#1a1a1a", wraplength=300, justify="left").pack(anchor="w")
        
        self.var_pop = tk.IntVar(); self.var_wat = tk.IntVar()
        tk.Checkbutton(right, text="Bắp (50k)", variable=self.var_pop, bg="#1a1a1a", fg="white", selectcolor="#333", font=("Arial", 11)).pack(anchor="w", pady=10)
        tk.Checkbutton(right, text="Nước (20k)", variable=self.var_wat, bg="#1a1a1a", fg="white", selectcolor="#333", font=("Arial", 11)).pack(anchor="w", pady=5)

        self.selected_seat = tk.IntVar(value=-1)

        def refresh_seats():
            for w in seat_container.winfo_children(): w.destroy()
            resp = self.send_request({'command': 'GET_SEATS', 'movie_id': m_id})
            seats = resp.get('seats', [])
            for i, st in enumerate(seats):
                r, c = divmod(i, 5)
                is_vip = r >= 2
                bg_col = COLOR_VIP if is_vip else "white"
                fg_col = "black"
                
                if st == 1:
                    tk.Label(seat_container, text="X", bg="#333", fg="#555", width=6, height=3, relief="flat").grid(row=r, column=c, padx=6, pady=6)
                else:
                    tk.Radiobutton(seat_container, text=f"{i+1}", variable=self.selected_seat, value=i, 
                                   indicatoron=0, width=6, height=3, bg=bg_col, fg=fg_col, selectcolor=COLOR_ACCENT).grid(row=r, column=c, padx=6, pady=6)

        def confirm_pay():
            idx = self.selected_seat.get()
            if idx == -1: return messagebox.showwarning("!", "Chọn ghế!")
            is_vip = (idx // 5) >= 2
            total = curr_movie['price'] + (20000 if is_vip else 0) + (50000*self.var_pop.get()) + (20000*self.var_wat.get())
            
            resp = self.send_request({'command': 'BOOK_SEAT', 'movie_id': m_id, 'seat_index': idx, 'username': self.username, 'pop': self.var_pop.get(), 'water': self.var_wat.get(), 'total': total})
            if resp['status'] == 'success':
                try:
                    with open(f"ticket_{self.username}_{m_id}.txt", "w", encoding="utf-8") as f:
                        f.write(f"VÉ PHIM CGV\nPhim: {curr_movie['title']}\nGhế: {idx+1}\nTổng: {total:,} đ")
                except: pass
                messagebox.showinfo("Thành công", f"Đã thanh toán: {total:,} đ")
                bw.destroy()
            else: messagebox.showerror("Lỗi", resp['message']); refresh_seats()

        self.create_button(right, "THANH TOÁN", confirm_pay, width=20, font=("Arial", 12, "bold")).pack(side=tk.BOTTOM)
        refresh_seats()

    # --- 4. TÍNH NĂNG ADMIN MỚI (Bảng quản lý) ---
    def show_all_history(self):
        resp = self.send_request({'command': 'GET_ALL_HISTORY'})
        data = resp.get('data', [])

        win = Toplevel(self.root)
        win.title("ADMIN DASHBOARD")
        win.geometry("900x500")
        
        tk.Label(win, text="DANH SÁCH VÉ TOÀN HỆ THỐNG", font=("Arial", 14, "bold"), fg=COLOR_ACCENT).pack(pady=10)

        # Bảng Treeview
        cols = ("ID", "User", "Phim", "Ghế", "Giá")
        tree = ttk.Treeview(win, columns=cols, show='headings', height=15)
        tree.heading("ID", text="#"); tree.column("ID", width=50, anchor="center")
        tree.heading("User", text="Khách hàng"); tree.column("User", width=150)
        tree.heading("Phim", text="Tên Phim"); tree.column("Phim", width=300)
        tree.heading("Ghế", text="Ghế"); tree.column("Ghế", width=80, anchor="center")
        tree.heading("Giá", text="Tổng tiền"); tree.column("Giá", width=150, anchor="e")
        tree.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        total = 0
        for i in data:
            tree.insert("", tk.END, values=(i['id'], i['user'], i['title'], i['seat']+1, f"{i['price']:,}"))
            total += i['price']
            
        tk.Label(win, text=f"TỔNG DOANH THU: {total:,} VNĐ", font=("Arial", 12, "bold"), fg="red").pack(pady=10)

    # --- CÁC HÀM PHỤ ---
    def show_my_history(self):
        resp = self.send_request({'command': 'GET_HISTORY', 'username': self.username})
        win = Toplevel(self.root)
        win.title("Vé của tôi"); win.geometry("500x400")
        lb = tk.Listbox(win, font=("Courier", 10), width=60); lb.pack(padx=20, pady=20)
        for i in resp.get('data', []): lb.insert(tk.END, f"{i['title']} | Ghế {i['seat']+1} | {i['price']:,} đ")

    def admin_add_movie(self):
        t = simpledialog.askstring("Admin", "Tên phim:")
        if t: self.send_request({'command': 'ADD_MOVIE', 'title': t, 'price': 100000, 'time': '20:00', 'room': 'New', 'poster': '', 'trailer': ''}); self.load_movies()

    def clear_window(self):
        for w in self.root.winfo_children(): w.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = CinemaClient(root)
    root.mainloop()