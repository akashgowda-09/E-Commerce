import os
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, session
from supabase_config import supabase
import uuid

app = Flask(__name__)
app.secret_key = "secret"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
# Create folder if not exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---------------- HOME ----------------
@app.route("/")
def index():
    return render_template("index.html")

# ---------------- LOGIN PAGE ----------------
@app.route("/login")
def login():
    return render_template("login.html")

# ---------------- CUSTOMER LOGIN ----------------
@app.route("/customer_login", methods=["GET", "POST"])
def customer_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = supabase.table("users").select("*").eq("email", email).eq("password", password).eq("role", "customer").execute()

        if user.data:
            session["user"] = user.data[0]
            return redirect("/products")

    return render_template("customer_login.html")

# ---------------- ADMIN LOGIN ----------------
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        admin = supabase.table("users").select("*").eq("email", email).eq("password", password).eq("role", "admin").execute()

        if admin.data:
            session["admin"] = admin.data[0]
            return redirect("/admin_dashboard")

    return render_template("admin_login.html")

# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        supabase.table("users").insert({
            "id": str(uuid.uuid4()),
            "name": request.form["name"],
            "email": request.form["email"],
            "password": request.form["password"],
            "role": "customer"
        }).execute()
        return redirect("/customer_login")

    return render_template("register.html")

# ---------------- FORGOT PASSWORD ----------------
@app.route("/forgot_password", methods=["GET","POST"])
def forgot_password():
    if request.method == "POST":
        supabase.table("users").update({
            "password": request.form["new_password"]
        }).eq("email", request.form["email"]).execute()

        return redirect("/customer_login")

    return render_template("forgot_password.html")

# ---------------- PRODUCTS ----------------
@app.route("/products")
def products():
    if "user" not in session:
        return redirect("/login")

    products = supabase.table("products").select("*").execute()
    return render_template("products.html", products=products.data)

# ---------------- PRODUCT DETAIL ----------------
@app.route("/product/<product_id>")
def product_detail(product_id):
    product = supabase.table("products").select("*").eq("id", product_id).execute()
    return render_template("product_detail.html", product=product.data[0])

# ---------------- ADD TO CART ----------------
@app.route("/add_to_cart/<product_id>")
def add_to_cart(product_id):
    supabase.table("cart").insert({
        "id": str(uuid.uuid4()),
        "user_id": session["user"]["id"],
        "product_id": product_id,
        "quantity": 1
    }).execute()
    return redirect("/cart")

# ---------------- CART ----------------
@app.route("/cart")
def cart():
    if "user" not in session:
        return redirect("/login")

    user_id = session["user"]["id"]

    cart_items = supabase.table("cart") \
        .select("id, quantity, products(id,name,price,image_url)") \
        .eq("user_id", user_id).execute()

    total = 0
    for item in cart_items.data:
        total += item["products"]["price"]

    return render_template("cart.html", cart=cart_items.data, total=total)

@app.route("/remove_from_cart/<cart_id>")
def remove_from_cart(cart_id):
    if "user" not in session:
        return redirect("/login")

    supabase.table("cart").delete().eq("id", cart_id).execute()
    return redirect("/cart")


# ---------------- BUY ----------------
@app.route("/buy/<product_id>", methods=["GET","POST"])
def buy(product_id):
    if request.method == "POST":
        supabase.table("orders").insert({
            "id": str(uuid.uuid4()),
            "user_id": session["user"]["id"],
            "product_id": product_id,
            "name": request.form["name"],
            "contact": request.form["contact"],
            "address": request.form["address"],
            "pincode": request.form["pincode"],
            "status": "delivering"
        }).execute()

        return redirect("/orders")

    return render_template("buy_now.html")

# ---------------- ORDERS ----------------
@app.route("/orders")
def orders():
    orders = supabase.table("orders").select("*, products(*)").eq("user_id", session["user"]["id"]).execute()
    return render_template("orders.html", orders=orders.data)

# ---------------- ADMIN DASHBOARD ----------------
@app.route("/admin_dashboard")
def admin_dashboard():
    if "admin" not in session:
        return redirect("/login")
    return render_template("admin_dashboard.html")

