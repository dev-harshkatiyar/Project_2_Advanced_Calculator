
import tkinter as tk
from tkinter import ttk, messagebox
import math
import ast
import operator
import json
import urllib.request
import re
from datetime import date, datetime


# =========================================================
# COMMON HELPER FUNCTIONS
# =========================================================

BG = "#1E1E2E"
PANEL = "#282A3A"
BUTTON = "#34364A"
ORANGE = "#FF9800"
LIGHT_ORANGE = "#FFD166"


def make_label(parent, text, size=12, color="white", bold=False):
    return tk.Label(
        parent,
        text=text,
        font=("Arial", size, "bold" if bold else "normal"),
        bg=BG,
        fg=color
    )


def make_entry(parent, width=25):
    return tk.Entry(
        parent,
        font=("Arial", 14),
        width=width,
        justify="center"
    )


def make_action_button(parent, text, command):
    return tk.Button(
        parent,
        text=text,
        font=("Arial", 12, "bold"),
        bg=ORANGE,
        fg="white",
        activebackground="#E68900",
        activeforeground="white",
        relief="flat",
        cursor="hand2",
        command=command,
        padx=12,
        pady=8
    )


def parse_positive(entry, field_name, allow_zero=False):
    value = float(entry.get())

    if not math.isfinite(value):
        raise ValueError(f"Enter a valid {field_name}.")

    if allow_zero:
        if value < 0:
            raise ValueError(f"{field_name} cannot be negative.")
    else:
        if value <= 0:
            raise ValueError(f"{field_name} must be greater than zero.")

    return value


# =========================================================
# SCIENTIFIC CALCULATOR
# =========================================================

def calculate_node(node):

    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    if isinstance(node, ast.Name):

        constants = {
            "pi": math.pi,
            "e": math.e
        }

        if node.id in constants:
            return constants[node.id]

        raise ValueError("Unknown variable")

    operations = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow
    }

    if isinstance(node, ast.BinOp):

        operation_type = type(node.op)

        if operation_type not in operations:
            raise ValueError("Invalid operation")

        left = calculate_node(node.left)
        right = calculate_node(node.right)

        if operation_type == ast.Pow:
            if abs(right) > 100 or abs(left) > 1e100:
                raise ValueError("Power too large")

        return operations[operation_type](left, right)

    if isinstance(node, ast.UnaryOp):

        value = calculate_node(node.operand)

        if isinstance(node.op, ast.USub):
            return -value

        if isinstance(node.op, ast.UAdd):
            return value

        raise ValueError("Invalid operation")

    if isinstance(node, ast.Call):

        if not isinstance(node.func, ast.Name):
            raise ValueError("Invalid function")

        if node.keywords or len(node.args) != 1:
            raise ValueError("Invalid arguments")

        functions = {
            "sin": lambda x: math.sin(math.radians(x)),
            "cos": lambda x: math.cos(math.radians(x)),
            "tan": lambda x: math.tan(math.radians(x)),
            "sqrt": math.sqrt,
            "log": math.log10,
            "ln": math.log,
            "factorial": math.factorial
        }

        name = node.func.id

        if name not in functions:
            raise ValueError("Unknown function")

        value = calculate_node(node.args[0])

        if name == "factorial":

            if value < 0 or not float(value).is_integer():
                raise ValueError(
                    "Factorial requires a non-negative integer"
                )

            if value > 170:
                raise ValueError("Factorial result too large")

            value = int(value)

        else:
            if abs(value) > 1e100:
                raise ValueError("Input too large")

        if name == "sqrt" and value < 0:
            raise ValueError("Invalid square root")

        if name in ("log", "ln") and value <= 0:
            raise ValueError("Invalid logarithm")

        if name == "tan" and abs(math.cos(math.radians(value))) < 1e-12:
            raise ValueError("Tangent is undefined")

        return functions[name](value)

    raise ValueError("Invalid expression")


def safe_calculate(expression):

    if not expression or len(expression) > 200:
        raise ValueError("Invalid expression")

    # Convert ^ into Python power operator **
    expression = expression.replace("^", "**")

    # Convert postfix factorial into factorial()
    factorial_pattern = r'(\d+(?:\.\d+)?|\([^()]*\))!'

    while re.search(factorial_pattern, expression):
        expression = re.sub(
            factorial_pattern,
            r'factorial(\1)',
            expression
        )

    # Add multiplication after factorial
    # Example: factorial(5)9 becomes factorial(5)*9
    expression = re.sub(
        r'(?<=\))(?=\d|\()',
        '*',
        expression
    )

    tree = ast.parse(expression, mode="eval")

    answer = calculate_node(tree.body)

    if not isinstance(answer, (int, float)) or not math.isfinite(answer):
        raise ValueError("Invalid result")

    return answer


