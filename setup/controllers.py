"""
MakeinWood — Setup Wizard Controllers
Routes for the first-run setup wizard (/setup).

Flow:
  1. GET  /setup              → welcome page
  2. GET  /setup/database     → DB connection form
     POST /setup/database     → validate & test connection
  3. GET  /setup/tables       → show "create tables" step
     POST /setup/tables       → run migration DDL
  4. GET  /setup/admin        → admin account form
     POST /setup/admin        → create admin user
  5. GET  /setup/store        → store basics form
     POST /setup/store        → save settings & write config → redirect /login
"""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from config import is_setup_complete
from setup.services import (
    test_connection,
    create_database,
    run_migration,
    create_admin_user,
    save_store_settings,
    generate_secrets,
    write_instance_config,
    read_instance_config,
)

setup_bp = Blueprint("setup", __name__, url_prefix="/setup")


# ──────────────────────────────────────────────
# Guards
# ──────────────────────────────────────────────

@setup_bp.before_request
def _guard_already_configured():
    """If setup is already complete, redirect away from the wizard.
    The /setup/complete page is exempted so the final confirmation renders."""
    if is_setup_complete() and not request.path.endswith("/complete"):
        return redirect("/")


def _require_step(step_key: str, redirect_to: str):
    """Check that a previous step was completed (stored in session)."""
    if not session.get(step_key):
        flash("Please complete the previous step first.", "warning")
        return redirect(redirect_to)
    return None


# ──────────────────────────────────────────────
# Step 0 — Welcome
# ──────────────────────────────────────────────

@setup_bp.route("", methods=["GET"])
@setup_bp.route("/", methods=["GET"])
def welcome():
    return render_template("setup/welcome.html", step=0)


# ──────────────────────────────────────────────
# Step 1 — Database Connection
# ──────────────────────────────────────────────

@setup_bp.route("/database", methods=["GET"])
def database_form():
    # Pre-fill with any previously-entered values
    db = session.get("setup_db", {})
    return render_template("setup/database.html", step=1, db=db)


@setup_bp.route("/database", methods=["POST"])
def database_submit():
    db_config = {
        "DB_DRIVER": request.form.get("db_driver", "SQL Server"),
        "DB_SERVER": request.form.get("db_server", "localhost").strip(),
        "DB_PORT": request.form.get("db_port", "1433").strip(),
        "DB_NAME": request.form.get("db_name", "makeinwood").strip(),
        "DB_USER": request.form.get("db_user", "sa").strip(),
        "DB_PASSWORD": request.form.get("db_password", ""),
    }

    # Validate required fields
    if not db_config["DB_SERVER"] or not db_config["DB_USER"] or not db_config["DB_PASSWORD"]:
        flash("Server, username, and password are required.", "error")
        return render_template("setup/database.html", step=1, db=db_config)

    # Test connection to the SQL Server instance (connect to master)
    success, message = test_connection(db_config)
    if not success:
        flash(f"Connection failed: {message}", "error")
        return render_template("setup/database.html", step=1, db=db_config)

    # Store in session for next steps
    session["setup_db"] = db_config
    session["setup_step_db"] = True
    flash(message, "success")
    return redirect(url_for("setup.tables_form"))


# ──────────────────────────────────────────────
# Step 2 — Create Tables
# ──────────────────────────────────────────────

@setup_bp.route("/tables", methods=["GET"])
def tables_form():
    guard = _require_step("setup_step_db", url_for("setup.database_form"))
    if guard:
        return guard
    return render_template("setup/tables.html", step=2)


@setup_bp.route("/tables", methods=["POST"])
def tables_submit():
    guard = _require_step("setup_step_db", url_for("setup.database_form"))
    if guard:
        return guard

    db_config = session.get("setup_db", {})

    # Create the database first (if it doesn't exist)
    ok, msg = create_database(db_config)
    if not ok:
        flash(msg, "error")
        return render_template("setup/tables.html", step=2)

    # Run the migration
    ok, msg, table_count = run_migration(db_config)
    if not ok:
        flash(msg, "error")
        return render_template("setup/tables.html", step=2)

    session["setup_step_tables"] = True
    flash(msg, "success")
    return redirect(url_for("setup.admin_form"))


# ──────────────────────────────────────────────
# Step 3 — Admin Account
# ──────────────────────────────────────────────