# ---------------- ADMIN PRODUCTS ----------------
@app.route("/admin_products")
def admin_products():
    if "admin" not in session:
        return redirect("/login")
    return render_template("admin_products_menu.html")

# ---------------- ALL PRODUCTS ----------------
@app.route("/admin_all_products")
def admin_all_products():
    if "admin" not in session:
        return redirect("/login")

    products = supabase.table("products").select("*").execute()
    return render_template("admin_products_list.html", products=products.data)

# ---------------- ADD PRODUCT ----------------
@app.route("/admin_add_product", methods=["GET", "POST"])
def admin_add_product():
    if request.method == "POST":
        name = request.form["name"]
        price = request.form["price"]
        description = request.form["description"]

        image = request.files["image"]

        if image and image.filename != "":
            filename = secure_filename(image.filename)
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image.save(image_path)

            image_url = f"/static/uploads/{filename}"
        else:
            image_url = ""

        supabase.table("products").insert({
            "name": name,
            "price": price,
            "description": description,
            "image_url": image_url
        }).execute()

        return redirect("/admin_products")

    return render_template("admin_add_product.html")


# ---------------- UPDATE PRODUCT ----------------
@app.route("/admin_update_products")
def admin_update_products():
    if "admin" not in session:
        return redirect("/login")

    products = supabase.table("products").select("*").execute()
    return render_template("admin_update_list.html", products=products.data)

@app.route("/admin/product/<id>")
def admin_product_detail(id):
    if "admin" not in session:
        return redirect("/login")

    product = supabase.table("products").select("*").eq("id", id).single().execute()

    return render_template("admin_product_detail.html", product=product.data)

# ---------------- UPDATE PRODUCT FORM ----------------
@app.route("/admin_update_product/<product_id>", methods=["GET", "POST"])
def admin_update_product(product_id):

    if "admin" not in session:
        return redirect("/login")

    if request.method == "POST":

        image = request.files["image"]

        if image and image.filename != "":
            filename = secure_filename(image.filename)
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image.save(image_path)
            image_url = "/" + image_path
        else:
            image_url = request.form["existing_image"]

        supabase.table("products").update({
            "name": request.form["name"],
            "price": request.form["price"],
            "description": request.form["description"],
            "image_url": image_url
        }).eq("id", product_id).execute()

        return redirect("/admin_update_products")

    product = supabase.table("products").select("*").eq("id", product_id).execute()

    return render_template("admin_update_product.html", product=product.data[0])

# ---------------- REMOVE PRODUCT LIST ----------------
@app.route("/admin_remove_products")
def admin_remove_products():
    if "admin" not in session:
        return redirect("/login")

    products = supabase.table("products").select("*").execute()
    return render_template("admin_remove_list.html", products=products.data)


# ---------------- REMOVE PRODUCT ----------------
@app.route("/admin_remove_product/<product_id>")
def admin_remove_product(product_id):
    if "admin" not in session:
        return redirect("/login")

    supabase.table("products").delete().eq("id", product_id).execute()
    return redirect("/admin_remove_products")


# ---------------- ADMIN ORDERS ----------------
@app.route("/admin_orders")
def admin_orders():
    if "admin" not in session:
        return redirect("/login")

    orders = supabase.table("orders") \
        .select("""
            id,
            status,
            name,
            contact,
            address,
            pincode,
            products(id,name,price,image_url),
            users(id,name,email)
        """) \
        .execute()

    return render_template("admin_orders.html", orders=orders.data)


# ---------------- MARK DELIVERED ----------------
@app.route("/mark_delivered/<order_id>")
def mark_delivered(order_id):
    supabase.table("orders").update({"status":"delivered"}).eq("id", order_id).execute()
    return redirect("/admin_orders")

# ---------------- ADMIN USERS ----------------
@app.route("/admin_users")
def admin_users():
    users = supabase.table("users").select("*").eq("role","customer").execute()
    return render_template("admin_users.html", users=users.data)

if __name__ == "__main__":
    app.run(debug=True)
