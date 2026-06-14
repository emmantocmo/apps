import tkinter as tk
from tkinter import ttk, messagebox
import mysql.connector

class OctopusDatabase:
    def __init__(self):
        # REPLACE THESE WITH YOUR ACTUAL MYSQL CREDENTIALS
        self.config = {
            'user': 'root',
            'password': '',
            'host': 'localhost',
            'database': 'users'
        }
        self.conn = mysql.connector.connect(**self.config)
        self.cursor = self.conn.cursor(dictionary=True)

    def get_cards(self):
        self.cursor.execute("SELECT card_id as id, name, balance FROM users")
        rows = self.cursor.fetchall()
        return {str(row['id']): {"name": row['name'], "balance": row['balance']} for row in rows}

    def register_card(self, card_id, name, balance=0.0):
        try:
            self.cursor.execute("INSERT INTO users (card_id, name, balance) VALUES (%s, %s, %s)", (card_id, name, balance))
            self.conn.commit()
            return True, "Success!"
        except mysql.connector.Error:
            return False, "Error: Card ID already exists!"

    def delete_card(self, card_id):
        self.cursor.execute("DELETE FROM users WHERE card_id = %s", (card_id,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def deduct_fare(self, card_id, distance):
        fare = float(distance) * 20.0
        self.cursor.execute("SELECT balance FROM users WHERE card_id = %s", (card_id,))
        row = self.cursor.fetchone()
        if row and row['balance'] >= fare:
            new_balance = row['balance'] - fare
            self.cursor.execute("UPDATE users SET balance = %s WHERE card_id = %s", (new_balance, card_id))
            self.conn.commit()
            return True, f"Fare deducted: ₱{fare:.2f}"
        return False, "Insufficient balance!"

class App:
    def __init__(self, root):
        self.db = OctopusDatabase()
        self.root = root
        self.root.title("Octopus Admin")
        self.root.geometry("400x700")
        self.root.configure(bg="#F2F2F2")

        # Header
        header = tk.Frame(root, bg="#FF9900", height=80)
        header.pack(fill='x')
        tk.Label(header, text="Octopus Admin", bg="#FF9900", fg="white", font=("Arial", 16, "bold")).pack(pady=20)

        # Dashboard Area
        self.dashboard = tk.Frame(root, bg="#F2F2F2")
        self.dashboard.pack(fill='both', expand=True, padx=20, pady=20)

        self.refresh_dashboard()

    def refresh_dashboard(self):
        for widget in self.dashboard.winfo_children():
            widget.destroy()

        tk.Label(self.dashboard, text="Card Management", bg="#F2F2F2", font=("Arial", 14, "bold")).pack(anchor='w', pady=(0, 10))
        
        cards = self.db.get_cards()
        for cid, info in cards.items():
            card_frame = tk.Frame(self.dashboard, bg="white", padx=15, pady=15, highlightbackground="#DDDDDD", highlightthickness=1)
            card_frame.pack(fill='x', pady=5)
            
            tk.Label(card_frame, text=info["name"], bg="white", font=("Arial", 12, "bold")).pack(anchor='w')
            tk.Label(card_frame, text=f"ID: {cid}", bg="white", fg="#666").pack(anchor='w')
            tk.Label(card_frame, text=f"Balance: ₱{float(info['balance']):.2f}", bg="white", fg="#388E3C", font=("Arial", 10, "bold")).pack(anchor='w')
            
            btn_frame = tk.Frame(card_frame, bg="white")
            btn_frame.pack(fill='x', pady=(10, 0))
            tk.Button(btn_frame, text="Delete", command=lambda c=cid: self.confirm_delete(c), bg="#FFCDD2", fg="#C62828", borderwidth=0).pack(side='left', padx=5)
            tk.Button(btn_frame, text="Edit", command=lambda c=cid, n=info["name"], b=info["balance"]: self.open_edit(c, n, b), bg="#E1F5FE", fg="#0277BD", borderwidth=0).pack(side='left', padx=5)

        tk.Button(self.dashboard, text="+ Add New Card", command=self.open_register, bg="#FF9900", fg="white", font=("Arial", 12, "bold"), borderwidth=0).pack(fill='x', pady=20)

    def open_register(self):
        top = tk.Toplevel(self.root)
        top.title("Register Card")
        tk.Label(top, text="Card ID:").pack(padx=10, pady=5)
        id_entry = tk.Entry(top)
        id_entry.pack(padx=10, pady=5)
        tk.Label(top, text="Name:").pack(padx=10, pady=5)
        name_entry = tk.Entry(top)
        name_entry.pack(padx=10, pady=5)
        tk.Label(top, text="Initial Balance:").pack(padx=10, pady=5)
        bal_entry = tk.Entry(top)
        bal_entry.insert(0, "0.0")
        bal_entry.pack(padx=10, pady=5)
        
        def save():
            self.db.register_card(id_entry.get(), name_entry.get(), float(bal_entry.get()))
            self.refresh_dashboard()
            top.destroy()
            
        tk.Button(top, text="Save", command=save).pack(pady=10)

    def open_edit(self, cid, current_name, current_balance):
        top = tk.Toplevel(self.root)
        top.title("Edit Card")
        tk.Label(top, text=f"Editing ID: {cid}").pack(padx=10, pady=5)
        
        tk.Label(top, text="Name:").pack(padx=10, pady=5)
        name_entry = tk.Entry(top)
        name_entry.insert(0, current_name)
        name_entry.pack(padx=10, pady=5)
        
        tk.Label(top, text="Balance:").pack(padx=10, pady=5)
        bal_entry = tk.Entry(top)
        # Handle None or empty balance from DB to avoid display errors
        display_bal = str(current_balance) if current_balance is not None else "0.0"
        bal_entry.insert(0, display_bal)
        bal_entry.pack(padx=10, pady=5)
        
        def save():
            try:
                new_name = name_entry.get()
                new_balance = float(bal_entry.get())
                self.db.cursor.execute("UPDATE users SET name = %s, balance = %s WHERE card_id = %s", (new_name, new_balance, cid))
                self.db.conn.commit()
                self.refresh_dashboard()
                top.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid balance value. Please enter a number.")
            
        tk.Button(top, text="Save", command=save).pack(pady=10)

    def open_tap_out(self, cid):
        top = tk.Toplevel(self.root)
        top.title("Tap Out")
        tk.Label(top, text=f"Distance for {cid} (km):").pack(padx=10, pady=5)
        dist_entry = tk.Entry(top)
        dist_entry.pack(padx=10, pady=5)
        
        def process():
            try:
                success, msg = self.db.deduct_fare(cid, dist_entry.get())
                if success:
                    messagebox.showinfo("Success", msg)
                else:
                    messagebox.showerror("Error", msg)
                self.refresh_dashboard()
                top.destroy()
            except ValueError:
                messagebox.showerror("Error", "Invalid distance.")
                
        tk.Button(top, text="Confirm", command=process).pack(pady=10)

    def confirm_delete(self, cid):
        if messagebox.askyesno("Delete", "Are you sure you want to delete this card?"):
            self.db.delete_card(cid)
            self.refresh_dashboard()

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()