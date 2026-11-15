import sqlite3
import hashlib
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

DB_FILE = "library.db"
current_user_id = None

root = tk.Tk()
root.title("Biblioteca Virtuală")
root.geometry("760x560")

entry_user = tk.Entry(root)
entry_pass = tk.Entry(root)
entry_search = tk.Entry(root)
entry_title = tk.Entry(root)
entry_author = tk.Entry(root)
entry_isbn = tk.Entry(root)
entry_copies = tk.Entry(root)
books_table = ttk.Treeview(root)
loans_table = ttk.Treeview(root)


def hash_password(password):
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
        returned INTEGER NOT NULL DEFAULT 0
    );
    """)
    rezultat = conn.execute("SELECT COUNT(*) FROM books").fetchone()
    if rezultat[0] == 0:
        conn.execute("INSERT INTO books(title, author, isbn, total_copies) VALUES('Realism Capitalist', 'Mark Fisher', '1001', 3)")
        conn.execute("INSERT INTO books(title, author, isbn, total_copies) VALUES('1984', 'George Orwell', '1002', 2)")
        conn.execute("INSERT INTO books(title, author, isbn, total_copies) VALUES('Ceausescu si enigmele din muntii Buzaului', 'V.I. Musceleanu, Emil Strainu', '1003', 1)")
    conn.commit()
    conn.close()


def clear_window():
    for element in root.winfo_children():
        element.destroy()


def show_login():
    global entry_user, entry_pass
    clear_window()

    tk.Label(root, text="Biblioteca Virtuală", font=("Arial", 16, "bold")).pack(pady=20)

    tk.Label(root, text="Username:").pack()
    entry_user = tk.Entry(root, width=25)
    entry_user.pack(pady=5)

    tk.Label(root, text="Password:").pack()
    entry_pass = tk.Entry(root, width=25, show="*")
    entry_pass.pack(pady=5)

    tk.Button(root, text="Login", width=15, command=do_login).pack(pady=10)
    tk.Button(root, text="Register", width=15, command=do_register).pack()


def do_login():
    global current_user_id
    username = entry_user.get().strip()
    password = entry_pass.get().strip()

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
    username = entry_user.get().strip()
    password = entry_pass.get().strip()

    if username == "" or password == "" or username == "admin":
        messagebox.showwarning("Atenție", "Username invalid sau rezervat.")
        return

    conn = connect()
    try:
        conn.execute("INSERT INTO users(username, password) VALUES(?, ?)", (username, hash_password(password)))
        conn.commit()
        messagebox.showinfo("Succes", "Cont creat! Acum apasă Login.")
    except sqlite3.IntegrityError:
        messagebox.showerror("Eroare", "Acest username există deja.")
    conn.close()


def create_books_table():
    global books_table
    coloane = ("id", "title", "author", "isbn", "copies")
    books_table = ttk.Treeview(root, columns=coloane, show="headings", height=8)

    books_table.heading("id", text="ID")
    books_table.heading("title", text="Titlu")
    books_table.heading("author", text="Autor")
    books_table.heading("isbn", text="ISBN")
    books_table.heading("copies", text="Disponibile")

    books_table.column("id", width=40, anchor="center")
    books_table.column("title", width=260)
    books_table.column("author", width=200)
    books_table.column("isbn", width=80, anchor="center")
    books_table.column("copies", width=80, anchor="center")

    books_table.pack(fill="both", expand=True, padx=10, pady=5)
    load_books()


def load_books():
    for rand in books_table.get_children():
        books_table.delete(rand)

    cautare = "%" + entry_search.get().strip() + "%"
    conn = connect()
    carti = conn.execute("SELECT * FROM books WHERE title LIKE ? OR author LIKE ? OR isbn LIKE ?", (cautare, cautare, cautare)).fetchall()
    conn.close()

    for carte in carti:
        books_table.insert("", "end", values=(carte["id"], carte["title"], carte["author"], carte["isbn"], carte["total_copies"]))


def add_search_bar():
    global entry_search
    bara = tk.Frame(root)
    bara.pack(fill="x", padx=10, pady=5)

    tk.Label(bara, text="Caută carte:").pack(side="left")
    entry_search = tk.Entry(bara, width=30)
    entry_search.pack(side="left", padx=5)
    tk.Button(bara, text="Caută", command=load_books).pack(side="left")


def show_admin_page():
    global entry_title, entry_author, entry_isbn, entry_copies
    clear_window()

    top = tk.Frame(root)
    top.pack(fill="x", padx=10, pady=5)
    tk.Label(top, text="Panou Admin", font=("Arial", 12, "bold")).pack(side="left")
    tk.Button(top, text="Logout", command=show_login).pack(side="right")

    add_search_bar()
    create_books_table()

    form = tk.Frame(root)
    form.pack(fill="x", padx=10, pady=5)

    tk.Label(form, text="Titlu:").pack(side="left")
    entry_title = tk.Entry(form, width=15)
    entry_title.pack(side="left", padx=3)

    tk.Label(form, text="Autor:").pack(side="left")
    entry_author = tk.Entry(form, width=15)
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
    tk.Button(form, text="Împrumuturi", command=admin_show_loans).pack(side="right")


def admin_add_book():
    title = entry_title.get().strip()
    author = entry_author.get().strip()
    isbn = entry_isbn.get().strip()
    copies = entry_copies.get().strip()

    if title == "" or author == "" or not isbn.isdigit() or len(isbn) != 4 or not copies.isdigit() or int(copies) < 1:
        messagebox.showerror("Eroare", "Date invalide! ISBN trebuie să aibă 4 cifre și Copii >= 1.")
        return

    conn = connect()
    try:
        conn.execute("INSERT INTO books(title, author, isbn, total_copies) VALUES(?,?,?,?)", (title, author, isbn, int(copies)))
        conn.commit()
        entry_title.delete(0, "end")
        entry_author.delete(0, "end")
        entry_isbn.delete(0, "end")
        entry_copies.delete(0, "end")
        load_books()
    except sqlite3.IntegrityError:
        messagebox.showerror("Eroare", "Există deja o carte cu acest ISBN.")
    conn.close()


def admin_delete_book():
    selectie = books_table.selection()
    if len(selectie) == 0:
        messagebox.showwarning("Atenție", "Selectează o carte din tabel.")
        return

    rand = books_table.item(selectie[0])
    book_id = rand["values"][0]

    conn = connect()
    conn.execute("DELETE FROM books WHERE id=?", (book_id,))
    conn.commit()
    conn.close()
    load_books()


def admin_update_copies():
    selectie = books_table.selection()
    new_copies = entry_copies.get().strip()

    if len(selectie) == 0 or not new_copies.isdigit() or int(new_copies) < 1:
        messagebox.showwarning("Atenție", "Selectează o carte și scrie noul număr în căsuța 'Copii'.")
        return

    rand = books_table.item(selectie[0])
    book_id = rand["values"][0]

    conn = connect()
    conn.execute("UPDATE books SET total_copies=? WHERE id=?", (int(new_copies), book_id))
    conn.commit()
    conn.close()
    entry_copies.delete(0, "end")
    load_books()


def admin_show_loans():
    conn = connect()
    imprumuturi = conn.execute("""
        SELECT users.username, books.title, loans.borrow_date
        FROM loans
        JOIN users ON loans.user_id = users.id
        JOIN books ON loans.book_id = books.id
        WHERE loans.returned = 0
    """).fetchall()
    conn.close()

    if len(imprumuturi) == 0:
        messagebox.showinfo("Împrumuturi", "Nu există niciun împrumut activ.")
        return

    mesaj = ""
    for item in imprumuturi:
        mesaj = mesaj + item["username"] + " a împrumutat '" + item["title"] + "' la " + item["borrow_date"] + "\n"
    messagebox.showinfo("Împrumuturi active", mesaj)


def show_user_page(username):
    global loans_table
    clear_window()

    top = tk.Frame(root)
    top.pack(fill="x", padx=10, pady=5)
    tk.Label(top, text="Salut, " + username + "!", font=("Arial", 12, "bold")).pack(side="left")
    tk.Button(top, text="Logout", command=show_login).pack(side="right")

    add_search_bar()
    create_books_table()

    tk.Button(root, text="Împrumută cartea selectată", command=user_borrow_book).pack(anchor="w", padx=10, pady=5)

    tk.Label(root, text="Cărțile mele împrumutate:", font=("Arial", 10, "bold")).pack(anchor="w", padx=10)

    coloane = ("loan_id", "title", "author", "date")
    loans_table = ttk.Treeview(root, columns=coloane, show="headings", height=5)
    loans_table.heading("loan_id", text="ID")
    loans_table.heading("title", text="Titlu")
    loans_table.heading("author", text="Autor")
    loans_table.heading("date", text="Data")

    loans_table.column("loan_id", width=40, anchor="center")
    loans_table.column("title", width=260)
    loans_table.column("author", width=200)
    loans_table.column("date", width=150, anchor="center")
    loans_table.pack(fill="x", padx=10, pady=5)

    tk.Button(root, text="Returnează cartea selectată", command=user_return_book).pack(anchor="w", padx=10, pady=5)
    load_user_loans()


def load_user_loans():
    for rand in loans_table.get_children():
        loans_table.delete(rand)

    conn = connect()
    imprumuturi = conn.execute("""
        SELECT loans.id, books.title, books.author, loans.borrow_date
        FROM loans
        JOIN books ON loans.book_id = books.id
        WHERE loans.user_id = ? AND loans.returned = 0
    """, (current_user_id,)).fetchall()
    conn.close()

    for item in imprumuturi:
        loans_table.insert("", "end", values=(item["id"], item["title"], item["author"], item["borrow_date"]))


def user_borrow_book():
    selectie = books_table.selection()
    if len(selectie) == 0:
        messagebox.showwarning("Atenție", "Selectează mai întâi o carte din listă.")
        return

    rand = books_table.item(selectie[0])
    book_id = rand["values"][0]
    copies = int(rand["values"][4])

    if copies < 1:
        messagebox.showerror("Stoc epuizat", "Nu mai sunt exemplare disponibile.")
        return

    conn = connect()
    exista = conn.execute("SELECT * FROM loans WHERE user_id=? AND book_id=? AND returned=0", (current_user_id, book_id)).fetchone()
    if exista is not None:
        messagebox.showwarning("Atenție", "Ai împrumutat deja această carte.")
        conn.close()
        return

    data_azi = datetime.now().strftime("%Y-%m-%d %H:%M")
    conn.execute("INSERT INTO loans(user_id, book_id, borrow_date) VALUES(?,?,?)", (current_user_id, book_id, data_azi))
    conn.execute("UPDATE books SET total_copies = total_copies - 1 WHERE id=?", (book_id,))
    conn.commit()
    conn.close()

    load_books()
    load_user_loans()


def user_return_book():
    selectie = loans_table.selection()
    if len(selectie) == 0:
        messagebox.showwarning("Atenție", "Selectează o carte din lista ta de împrumuturi.")
        return

    rand = loans_table.item(selectie[0])
    loan_id = rand["values"][0]

    conn = connect()
    imprumut = conn.execute("SELECT book_id FROM loans WHERE id=?", (loan_id,)).fetchone()
    book_id = imprumut["book_id"]

    conn.execute("UPDATE loans SET returned = 1 WHERE id=?", (loan_id,))
    conn.execute("UPDATE books SET total_copies = total_copies + 1 WHERE id=?", (book_id,))
    conn.commit()
    conn.close()

    load_books()
    load_user_loans()


init_db()
show_login()
root.mainloop()