"""
**** AI GENERATED ******
Shopping database UI for MySQL (Tkinter) - a thin runner for your scripts.

The UI does no business logic. It collects inputs, calls your classes exactly
as written, and shows whatever they print and return (or the traceback).

    Calc Shipping -> shippingCalculation(cnx, cursor, order_num).calc_shipping()
    Process Order -> makeOrder(cursor, cnx, order_num).make_order()
    Coupons       -> offerCouponForSH(cnx, cursor, email, percentage).offerCouponBasedOnSearch()

Run from the folder holding makeOrder.py, shippingCalculations.py,
offerCoupon.py and methods.py: 
    pip install --upgrade mysql-connector-python pandas pgeocode
    python shopping_ui_mysql.py
"""
import contextlib
from decimal import Decimal, ROUND_HALF_UP
import io
import tkinter as tk
from tkinter import messagebox, ttk
import traceback
from makeOrder import makeOrder
import mysql.connector
from mysql.connector import Error
from offerCoupon import offerCouponForSH
from shippingCalculations import shippingCalculation


def q(name):
    return f"`{name.replace('`', '``')}`"


def format_shipping(order_num, result):
    if not result or result[0] is None:
        return f"Order {order_num}: No shipping calculated."
    cost, dist = result
    price = Decimal(str(float(cost))).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return (
        f"Order {order_num} - shipping calculated\n"
        f"{'-'*32}\n"
        f"Shipping price : ${price:,.2f}\n"
        f"Distance       : {float(dist):,.2f} mi\n"
        f"{'-'*32}\nSaved to PRICE."
    )


def format_coupons(email, result):
    if not result:
        return f"No coupons generated for {email}."
    rows = [
        f"Coupons for {email}",
        "-" * 32,
        f"{'Category':<20}{'Coupon':>12}",
        "-" * 32,
    ]
    rows.extend(
        f"{cat:<20}{'$' + format(float(val), ',.2f'):>12}"
        for _, cat, val in result
    )
    return "\n".join(rows)


