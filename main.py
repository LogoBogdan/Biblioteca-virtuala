import sqlite3
import hashlib

DB_FILE = "library.db"


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def is_valid_isbn(isbn: str) -> bool:
    """ISBN must be exactly 4 digits."""
    return isbn.isdigit() and len(isbn) == 4


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


# ----------------------------------------------------------------------
# Database setup
# ----------------------------------------------------------------------
def init_db():
    conn = connect()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS admin (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS books (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        title        TEXT NOT NULL,
        author       TEXT NOT NULL,
        isbn         TEXT UNIQUE NOT NULL
                     CHECK (isbn GLOB '[0-9][0-9][0-9][0-9]'),
        total_copies INTEGER NOT NULL DEFAULT 1
    );
    """)

    # Default admin account
    cur.execute("SELECT id FROM admin")
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO admin(username, password) VALUES(?, ?)",
            ("admin", hash_password("admin123")),
        )

    # Small seed catalog (only if the table is empty)
    cur.execute("SELECT COUNT(*) AS c FROM books")
    if cur.fetchone()["c"] == 0:
        sample = [
            ("The Hobbit",   "J.R.R. Tolkien",     "1001", 3),
            ("1984",         "George Orwell",      "1002", 2),
            ("Clean Code",   "Robert C. Martin",   "1003", 1),
        ]
        cur.executemany(
            "INSERT INTO books(title, author, isbn, total_copies) VALUES(?,?,?,?)",
            sample,
        )

    conn.commit()
    conn.close()


# ----------------------------------------------------------------------
# Login
# ----------------------------------------------------------------------
def login(conn):
    username = input("Admin username: ").strip()
    password = input("Password: ").strip()
    row = conn.execute(
        "SELECT * FROM admin WHERE username=?", (username,)
    ).fetchone()
    if row and row["password"] == hash_password(password):
        return row
    return None


# ----------------------------------------------------------------------
# Display
# ----------------------------------------------------------------------
def show_books(conn):
    rows = conn.execute("SELECT * FROM books ORDER BY id").fetchall()
    if not rows:
        print("\nThe catalog is empty.")
        return

    print(f"\n{'ID':<4}{'Title':<30}{'Author':<24}{'ISBN':<8}{'Copies':<8}")
    print("-" * 74)
    for r in rows:
        print(f"{r['id']:<4}{r['title'][:28]:<30}{r['author'][:22]:<24}"
              f"{r['isbn']:<8}{r['total_copies']:<8}")


# ----------------------------------------------------------------------
# Admin actions
# ----------------------------------------------------------------------
def add_book(conn):
    title  = input("Title: ").strip()
    author = input("Author: ").strip()
    isbn   = input("ISBN (4 digits): ").strip()

    if not title or not author or not isbn:
        print("Title, author and ISBN cannot be empty.")
        return

    if not is_valid_isbn(isbn):
        print("ISBN must be exactly 4 digits (e.g. 1001).")
        return

    try:
        copies = int(input("Number of copies: ").strip())
        if copies < 1:
            raise ValueError
    except ValueError:
        print("Invalid number of copies.")
        return

    try:
        conn.execute(
            "INSERT INTO books(title, author, isbn, total_copies) VALUES(?,?,?,?)",
            (title, author, isbn, copies),
        )
        conn.commit()
        print("Book added.")
    except sqlite3.IntegrityError:
        print("A book with this ISBN already exists.")


def remove_book(conn):
    show_books(conn)
    try:
        book_id = int(input("Book ID to remove: "))
    except ValueError:
        print("Invalid ID.")
        return

    cur = conn.execute("DELETE FROM books WHERE id=?", (book_id,))
    conn.commit()
    print("Book removed." if cur.rowcount else "No book with that ID.")


def update_copies(conn):
    show_books(conn)
    try:
        book_id    = int(input("Book ID: "))
        new_copies = int(input("New total copies: "))
        if new_copies < 1:
            raise ValueError
    except ValueError:
        print("Invalid input.")
        return

    cur = conn.execute(
        "UPDATE books SET total_copies=? WHERE id=?", (new_copies, book_id)
    )
    conn.commit()
    print("Copies updated." if cur.rowcount else "No book with that ID.")


# ----------------------------------------------------------------------
# Admin menu
# ----------------------------------------------------------------------
def admin_menu(conn):
    while True:
        print("\n--- Admin Menu ---")
        print("1. Add book")
        print("2. Remove book")
        print("3. Update total copies")
        print("4. View all books")
        print("5. Logout")
        choice = input("Choice: ").strip()

        if   choice == "1": add_book(conn)
        elif choice == "2": remove_book(conn)
        elif choice == "3": update_copies(conn)
        elif choice == "4": show_books(conn)
        elif choice == "5": break
        else: print("Invalid choice.")


# ----------------------------------------------------------------------
# Entry point
# ----------------------------------------------------------------------
def main():
    init_db()
    conn = connect()
    try:
        print("=== Library Admin Console ===")
        admin = login(conn)
        if not admin:
            print("Invalid credentials.")
            return
        print(f"Welcome, {admin['username']}!")
        admin_menu(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()