# =========================================================
# MAIN WINDOW
# =========================================================

root = tk.Tk()
root.title("AdvancedCalc - All-in-One Utility Calculator")
root.geometry("650x700")
root.minsize(600, 650)
root.configure(bg=BG)

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "TNotebook",
    background=BG,
    borderwidth=0
)

style.configure(
    "TNotebook.Tab",
    background=BUTTON,
    foreground="white",
    padding=[12, 10],
    font=("Arial", 10, "bold")
)

style.map(
    "TNotebook.Tab",
    background=[("selected", ORANGE)],
    foreground=[("selected", "white")]
)

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=12, pady=12)


# =========================================================
# TAB 1: SCIENTIFIC CALCULATOR
# =========================================================

calc_tab = tk.Frame(notebook, bg=BG)
notebook.add(calc_tab, text="Scientific")

make_label(
    calc_tab,
    "Scientific Calculator",
    22,
    "white",
    True
).pack(pady=15)

display_frame = tk.Frame(calc_tab, bg=PANEL, padx=15, pady=15)
display_frame.pack(fill="x", padx=15, pady=10)

expression_var = tk.StringVar()
result_var = tk.StringVar(value="0")

expression_entry = tk.Entry(
    display_frame,
    textvariable=expression_var,
    font=("Arial", 19),
    bg=PANEL,
    fg="white",
    insertbackground="white",
    relief="flat",
    justify="right"
)
expression_entry.pack(fill="x", pady=10)

tk.Label(
    display_frame,
    textvariable=result_var,
    font=("Arial", 28, "bold"),
    bg=PANEL,
    fg="white",
    anchor="e"
).pack(fill="x", pady=8)


def calculate():

    expression = expression_var.get()

    try:
        expression = expression.replace("×", "*")
        expression = expression.replace("÷", "/")
        expression = expression.replace("π", "pi")

        missing = expression.count("(") - expression.count(")")

        if missing < 0:
            raise ValueError("Invalid brackets")

        expression += ")" * missing

        answer = safe_calculate(expression)

        expression_var.set(expression)

        if isinstance(answer, float):
            answer = format(answer, ".12g")

        result_var.set(str(answer))

    except ZeroDivisionError:
        result_var.set("Cannot divide by zero")

    except Exception:
        result_var.set("Invalid expression")


def calc_button(value):

    current = expression_var.get()

    if value == "C":
        expression_var.set("")
        result_var.set("0")

    elif value == "⌫":
        expression_var.set(current[:-1])

    elif value == "=":
        calculate()

    elif value in ["sin", "cos", "tan", "log", "ln", "√"]:

        names = {
            "sin": "sin(",
            "cos": "cos(",
            "tan": "tan(",
            "log": "log(",
            "ln": "ln(",
            "√": "sqrt("
        }

        expression_var.set(current + names[value])

    elif value == "x²":

        if current:
            expression_var.set(current + "^2")

    elif value == "e":
        expression_var.set(current + "e")

    else:
        expression_var.set(current + value)

    expression_entry.focus_set()


def keyboard_enter(event):
    calculate()
    return "break"


def keyboard_escape(event):
    calc_button("C")
    return "break"


def keyboard_backspace(event):
    calc_button("⌫")
    return "break"


expression_entry.bind("<Return>", keyboard_enter)
expression_entry.bind("<KP_Enter>", keyboard_enter)
expression_entry.bind("<Escape>", keyboard_escape)
expression_entry.bind("<BackSpace>", keyboard_backspace)


button_frame = tk.Frame(calc_tab, bg=BG)
button_frame.pack(fill="both", expand=True, padx=10, pady=10)

buttons = [
    ["sin", "cos", "tan", "log", "ln"],
    ["√", "x²", "^", "!", "e"],
    ["7", "8", "9", "(", ")"],
    ["4", "5", "6", "÷", "C"],
    ["1", "2", "3", "×", "⌫"],
    ["0", ".", "π", "-", "%"],
    ["", "", "", "+", "="]
]