class LoginDialog(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Connect to MySQL")
        self.cnx = None
        self.vars = {}
        fields = [
            ("Host", "localhost", False),
            ("Port", "3306", False),
            ("User", "root", False),
            ("Password", "", True),
            ("Database", "shopping", False),
        ]
        for i, (label, default, secret) in enumerate(fields):
            ttk.Label(self, text=label).grid(
                row=i, column=0, sticky="e", padx=8, pady=4
            )
            var = tk.StringVar(value=default)
            ttk.Entry(
                self, textvariable=var, width=30, show="*" if secret else ""
            ).grid(row=i, column=1, padx=8, pady=4)
            self.vars[label] = var
        ttk.Button(self, text="Connect", command=self.connect).grid(
            row=len(fields), column=0, columnspan=2, pady=10
        )
        self.bind("<Return>", lambda _: self.connect())

    def connect(self):
        v = {k: x.get() for k, x in self.vars.items()}
        try:
            self.cnx = mysql.connector.connect(
                host=v["Host"],
                port=int(v["Port"] or 3306),
                user=v["User"],
                password=v["Password"],
                database=v["Database"],
            )
            self.destroy()
        except (Error, ValueError) as e:
            messagebox.showerror("Connection failed", str(e))


class App(tk.Tk):

    def __init__(self, cnx):
        super().__init__()
        self.cnx = cnx
        self.title("Shopping Database")
        self.geometry("1000x600")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        self.ship_out = self._make_action_tab(
            nb,
            "Calc Shipping",
            [("Order number:", 12)],
            "Run calc_shipping()",
            self.run_shipping,
        )
        self.order_out = self._make_action_tab(
            nb,
            "Process Order",
            [("Order number:", 12)],
            "Run make_order()",
            self.run_order,
        )
        self.coupon_out = self._make_action_tab(
            nb,
            "Coupons",
            [("Customer email:", 30), ("Percentage:", 6, "0.1")],
            "Run offerCouponBasedOnSearch()",
            self.run_coupons,
        )

        self.browse_tab = ttk.Frame(nb)
        nb.add(self.browse_tab, text="Browse")
        self.build_browse_tab()
        self.load_tables()

    def _make_action_tab(self, nb, title, inputs, btn_text, cmd):
        tab = ttk.Frame(nb)
        nb.add(tab, text=title)
        top = ttk.Frame(tab)
        top.pack(fill="x", padx=8, pady=8)

        vars_list = []
        for item in inputs:
            label, width = item[0], item[1]
            default = item[2] if len(item) > 2 else ""
            ttk.Label(top, text=label).pack(side="left")
            var = tk.StringVar(value=default)
            ttk.Entry(top, textvariable=var, width=width).pack(
                side="left", padx=6
            )
            vars_list.append(var)

        ttk.Button(top, text=btn_text, command=lambda: cmd(*vars_list)).pack(
            side="left"
        )
        out = tk.Text(tab, wrap="word", font="TkFixedFont")
        out.pack(fill="both", expand=True, padx=8, pady=8)
        return out

    def fresh(self):
        try:
            self.cnx.commit()
        except Error:
            pass

    def run_script(self, out, fn, fmt=None):
        out.delete("1.0", "end")
        out.insert("1.0", "Running...")
        self.update_idletasks()
        self.fresh()

        buf = io.StringIO()
        try:
            with contextlib.closing(
                self.cnx.cursor(buffered=True)
            ) as cur, contextlib.redirect_stdout(buf):
                result = fn(cur)
            body = fmt(result) if fmt else f"Returned: {result!r}"
            text = f"{buf.getvalue()}\n{body}".strip()
        except Exception:
            try:
                self.cnx.rollback()
            except Error:
                pass
            text = f"{buf.getvalue()}\n{traceback.format_exc()}".strip()

        out.delete("1.0", "end")
        out.insert("1.0", text)
        self.load_rows()

    def run_shipping(self, order_var):
        try:
            num = int(order_var.get())
        except ValueError:
            return messagebox.showerror(
                "Invalid", "Order number must be an integer."
            )
        self.run_script(
            self.ship_out,
            lambda cur: shippingCalculation(
                self.cnx, cur, num
            ).calc_shipping(),
            lambda res: format_shipping(num, res),
        )

    def run_order(self, order_var):
        try:
            num = int(order_var.get())
        except ValueError:
            return messagebox.showerror(
                "Invalid", "Order number must be an integer."
            )

        def fmt(res):
            if not res:
                return "Returned: None"
            ok, email, contents = res
            return f"Returned: {ok}, {email}\n\n" + "\n".join(contents or [])

        self.run_script(
            self.order_out,
            lambda cur: makeOrder(cur, self.cnx, num).make_order(),
            fmt,
        )

    def run_coupons(self, email_var, pct_var):
        try:
            pct = float(pct_var.get())
        except ValueError:
            return messagebox.showerror(
                "Invalid", "Percentage must be a number."
            )
        email = email_var.get().strip()
        self.run_script(
            self.coupon_out,
            lambda cur: offerCouponForSH(
                self.cnx, cur, email, pct
            ).offerCouponBasedOnSearch(),
            lambda res: format_coupons(email, res),
        )

    def build_browse_tab(self):
        top = ttk.Frame(self.browse_tab)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Label(top, text="Table:").pack(side="left")

        self.table_var = tk.StringVar()
        self.table_box = ttk.Combobox(
            top, textvariable=self.table_var, state="readonly", width=22
        )
        self.table_box.pack(side="left", padx=4)
        self.table_box.bind("<<ComboboxSelected>>", lambda _: self.load_rows())

        mid = ttk.Frame(self.browse_tab)
        mid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.tree = ttk.Treeview(mid, show="headings", selectmode="browse")
        ysb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        xsb = ttk.Scrollbar(mid, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        ysb.grid(row=0, column=1, sticky="ns")
        xsb.grid(row=1, column=0, sticky="ew")
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)

    def load_tables(self):
        self.fresh()
        with contextlib.closing(self.cnx.cursor(buffered=True)) as cur:
            cur.execute("SHOW TABLES")
            names = [r[0] for r in cur.fetchall()]
        self.table_box["values"] = names
        if names:
            if self.table_var.get() not in names:
                self.table_var.set(names[0])
            self.load_rows()

    def load_rows(self):
        table = self.table_var.get()
        if not table:
            return
        self.fresh()
        try:
            with contextlib.closing(self.cnx.cursor(buffered=True)) as cur:
                cur.execute(f"SELECT * FROM {q(table)} LIMIT 1000")
                cols = [d[0] for d in cur.description]
                rows = cur.fetchall()
        except Error as e:
            return messagebox.showerror("Database error", str(e))

        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = cols
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120, anchor="w")
        for r in rows:
            self.tree.insert(
                "", "end", values=["" if v is None else v for v in r]
            )

if __name__ == "__main__":
    login = LoginDialog()
    login.mainloop()
    if login.cnx:
        App(login.cnx).mainloop()