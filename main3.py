import sqlite3
import hashlib
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

DB_FILE = "library.db"
GRACE_DAYS = 14
FINE_PER_DAY = 0.10  # 10 bani = 0.10 RON / zi

current_user_id = None

root = tk.Tk()
root.title("Biblioteca Virtuală")
root.geometry("860x620")
root.minsize(780, 560)

entry_user = None
entry_pass = None
entry_search = None
entry_title = None
entry_author = None
entry_isbn = None
entry_copies = None
books_table = None
loans_table = None


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = connect()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS books (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        author TEXT NOT NULL,
        isbn TEXT UNIQUE NOT NULL CHECK (isbn GLOB '[0-9][0-9][0-9][0-9]'),
        total_copies INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS loans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        borrow_date TEXT NOT NULL,
        return_date TEXT,
        late_fee REAL NOT NULL DEFAULT 0.0,
        returned INTEGER NOT NULL DEFAULT 0
    );
    """)

    # Migrare usoara daca baza veche exista fara coloanele noi
    cols = [row["name"] for row in conn.execute("PRAGMA table_info(loans)").fetchall()]
    if "return_date" not in cols:
        conn.execute("ALTER TABLE loans ADD COLUMN return_date TEXT")
    if "late_fee" not in cols:
        conn.execute("ALTER TABLE loans ADD COLUMN late_fee REAL NOT NULL DEFAULT 0.0")

    rezultat = conn.execute("SELECT COUNT(*) FROM books").fetchone()
    if rezultat[0] == 0:
        conn.executemany(
            "INSERT INTO books(title, author, isbn, total_copies) VALUES(?, ?, ?, ?)",
            [
                ("Realism Capitalist", "Mark Fisher", "1001", 3),
                ("1984", "George Orwell", "1002", 2),
                ("Ceausescu si enigmele din muntii Buzaului", "V.I. Musceleanu, Emil Strainu", "1003", 1),
            ],
        )
    conn.commit()
    conn.close()


def parse_borrow_date(date_str: str) -> datetime:
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return datetime.now()


def calculate_penalty(borrow_date_str: str, end_dt: datetime | None = None):
    """Returneaza (zile_intarziere, penalizare_lei)."""
    start_dt = parse_borrow_date(borrow_date_str)
    ref_dt = end_dt if end_dt is not None else datetime.now()
    elapsed_days = max(0, (ref_dt - start_dt).days)
    overdue_days = max(0, elapsed_days - GRACE_DAYS)
    penalty = round(overdue_days * FINE_PER_DAY, 2)
    return overdue_days, penalty


def clear_window():
    for element in root.winfo_children():
        element.destroy()


def show_login():
    global entry_user, entry_pass, current_user_id
    current_user_id = None
    clear_window()

    frame = tk.Frame(root, padx=20, pady=20)
    frame.place(relx=0.5, rely=0.5, anchor="center")

    tk.Label(frame, text="Biblioteca Virtuală", font=("Arial", 18, "bold")).pack(pady=(0, 15))
    tk.Label(
        frame,
        text=f"Termen de returnare: {GRACE_DAYS} zile | Penalizare întârziere: {FINE_PER_DAY:.2f} lei/zi",
        font=("Arial", 9),
        fg="#444444",
    ).pack(pady=(0, 15))

    tk.Label(frame, text="Username:", font=("Arial", 10)).pack(anchor="w")
    entry_user = tk.Entry(frame, width=30, font=("Arial", 10))
    entry_user.pack(pady=(2, 10))
    entry_user.focus_set()

    tk.Label(frame, text="Password:", font=("Arial", 10)).pack(anchor="w")
    entry_pass = tk.Entry(frame, width=30, show="*", font=("Arial", 10))
    entry_pass.pack(pady=(2, 15))
    entry_pass.bind("<Return>", lambda event: do_login())

    btns = tk.Frame(frame)
    btns.pack()
    tk.Button(btns, text="Login", width=13, command=do_login).pack(side="left", padx=5)
    tk.Button(btns, text="Register", width=13, command=do_register).pack(side="left", padx=5)


def do_login():
    global current_user_id
    if not entry_user or not entry_pass:
        return

    username = entry_user.get().strip()
    password = entry_pass.get().strip()

    if not username or not password:
        messagebox.showwarning("Atenție", "Completează atât username-ul, cât și parola.")
        return

    if username == "admin" and password == "admin123":
        current_user_id = None
        show_admin_page()
        return

    conn = connect()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()

    if user is not None and user["password"] == hash_password(password):
        current_user_id = user["id"]
        show_user_page(username)
    else:
        messagebox.showerror("Eroare", "Username sau parolă greșită.")


def do_register():
    if not entry_user or not entry_pass:
        return

    username = entry_user.get().strip()
    password = entry_pass.get().strip()

    if username == "" or password == "" or username.lower() == "admin":
        messagebox.showwarning("Atenție", "Username invalid sau rezervat ('admin').")
        return

    if len(password) < 4:
        messagebox.showwarning("Atenție", "Parola trebuie să aibă cel puțin 4 caractere.")
        return

    conn = connect()
    try:
        conn.execute(
            "INSERT INTO users(username, password) VALUES(?, ?)",
            (username, hash_password(password)),
        )
        conn.commit()
        messagebox.showinfo("Succes", "Cont creat! Acum te poți autentifica.")
    except sqlite3.IntegrityError:
        messagebox.showerror("Eroare", "Acest username există deja.")
    finally:
        conn.close()


def create_books_table():
    global books_table
    coloane = ("id", "title", "author", "isbn", "copies")
    books_table = ttk.Treeview(root, columns=coloane, show="headings", height=8)

    books_table.heading("id", text="ID")
    books_table.heading("title", text="Titlu")
    books_table.heading("author", text="Autor")
    books_table.heading("isbn", text="ISBN")
    books_table.heading("copies", text="Exemplare disp.")

    books_table.column("id", width=45, anchor="center")
    books_table.column("title", width=290)
    books_table.column("author", width=220)
    books_table.column("isbn", width=80, anchor="center")
    books_table.column("copies", width=110, anchor="center")

    books_table.pack(fill="both", expand=True, padx=10, pady=5)
    load_books()


def load_books():
    if not books_table:
        return

    for rand in books_table.get_children():
        books_table.delete(rand)

    termen = entry_search.get().strip() if entry_search else ""
    cautare = f"%{termen}%"

    conn = connect()
    carti = conn.execute(
        "SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ? ORDER BY id",
        (cautare, cautare, cautare),
    ).fetchall()
    conn.close()

    for carte in carti:
        books_table.insert(
            "",
            "end",
            values=(carte["id"], carte["title"], carte["author"], carte["isbn"], carte["total_copies"]),
        )


def add_search_bar():
    global entry_search
    bara = tk.Frame(root)
    bara.pack(fill="x", padx=10, pady=5)

    tk.Label(bara, text="Caută carte:").pack(side="left")
    entry_search = tk.Entry(bara, width=32)
    entry_search.pack(side="left", padx=5)
    entry_search.bind("<Return>", lambda event: load_books())

    tk.Button(bara, text="Caută", command=load_books).pack(side="left", padx=2)
    tk.Button(bara, text="Resetează", command=reset_search).pack(side="left", padx=2)


def reset_search():
    if entry_search:
        entry_search.delete(0, "end")
    load_books()


def show_admin_page():
    global entry_title, entry_author, entry_isbn, entry_copies
    clear_window()

    top = tk.Frame(root)
    top.pack(fill="x", padx=10, pady=8)
    tk.Label(top, text="Panou Admin", font=("Arial", 13, "bold")).pack(side="left")
    tk.Button(top, text="Logout", command=show_login).pack(side="right")

    add_search_bar()
    create_books_table()

    form = tk.Frame(root)
    form.pack(fill="x", padx=10, pady=6)

    tk.Label(form, text="Titlu:").pack(side="left")
    entry_title = tk.Entry(form, width=16)
    entry_title.pack(side="left", padx=3)

    tk.Label(form, text="Autor:").pack(side="left")
    entry_author = tk.Entry(form, width=16)
    entry_author.pack(side="left", padx=3)

    tk.Label(form, text="ISBN:").pack(side="left")
    entry_isbn = tk.Entry(form, width=6)
    entry_isbn.pack(side="left", padx=3)

    tk.Label(form, text="Copii:").pack(side="left")
    entry_copies = tk.Entry(form, width=5)
    entry_copies.pack(side="left", padx=3)

    tk.Button(form, text="Adaugă", command=admin_add_book).pack(side="left", padx=5)
    tk.Button(form, text="Șterge", command=admin_delete_book).pack(side="left", padx=2)
    tk.Button(form, text="Modifică copii", command=admin_update_copies).pack(side="left", padx=2)
    tk.Button(form, text="Împrumuturi active", command=admin_show_loans).pack(side="right")


def admin_add_book():
    title = entry_title.get().strip()
    author = entry_author.get().strip()
    isbn = entry_isbn.get().strip()
    copies = entry_copies.get().strip()

    if not title or not author or not isbn.isdigit() or len(isbn) != 4 or not copies.isdigit() or int(copies) < 1:
        messagebox.showerror("Eroare", "Date invalide! ISBN trebuie să aibă 4 cifre și Copii >= 1.")
        return

    conn = connect()
    try:
        conn.execute(
            "INSERT INTO books(title, author, isbn, total_copies) VALUES(?, ?, ?, ?)",
            (title, author, isbn, int(copies)),
        )
        conn.commit()
        entry_title.delete(0, "end")
        entry_author.delete(0, "end")
        entry_isbn.delete(0, "end")
        entry_copies.delete(0, "end")
        load_books()
        messagebox.showinfo("Succes", "Cartea a fost adăugată.")
    except sqlite3.IntegrityError:
        messagebox.showerror("Eroare", "Există deja o carte cu acest ISBN.")
    finally:
        conn.close()


def admin_delete_book():
    selectie = books_table.selection()
    if not selectie:
        messagebox.showwarning("Atenție", "Selectează o carte din tabel.")
        return

    book_id = books_table.item(selectie[0])["values"][0]

    conn = connect()
    active_loan = conn.execute(
        "SELECT COUNT(*) AS c FROM loans WHERE book_id=? AND returned=0",
        (book_id,),
    ).fetchone()["c"]

    if active_loan > 0:
        conn.close()
        messagebox.showerror("Acțiune blocată", "Nu poți șterge o carte care are împrumuturi active.")
        return

    conn.execute("DELETE FROM books WHERE id=?", (book_id,))
    conn.commit()
    conn.close()
    load_books()
    messagebox.showinfo("Succes", "Cartea a fost ștearsă.")


def admin_update_copies():
    selectie = books_table.selection()
    new_copies_str = entry_copies.get().strip()

    if not selectie or not new_copies_str.isdigit() or int(new_copies_str) < 1:
        messagebox.showwarning("Atenție", "Selectează o carte și introdu un număr >= 1 în căsuța 'Copii'.")
        return

    new_copies = int(new_copies_str)
    book_id = books_table.item(selectie[0])["values"][0]

    conn = connect()
    active_loans = conn.execute(
        "SELECT COUNT(*) AS c FROM loans WHERE book_id=? AND returned=0",
        (book_id,),
    ).fetchone()["c"]

    if new_copies < active_loans:
        conn.close()
        messagebox.showerror(
            "Eroare",
            f"Există {active_loans} exemplare împrumutate activ. Numărul nu poate fi mai mic de {active_loans}.",
        )
        return

    conn.execute("UPDATE books SET total_copies=? WHERE id=?", (new_copies - active_loans, book_id))
    conn.commit()
    conn.close()
    entry_copies.delete(0, "end")
    load_books()
    messagebox.showinfo("Succes", "Numărul de exemplare a fost actualizat.")


def admin_show_loans():
    conn = connect()
    imprumuturi = conn.execute("""
        SELECT users.username, books.title, loans.borrow_date
        FROM loans
        JOIN users ON loans.user_id = users.id
        JOIN books ON loans.book_id = books.id
        WHERE loans.returned = 0
        ORDER BY loans.borrow_date ASC
    """).fetchall()
    conn.close()

    if not imprumuturi:
        messagebox.showinfo("Împrumuturi", "Nu există niciun împrumut activ.")
        return

    linii = []
    for item in imprumuturi:
        overdue_days, penalty = calculate_penalty(item["borrow_date"])
        if overdue_days > 0:
            linii.append(
                f"{item['username']} - '{item['title']}' ({item['borrow_date']}) | Întârziere: {overdue_days} zile ({penalty:.2f} lei)"
            )
        else:
            linii.append(f"{item['username']} - '{item['title']}' ({item['borrow_date']}) | În termen")

    messagebox.showinfo("Împrumuturi active", "\n".join(linii))


def show_user_page(username: str):
    global loans_table
    clear_window()

    top = tk.Frame(root)
    top.pack(fill="x", padx=10, pady=8)
    tk.Label(top, text=f"Salut, {username}!", font=("Arial", 13, "bold")).pack(side="left")
    tk.Button(top, text="Logout", command=show_login).pack(side="right")

    add_search_bar()
    create_books_table()

    tk.Button(root, text="Împrumută cartea selectată", command=user_borrow_book).pack(anchor="w", padx=10, pady=5)

    tk.Label(
        root,
        text=f"Cărțile mele împrumutate (termen {GRACE_DAYS} zile; {FINE_PER_DAY:.2f} lei/zi întârziere):",
        font=("Arial", 10, "bold"),
    ).pack(anchor="w", padx=10, pady=(4, 2))

    coloane = ("loan_id", "title", "author", "date", "status", "penalty")
    loans_table = ttk.Treeview(root, columns=coloane, show="headings", height=6)
    loans_table.heading("loan_id", text="ID")
    loans_table.heading("title", text="Titlu")
    loans_table.heading("author", text="Autor")
    loans_table.heading("date", text="Data împrumut")
    loans_table.heading("status", text="Status")
    loans_table.heading("penalty", text="Penalizare")

    loans_table.column("loan_id", width=45, anchor="center")
    loans_table.column("title", width=240)
    loans_table.column("author", width=180)
    loans_table.column("date", width=130, anchor="center")
    loans_table.column("status", width=130, anchor="center")
    loans_table.column("penalty", width=100, anchor="e")
    loans_table.pack(fill="x", padx=10, pady=5)

    tk.Button(root, text="Returnează cartea selectată", command=user_return_book).pack(anchor="w", padx=10, pady=5)
    load_user_loans()


def load_user_loans():
    if not loans_table:
        return

    for rand in loans_table.get_children():
        loans_table.delete(rand)

    conn = connect()
    imprumuturi = conn.execute("""
        SELECT loans.id, books.title, books.author, loans.borrow_date
        FROM loans
        JOIN books ON loans.book_id = books.id
        WHERE loans.user_id = ? AND loans.returned = 0
        ORDER BY loans.id DESC
    """, (current_user_id,)).fetchall()
    conn.close()

    for item in imprumuturi:
        overdue_days, penalty = calculate_penalty(item["borrow_date"])
        status = f"Întârziere {overdue_days}z" if overdue_days > 0 else "În termen"
        loans_table.insert(
            "",
            "end",
            values=(
                item["id"],
                item["title"],
                item["author"],
                item["borrow_date"],
                status,
                f"{penalty:.2f} lei",
            ),
        )


def user_borrow_book():
    selectie = books_table.selection()
    if not selectie:
        messagebox.showwarning("Atenție", "Selectează mai întâi o carte din listă.")
        return

    rand = books_table.item(selectie[0])
    book_id = rand["values"][0]
    copies = int(rand["values"][4])

    if copies < 1:
        messagebox.showerror("Stoc epuizat", "Nu mai sunt exemplare disponibile.")
        return

    conn = connect()
    exista = conn.execute(
        "SELECT * FROM loans WHERE user_id=? AND book_id=? AND returned=0",
        (current_user_id, book_id),
    ).fetchone()
    if exista is not None:
        messagebox.showwarning("Atenție", "Ai împrumutat deja această carte.")
        conn.close()
        return

    data_azi = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute(
        "INSERT INTO loans(user_id, book_id, borrow_date, returned) VALUES(?, ?, ?, 0)",
        (current_user_id, book_id, data_azi),
    )
    conn.execute("UPDATE books SET total_copies = total_copies - 1 WHERE id=?", (book_id,))
    conn.commit()
    conn.close()

    load_books()
    load_user_loans()
    messagebox.showinfo("Succes", f"Carte împrumutată! Ai la dispoziție {GRACE_DAYS} zile pentru returnare.")


def user_return_book():
    selectie = loans_table.selection()
    if not selectie:
        messagebox.showwarning("Atenție", "Selectează o carte din lista ta de împrumuturi.")
        return

    loan_id = loans_table.item(selectie[0])["values"][0]

    conn = connect()
    imprumut = conn.execute(
        "SELECT book_id, borrow_date FROM loans WHERE id=? AND returned=0",
        (loan_id,),
    ).fetchone()

    if not imprumut:
        conn.close()
        messagebox.showwarning("Atenție", "Împrumutul nu mai este activ.")
        return

    now_dt = datetime.now()
    overdue_days, penalty = calculate_penalty(imprumut["borrow_date"], now_dt)
    return_str = now_dt.strftime("%Y-%m-%d %H:%M")

    conn.execute(
        "UPDATE loans SET returned = 1, return_date = ?, late_fee = ? WHERE id = ?",
        (return_str, penalty, loan_id),
    )
    conn.execute(
        "UPDATE books SET total_copies = total_copies + 1 WHERE id = ?",
        (imprumut["book_id"],),
    )
    conn.commit()
    conn.close()

    load_books()
    load_user_loans()

    if penalty > 0:
        messagebox.showwarning(
            "Carte returnată cu întârziere",
            f"Ai întârziat {overdue_days} zile peste limita de {GRACE_DAYS} zile.\n"
            f"Penalizare aplicată: {penalty:.2f} lei ({FINE_PER_DAY:.2f} lei/zi).",
        )
    else:
        messagebox.showinfo("Succes", "Cartea a fost returnată la timp, fără penalizări.")


init_db()
show_login()
root.mainloop()