operators = ["+", "-", "×", "÷", "%", "^"]

for r, row in enumerate(buttons):

    for c, value in enumerate(row):

        if value == "":
            continue

        if value == "=":
            bg_color = ORANGE
            fg_color = "white"

        elif value in operators:
            bg_color = "#45415A"
            fg_color = LIGHT_ORANGE

        else:
            bg_color = BUTTON
            fg_color = "white"

        button = tk.Button(
            button_frame,
            text=value,
            font=("Arial", 15, "bold"),
            bg=bg_color,
            fg=fg_color,
            activebackground="#E68900",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            takefocus=0,
            command=lambda v=value: calc_button(v)
        )

        button.grid(
            row=r,
            column=c,
            padx=4,
            pady=5,
            sticky="nsew"
        )

for i in range(7):
    button_frame.grid_rowconfigure(i, weight=1)

for j in range(5):
    button_frame.grid_columnconfigure(j, weight=1)


# =========================================================
# TAB 2: CURRENCY CONVERTER
# =========================================================

currency_tab = tk.Frame(notebook, bg=BG)
notebook.add(currency_tab, text="Currency")

make_label(
    currency_tab,
    "Currency Converter",
    22,
    "white",
    True
).pack(pady=25)

currency_codes = [
    "USD", "INR", "EUR", "GBP", "JPY",
    "AUD", "CAD", "CNY", "AED", "SGD",
    "CHF", "NZD", "KRW", "BDT"
]

currency_frame = tk.Frame(currency_tab, bg=BG)
currency_frame.pack(pady=15)

make_label(currency_frame, "Amount").grid(row=0, column=0, columnspan=2)

amount_entry = make_entry(currency_frame)
amount_entry.grid(row=1, column=0, columnspan=2, pady=10)

make_label(currency_frame, "From Currency").grid(row=2, column=0, pady=8)
make_label(currency_frame, "To Currency").grid(row=2, column=1, pady=8)

from_currency = ttk.Combobox(
    currency_frame,
    values=currency_codes,
    state="readonly",
    width=18
)
from_currency.set("USD")
from_currency.grid(row=3, column=0, padx=8, pady=8)

to_currency = ttk.Combobox(
    currency_frame,
    values=currency_codes,
    state="readonly",
    width=18
)
to_currency.set("INR")
to_currency.grid(row=3, column=1, padx=8, pady=8)

currency_result = tk.StringVar(value="Your result will appear here")

tk.Label(
    currency_tab,
    textvariable=currency_result,
    font=("Arial", 16, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE,
    wraplength=550
).pack(pady=20)


def convert_currency():

    try:
        amount = parse_positive(amount_entry, "amount")
        source = from_currency.get()
        target = to_currency.get()

        if source == target:
            currency_result.set(f"{amount:,.2f} {target}")
            return

        url = (
            "https://api.frankfurter.app/latest"
            f"?amount={amount}&from={source}&to={target}"
        )

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "UtilityCalculator/1.0"}
        )

        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode())

        converted = data["rates"][target]

        currency_result.set(
            f"{amount:,.2f} {source} = "
            f"{converted:,.2f} {target}\n"
            f"Rate date: {data['date']}"
        )

    except ValueError as error:
        messagebox.showerror("Input Error", str(error))

    except Exception:
        currency_result.set(
            "Unable to fetch exchange rates. Check your internet connection."
        )


make_action_button(
    currency_tab,
    "Convert Currency",
    convert_currency
).pack(pady=10)


# =========================================================
# TAB 3: AGE CALCULATOR
# =========================================================

age_tab = tk.Frame(notebook, bg=BG)
notebook.add(age_tab, text="Age")

make_label(
    age_tab,
    "Age Calculator",
    22,
    "white",
    True
).pack(pady=30)

make_label(
    age_tab,
    "Enter Date of Birth (YYYY-MM-DD)"
).pack(pady=10)

dob_entry = make_entry(age_tab)
dob_entry.pack(pady=10)

age_result = tk.StringVar(value="Your age will appear here")