@setup_bp.route("/admin", methods=["GET"])
def admin_form():
    guard = _require_step("setup_step_tables", url_for("setup.tables_form"))
    if guard:
        return guard
    return render_template("setup/admin.html", step=3)


@setup_bp.route("/admin", methods=["POST"])
def admin_submit():
    guard = _require_step("setup_step_tables", url_for("setup.tables_form"))
    if guard:
        return guard

    email = request.form.get("email", "").strip()
    password = request.form.get("password", "")
    confirm = request.form.get("confirm_password", "")
    first_name = request.form.get("first_name", "").strip()
    last_name = request.form.get("last_name", "").strip()

    # Validate
    errors = []
    if not email or "@" not in email:
        errors.append("Valid email is required.")
    if not first_name:
        errors.append("First name is required.")
    if not last_name:
        errors.append("Last name is required.")
    if len(password) < 8:
        errors.append("Password must be at least 8 characters.")
    if not any(c.isupper() for c in password):
        errors.append("Password must contain an uppercase letter.")
    if not any(c.islower() for c in password):
        errors.append("Password must contain a lowercase letter.")
    if not any(c.isdigit() for c in password):
        errors.append("Password must contain a digit.")
    if password != confirm:
        errors.append("Passwords do not match.")

    if errors:
        for e in errors:
            flash(e, "error")
        return render_template("setup/admin.html", step=3,
                               email=email, first_name=first_name, last_name=last_name)

    db_config = session.get("setup_db", {})
    ok, msg, user_id = create_admin_user(db_config, email, password, first_name, last_name)

    if not ok:
        flash(msg, "error")
        return render_template("setup/admin.html", step=3,
                               email=email, first_name=first_name, last_name=last_name)

    session["setup_step_admin"] = True
    session["setup_admin_email"] = email
    flash(msg, "success")
    return redirect(url_for("setup.store_form"))


# ──────────────────────────────────────────────
# Step 4 — Store Basics
# ──────────────────────────────────────────────

@setup_bp.route("/store", methods=["GET"])
def store_form():
    guard = _require_step("setup_step_admin", url_for("setup.admin_form"))
    if guard:
        return guard
    return render_template("setup/store.html", step=4)


@setup_bp.route("/store", methods=["POST"])
def store_submit():
    guard = _require_step("setup_step_admin", url_for("setup.admin_form"))
    if guard:
        return guard

    store_name = request.form.get("store_name", "MakeinWood").strip()
    store_email = request.form.get("store_email", "").strip()
    store_phone = request.form.get("store_phone", "").strip()
    store_currency = request.form.get("store_currency", "INR").strip()
    store_country = request.form.get("store_country", "IN").strip()

    if not store_name:
        flash("Store name is required.", "error")
        return render_template("setup/store.html", step=4)

    db_config = session.get("setup_db", {})

    # Save store settings to DB
    settings = {
        "store_name": store_name,
        "store_email": store_email or "hello@makeinwood.com",
        "store_phone": store_phone,
        "store_currency": store_currency,
        "store_country": store_country,
    }
    ok, msg = save_store_settings(db_config, settings)
    if not ok:
        flash(msg, "error")
        return render_template("setup/store.html", step=4)

    # Generate strong secrets
    new_secrets = generate_secrets()

    # Build instance config
    instance_cfg = {
        **db_config,
        **new_secrets,
        "APP_NAME": store_name,
        "setup_complete": True,
    }
    write_instance_config(instance_cfg)

    # Clear setup session data
    for key in list(session.keys()):
        if key.startswith("setup_"):
            session.pop(key, None)

    # Touch wsgi.py to trigger Flask's debug reloader so the app restarts
    # in normal mode (with all blueprints registered) after setup is complete.
    import pathlib
    wsgi_path = pathlib.Path(__file__).resolve().parent.parent / "wsgi.py"
    wsgi_path.touch()

    return redirect(url_for("setup.complete"))


# ──────────────────────────────────────────────
# Complete
# ──────────────────────────────────────────────

@setup_bp.route("/complete", methods=["GET"])
def complete():
    """Show success page — checks that config.json exists."""
    cfg = read_instance_config()
    if not cfg.get("setup_complete"):
        return redirect(url_for("setup.welcome"))
    return render_template("setup/complete.html", step=5, config=cfg)