tk.Label(
    age_tab,
    textvariable=age_result,
    font=("Arial", 17, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE
).pack(pady=30)


def calculate_age():

    try:
        dob = datetime.strptime(
            dob_entry.get(),
            "%Y-%m-%d"
        ).date()

        today = date.today()

        if dob > today:
            raise ValueError("Date of birth cannot be in the future.")

        years = today.year - dob.year
        months = today.month - dob.month
        days = today.day - dob.day

        if days < 0:
            months -= 1

            if today.month == 1:
                previous_month = 12
                previous_year = today.year - 1
            else:
                previous_month = today.month - 1
                previous_year = today.year

            days += (
                date(today.year, today.month, 1)
                - date(previous_year, previous_month, 1)
            ).days

        if months < 0:
            years -= 1
            months += 12

        age_result.set(
            f"Your Age:\n{years} Years, {months} Months, {days} Days"
        )

    except ValueError as error:
        messagebox.showerror(
            "Date Error",
            str(error) if str(error) else "Use YYYY-MM-DD format."
        )


make_action_button(
    age_tab,
    "Calculate Age",
    calculate_age
).pack(pady=10)


# =========================================================
# TAB 4: BMI CALCULATOR
# =========================================================

bmi_tab = tk.Frame(notebook, bg=BG)
notebook.add(bmi_tab, text="BMI")

make_label(
    bmi_tab,
    "BMI Calculator",
    22,
    "white",
    True
).pack(pady=30)

bmi_frame = tk.Frame(bmi_tab, bg=BG)
bmi_frame.pack(pady=10)

make_label(bmi_frame, "Weight (kg)").grid(row=0, column=0, padx=10, pady=12)

weight_entry = make_entry(bmi_frame)
weight_entry.grid(row=0, column=1, padx=10, pady=12)

make_label(bmi_frame, "Height (cm)").grid(row=1, column=0, padx=10, pady=12)

height_entry = make_entry(bmi_frame)
height_entry.grid(row=1, column=1, padx=10, pady=12)

bmi_result = tk.StringVar(value="Your BMI will appear here")

tk.Label(
    bmi_tab,
    textvariable=bmi_result,
    font=("Arial", 17, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE
).pack(pady=25)


def calculate_bmi():

    try:
        weight = parse_positive(weight_entry, "weight")
        height = parse_positive(height_entry, "height")

        if height > 300 or weight > 700:
            raise ValueError("Please check your height and weight.")

        height_m = height / 100
        bmi = weight / (height_m ** 2)

        if bmi < 18.5:
            category = "Underweight"
        elif bmi < 25:
            category = "Normal weight"
        elif bmi < 30:
            category = "Overweight"
        else:
            category = "Obesity"

        bmi_result.set(
            f"Your BMI: {bmi:.2f}\nCategory: {category}"
        )

    except ValueError as error:
        messagebox.showerror("Input Error", str(error))


make_action_button(
    bmi_tab,
    "Calculate BMI",
    calculate_bmi
).pack(pady=10)


# =========================================================
# TAB 5: UNIT CONVERTER
# =========================================================

unit_tab = tk.Frame(notebook, bg=BG)
notebook.add(unit_tab, text="Unit Converter")

make_label(
    unit_tab,
    "Unit Converter",
    22,
    "white",
    True
).pack(pady=25)

unit_options = {
    "Length": ["Meters", "Kilometers", "Centimeters", "Miles", "Feet"],
    "Weight": ["Kilograms", "Grams", "Pounds"],
    "Temperature": ["Celsius", "Fahrenheit", "Kelvin"]
}

unit_frame = tk.Frame(unit_tab, bg=BG)
unit_frame.pack(pady=10)

make_label(unit_frame, "Conversion Type").grid(
    row=0, column=0, columnspan=2, pady=8
)

unit_type = ttk.Combobox(
    unit_frame,
    values=list(unit_options.keys()),
    state="readonly",
    width=20
)
unit_type.set("Length")
unit_type.grid(row=1, column=0, columnspan=2, pady=8)

unit_input = make_entry(unit_frame)
unit_input.grid(row=2, column=0, columnspan=2, pady=12)

from_unit = ttk.Combobox(unit_frame, state="readonly", width=18)
from_unit.grid(row=3, column=0, padx=8, pady=8)

to_unit = ttk.Combobox(unit_frame, state="readonly", width=18)
to_unit.grid(row=3, column=1, padx=8, pady=8)

unit_result = tk.StringVar(value="Your result will appear here")

tk.Label(
    unit_tab,
    textvariable=unit_result,
    font=("Arial", 16, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE,
    wraplength=550
).pack(pady=20)


def update_units(event=None):

    options = unit_options[unit_type.get()]

    from_unit["values"] = options
    to_unit["values"] = options

    from_unit.set(options[0])
    to_unit.set(options[1])

    unit_result.set("Your result will appear here")


unit_type.bind("<<ComboboxSelected>>", update_units)
update_units()


def convert_units():

    try:
        value = float(unit_input.get())

        if not math.isfinite(value):
            raise ValueError("Enter a valid number.")

        category = unit_type.get()
        source = from_unit.get()
        target = to_unit.get()

        if category == "Length":

            factors = {
                "Meters": 1,
                "Kilometers": 1000,
                "Centimeters": 0.01,
                "Miles": 1609.344,
                "Feet": 0.3048
            }

            converted = value * factors[source] / factors[target]

        elif category == "Weight":

            factors = {
                "Kilograms": 1,
                "Grams": 0.001,
                "Pounds": 0.45359237
            }

            converted = value * factors[source] / factors[target]

        else:

            if source == "Celsius":
                celsius = value
            elif source == "Fahrenheit":
                celsius = (value - 32) * 5 / 9
            else:
                celsius = value - 273.15

            if target == "Celsius":
                converted = celsius
            elif target == "Fahrenheit":
                converted = celsius * 9 / 5 + 32
            else:
                converted = celsius + 273.15

        unit_result.set(
            f"{value:g} {source} = {converted:.6g} {target}"
        )

    except (ValueError, KeyError):
        messagebox.showerror("Input Error", "Enter a valid number.")


make_action_button(
    unit_tab,
    "Convert Units",
    convert_units
).pack(pady=10)


# =========================================================
# TAB 6: GST CALCULATOR
# =========================================================

gst_tab = tk.Frame(notebook, bg=BG)
notebook.add(gst_tab, text="GST")

make_label(
    gst_tab,
    "GST Calculator",
    22,
    "white",
    True
).pack(pady=25)

gst_frame = tk.Frame(gst_tab, bg=BG)
gst_frame.pack(pady=10)

make_label(gst_frame, "Original Amount (₹)").grid(
    row=0, column=0, pady=12, padx=10
)

gst_amount_entry = make_entry(gst_frame)
gst_amount_entry.grid(row=0, column=1, pady=12, padx=10)

make_label(gst_frame, "GST Rate (%)").grid(
    row=1, column=0, pady=12, padx=10
)

gst_rate = ttk.Combobox(
    gst_frame,
    values=["0", "5", "12", "18", "28"],
    state="readonly",
    width=18
)
gst_rate.set("18")
gst_rate.grid(row=1, column=1, pady=12, padx=10)

gst_mode = tk.StringVar(value="Add GST")

tk.Radiobutton(
    gst_frame,
    text="Add GST",
    variable=gst_mode,
    value="Add GST",
    bg=BG,
    fg="white",
    selectcolor=PANEL,
    activebackground=BG,
    activeforeground="white"
).grid(row=2, column=0, pady=12)

tk.Radiobutton(
    gst_frame,
    text="Remove GST",
    variable=gst_mode,
    value="Remove GST",
    bg=BG,
    fg="white",
    selectcolor=PANEL,
    activebackground=BG,
    activeforeground="white"
).grid(row=2, column=1, pady=12)

gst_result = tk.StringVar(value="GST details will appear here")

tk.Label(
    gst_tab,
    textvariable=gst_result,
    font=("Arial", 15, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE,
    justify="center"
).pack(pady=20)


def calculate_gst():

    try:
        amount = parse_positive(
            gst_amount_entry,
            "amount",
            allow_zero=True
        )

        rate = float(gst_rate.get())

        if gst_mode.get() == "Add GST":

            gst = amount * rate / 100
            total = amount + gst

            gst_result.set(
                f"Original Amount: ₹{amount:.2f}\n"
                f"GST Amount: ₹{gst:.2f}\n"
                f"Final Amount: ₹{total:.2f}"
            )

        else:

            original = amount / (1 + rate / 100)
            gst = amount - original

            gst_result.set(
                f"Amount Including GST: ₹{amount:.2f}\n"
                f"Original Amount: ₹{original:.2f}\n"
                f"GST Included: ₹{gst:.2f}"
            )

    except ValueError as error:
        messagebox.showerror("Input Error", str(error))


make_action_button(
    gst_tab,
    "Calculate GST",
    calculate_gst
).pack(pady=10)


# =========================================================
# TAB 7: DISCOUNT CALCULATOR
# =========================================================

discount_tab = tk.Frame(notebook, bg=BG)
notebook.add(discount_tab, text="Discount")

make_label(
    discount_tab,
    "Discount Calculator",
    22,
    "white",
    True
).pack(pady=30)

discount_frame = tk.Frame(discount_tab, bg=BG)
discount_frame.pack(pady=10)

make_label(discount_frame, "Original Price (₹)").grid(
    row=0, column=0, padx=10, pady=12
)

price_entry = make_entry(discount_frame)
price_entry.grid(row=0, column=1, padx=10, pady=12)

make_label(discount_frame, "Discount (%)").grid(
    row=1, column=0, padx=10, pady=12
)

discount_entry = make_entry(discount_frame)
discount_entry.grid(row=1, column=1, padx=10, pady=12)

discount_result = tk.StringVar(value="Discount details will appear here")

tk.Label(
    discount_tab,
    textvariable=discount_result,
    font=("Arial", 16, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE,
    justify="center"
).pack(pady=30)


def calculate_discount():

    try:
        price = parse_positive(price_entry, "price", allow_zero=True)
        discount = parse_positive(
            discount_entry,
            "discount",
            allow_zero=True
        )

        if discount > 100:
            raise ValueError("Discount cannot exceed 100%.")

        savings = price * discount / 100
        final_price = price - savings

        discount_result.set(
            f"Original Price: ₹{price:.2f}\n"
            f"Discount: ₹{savings:.2f}\n"
            f"Final Price: ₹{final_price:.2f}"
        )

    except ValueError as error:
        messagebox.showerror("Input Error", str(error))


make_action_button(
    discount_tab,
    "Calculate Discount",
    calculate_discount
).pack(pady=10)


# =========================================================
# TAB 8: LOAN EMI CALCULATOR
# =========================================================

emi_tab = tk.Frame(notebook, bg=BG)
notebook.add(emi_tab, text="Loan EMI")

make_label(
    emi_tab,
    "Loan EMI Calculator",
    22,
    "white",
    True
).pack(pady=25)

emi_frame = tk.Frame(emi_tab, bg=BG)
emi_frame.pack(pady=10)

make_label(emi_frame, "Loan Amount (₹)").grid(
    row=0, column=0, padx=10, pady=12
)

loan_entry = make_entry(emi_frame)
loan_entry.grid(row=0, column=1, padx=10, pady=12)

make_label(emi_frame, "Annual Interest Rate (%)").grid(
    row=1, column=0, padx=10, pady=12
)

interest_entry = make_entry(emi_frame)
interest_entry.grid(row=1, column=1, padx=10, pady=12)

make_label(emi_frame, "Loan Duration (Years)").grid(
    row=2, column=0, padx=10, pady=12
)

duration_entry = make_entry(emi_frame)
duration_entry.grid(row=2, column=1, padx=10, pady=12)

emi_result = tk.StringVar(value="EMI details will appear here")

tk.Label(
    emi_tab,
    textvariable=emi_result,
    font=("Arial", 15, "bold"),
    bg=BG,
    fg=LIGHT_ORANGE,
    justify="center"
).pack(pady=25)


def calculate_emi():

    try:
        principal = parse_positive(loan_entry, "loan amount")

        annual_rate = parse_positive(
            interest_entry,
            "interest rate",
            allow_zero=True
        )

        years = parse_positive(duration_entry, "duration")

        if years > 100:
            raise ValueError("Please enter a reasonable loan duration.")

        months = int(years * 12)

        if months < 1:
            raise ValueError("Loan duration must be at least one month.")

        monthly_rate = annual_rate / (12 * 100)

        if monthly_rate == 0:
            emi = principal / months
        else:
            emi = (
                principal
                * monthly_rate
                * (1 + monthly_rate) ** months
                / ((1 + monthly_rate) ** months - 1)
            )

        total_payment = emi * months
        total_interest = total_payment - principal

        emi_result.set(
            f"Monthly EMI: ₹{emi:,.2f}\n"
            f"Total Interest: ₹{total_interest:,.2f}\n"
            f"Total Payment: ₹{total_payment:,.2f}\n"
            f"Number of Months: {months}"
        )

    except ValueError as error:
        messagebox.showerror("Input Error", str(error))


make_action_button(
    emi_tab,
    "Calculate EMI",
    calculate_emi
).pack(pady=10)


# =========================================================
# RUN APPLICATION
# =========================================================

root.mainloop()
