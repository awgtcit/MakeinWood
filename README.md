# MakeinWood — AI-Powered eCommerce Platform

A comprehensive, production-ready eCommerce platform built with Flask, featuring AI-powered capabilities, service bookings, dynamic theming, and enterprise-grade features.

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11 or 3.12** (recommended for production)
  - Python 3.14+ may have package compatibility issues
  - Download from [python.org](https://www.python.org/downloads/)
- **SQL Server** (2019+ or Azure SQL Database)
- **ODBC Driver 17 for SQL Server** ([Download](https://learn.microsoft.com/en-us/sql/connect/odbc/))
- **Redis** (optional, for background tasks)

### Installation

**One-Command Setup:**

```powershell
# Windows
.\start.bat

# Linux/Mac
chmod +x start.sh
./start.sh
```

The bootstrap script automatically handles:
- ✅ Virtual environment creation & activation
- ✅ Dependency installation
- ✅ .env file creation (from .env.example)
- ✅ Environment validation
- ✅ Application launch

**First-time setup:** Edit `.env` with your database password when prompted, then the app starts at `http://localhost:5000/setup`

---

### Manual Installation (Advanced)

If you prefer manual control:

1. **Create virtual environment:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # source .venv/bin/activate  # Linux/Mac
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment:**
   ```bash
   copy .env.example .env  # Windows
   # cp .env.example .env  # Linux/Mac
   ```

   Edit `.env` and update at minimum:
   - `DB_PASSWORD` — Your SQL Server password
   - `SECRET_KEY` — Change to a random secure key
   - `JWT_SECRET_KEY` — Change to a different random secure key

4. **Validate setup:**
   ```bash
   python validate.py --skip-db
   ```

5. **Run the application:**
   ```bash
   python app.py
   ```

   The app will start on `http://localhost:5000`

---

## 🧙‍♂️ Setup Wizard (First Run)

On first launch, you'll be redirected to the **Setup Wizard** at `/setup`. This guides you through initial configuration:

### Step 1: Welcome
- Introduction to the platform
- Overview of features
- Prerequisites checklist

### Step 2: Database Connection
- Enter SQL Server credentials
- Test connection
- Validates ODBC driver availability

### Step 3: Database Schema
- One-click migration execution
- Creates all 39 tables
- Imports default data (roles, permissions)

### Step 4: Admin Account
- Create first admin user
- Sets up authentication
- Generates JWT tokens

### Step 5: Store Configuration
- Store name, description, logo
- Currency, timezone, locale
- Contact information
- Initial theme colors

### Step 6: Complete
- Configuration saved to `instance/config.json`
- Restart app to enter normal mode
- Links to admin dashboard

**After setup:** Restart the app. It will detect `instance/config.json` and boot in normal mode.

---

## 📁 Project Structure

```
MakeinWood/
├── app.py                    # Application entry point (dual-mode boot)
├── views.py                  # Root routes (/, health check)
├── config.py                 # Configuration loader (env > instance > defaults)
├── wsgi.py                   # WSGI entry point for gunicorn
├── validate.py               # Startup validation script
├── requirements.txt          # Python dependencies
├── .env.example              # Environment template
├── .env                      # Your local config (git-ignored)
├── docker-compose.yml        # Docker orchestration
├── Dockerfile                # Container definition
│
├── auth/                     # Authentication & Authorization
│   ├── controllers.py        # /login, /logout, /register routes
│   ├── services.py           # JWT generation, password hashing
│   └── decorators.py         # @login_required, @require_permission
│
├── setup/                    # Setup Wizard
│   ├── controllers.py        # 5-step setup routes
│   └── services.py           # Database migration, config persistence
│
├── products/                 # Product Catalog
│   ├── controllers.py        # CRUD, search, categories, variants
│   ├── services.py           # Business logic, inventory
│   └── repository.py         # Database queries
│
├── orders/                   # Order Management
│   ├── controllers.py        # Order creation, status updates
│   ├── services.py           # Cart to order conversion, fulfillment
│   └── repository.py         # Order queries, history
│
├── customers/                # Customer Management
│   └── module.py             # CRUD, addresses, wishlists
│
├── bookings/                 # Service Booking System
│   └── module.py             # Time-slot management, availability
│
├── payments/                 # Payment Gateway Integration
│   ├── services.py           # Gateway orchestration
│   ├── webhooks.py           # Payment callbacks (Stripe, Razorpay)
│   └── gateways/
│       ├── base.py           # Abstract gateway interface
│       ├── stripe_gateway.py
│       ├── razorpay_gateway.py
│       └── cod_gateway.py
│
├── cms/                      # Content Management
│   └── module.py             # Pages, blogs, menus, banners
│
├── theme_engine/             # Dynamic Theming
│   ├── services.py           # Theme CRUD, token generation
│   ├── color_extractor.py   # Extract colors from logo images
│   ├── contrast_checker.py  # WCAG compliance validation
│   └── token_generator.py   # Generate design tokens (JSON)
│
├── ai/                       # AI Product Enrichment
│   └── module.py             # OpenAI GPT-4 powered descriptions, titles
│
├── social_agent/             # Conversational Commerce AI
│   ├── controllers.py        # Chat endpoint
│   ├── services.py           # Message handling, context management
│   ├── tools.py              # Product search, cart actions, order lookup
│   ├── conversation_flows.py # Intent detection, dialog flows
│   ├── state_machine.py      # Session state management
│   └── guardrails.py         # Content moderation, safety checks
│
├── analytics/                # Business Intelligence
│   └── module.py             # Revenue, top products, customer analytics
│
├── rules_engine/             # Business Rules Automation
│   ├── controllers.py        # Rule CRUD
│   └── engine.py             # Conditions evaluation, actions execution
│
├── communications/           # Notifications
│   └── module.py             # Email, SMS, WhatsApp templates & sending
│
├── admin/                    # Admin Dashboard
│   └── module.py             # Dashboard, reports, settings management
│
├── common/                   # Shared Utilities
│   ├── database.py           # Connection pool, query execution
│   ├── exceptions.py         # Custom errors (NotFoundError, etc.)
│   ├── responses.py          # Standardized API responses
│   ├── validators.py         # Marshmallow validators
│   ├── pagination.py         # paginate_query() helper
│   ├── audit.py              # Audit logging decorator
│   ├── security.py           # CORS, rate limiting
│   ├── transaction.py        # Database transaction decorator
│   └── observability.py      # Structured logging
│
├── templates/                # Jinja2 HTML Templates
│   ├── base.html             # Base layout
│   ├── auth/                 # Login, register
│   ├── storefront/           # Home, shop, product detail, cart, etc.
│   ├── admin/                # Admin panel pages
│   └── setup/                # Setup wizard steps
│
├── static/                   # Static Assets
│   └── css/
│       └── main.css          # Global styles
│
└── migrations/               # Database Schemas
    └── V1__initial_schema.sql  # 39 tables DDL
```

---

## 🎛️ Admin Dashboard

The admin panel provides 13 comprehensive management interfaces:

### 1. **Dashboard** (`/admin`)
- Revenue charts (daily, weekly, monthly)
- Order statistics (pending, completed, refunded)
- Top products by sales
- Customer growth trends

### 2. **Products** (`/admin/products`)
- Product CRUD (Create, Read, Update, Delete)
- Category management
- Variant configuration (size, color, etc.)
- Inventory tracking
- Bulk import/export
- AI-powered description generation

### 3. **Orders** (`/admin/orders`)
- Order list with filters (status, date range, customer)
- Order detail view (items, totals, shipping)
- Status updates (Pending → Processing → Shipped → Delivered)
- Refund processing
- Invoice generation

### 4. **Customers** (`/admin/customers`)
- Customer directory
- Profile details (name, email, phone)
- Order history per customer
- Address management
- Wishlist view

### 5. **Bookings** (`/admin/bookings`)
- Service booking calendar
- Time-slot availability management
- Booking confirmation/cancellation
- Customer notifications

### 6. **CMS** (`/admin/cms`)
- **Pages**: About, Contact, Terms, Privacy
- **Blogs**: Articles with rich text editor
- **Menus**: Header/footer navigation
- **Banners**: Homepage sliders

### 7. **Settings** (`/admin/settings`)
- Store name, logo, favicon
- Contact information
- Currency, timezone, locale
- Payment gateway configuration
- Email SMTP settings
- Social media links

### 8. **Theme** (`/admin/theme`)
- Active theme selection
- Color scheme customization
- Logo upload → automatic color extraction
- Design tokens export (JSON)
- Preview changes

### 9. **Rules Engine** (`/admin/rules`)
- Create business rules (IF condition THEN action)
- Conditions: Cart total, product quantity, customer type
- Actions: Apply discount, free shipping, send notification

### 10. **AI Tools** (`/admin/ai`)
- Product enrichment (generate descriptions)
- Bulk processing queue
- OpenAI API usage stats

### 11. **Social Agent** (`/admin/social-agent`)
- Configure AI assistant personality
- Manage conversation flows
- View chat history
- Analytics (intents, conversions)

### 12. **Roles & Permissions** (`/admin/roles`)
- Role management (Admin, Manager, Staff)
- Permission assignment (granular access control)
- User role assignment

### 13. **Audit Log** (`/admin/audit-log`)
- Complete activity history
- User actions (created, updated, deleted)
- Timestamp, IP address, user agent
- Searchable and filterable

---

## 🔌 API Endpoints (92+ Routes)

The platform exposes a comprehensive REST API. See [API_SPEC.md](API_SPEC.md) for complete documentation.

### Key Endpoint Groups:

- **Auth**: `/auth/login`, `/auth/register`, `/auth/logout`
- **Products**: `/products`, `/products/<id>`, `/products/search`, `/categories`
- **Orders**: `/orders`, `/orders/<id>`, `/orders/<id>/status`
- **Cart**: `/cart`, `/cart/add`, `/cart/update`, `/cart/remove`
- **Customers**: `/customers`, `/customers/<id>`, `/customers/<id>/orders`
- **Bookings**: `/bookings`, `/bookings/<id>`, `/bookings/availability`
- **Payments**: `/payments/process`, `/payments/webhook/<gateway>`
- **CMS**: `/cms/pages`, `/cms/blogs`, `/cms/menus`
- **Admin**: `/admin/*` (13 admin interfaces)
- **Setup**: `/setup/*` (5 setup wizard steps)

---

## 🤖 AI Features

### 1. **Product Enrichment** (`ai/module.py`)
- Powered by OpenAI GPT-4
- Generates SEO-friendly descriptions
- Creates compelling product titles
- Extracts key features
- Bulk processing support

### 2. **Social Agent** (`social_agent/`)
- Conversational commerce chatbot
- Natural language product search
- Cart management via chat
- Order status inquiries
- Personalized recommendations
- Tool integration:
  - `search_products()` — Find products
  - `get_product_details()` — Show specifications
  - `add_to_cart()` — Add items
  - `get_cart()` — View cart
  - `get_order_status()` — Track orders

### 3. **Theme Engine** (`theme_engine/`)
- Automatic color extraction from logo images
- WCAG contrast compliance checking
- Design token generation (primary, secondary, accent colors)
- JSON export for design systems

---

## 🔒 Security Features

- **JWT Authentication**: HS256 signed tokens, configurable expiry
- **Bcrypt Password Hashing**: Salted, adaptive hashing (12 rounds)
- **Role-Based Access Control (RBAC)**: Granular permissions (view, create, update, delete)
- **Audit Logging**: All CUD operations logged (user, timestamp, IP)
- **Rate Limiting**: Configurable per endpoint (default: 1000/min, login: 50/min)
- **CORS**: Configurable origins for API access
- **SQL Injection Protection**: Parameterized queries via pyodbc
- **XSS Protection**: Jinja2 auto-escaping, CSP headers
- **HTTPS Enforcement**: Redirect HTTP → HTTPS in production
- **Secret Management**: Environment variables, never committed to git

**Security Checklist:**
- [ ] Change `SECRET_KEY` in `.env` to a random 32+ character string
- [ ] Change `JWT_SECRET_KEY` to a different random string
- [ ] Use strong SQL Server password
- [ ] Enable HTTPS in production (Let's Encrypt / Azure App Service)
- [ ] Rotate API keys regularly (OpenAI, Stripe, Razorpay)
- [ ] Review audit logs weekly
- [ ] Keep dependencies updated (`pip list --outdated`)

---

## 🐳 Docker Deployment

### Quick Start

```bash
# Build and start containers
docker-compose up -d

# View logs
docker-compose logs -f web

# Stop containers
docker-compose down
```

### Container Setup

**docker-compose.yml** defines:
- **web**: Flask app (port 8000)
- **redis**: Background task queue

**Environment Variables:**
- Edit `docker-compose.yml` or create `.env` file
- Update `DB_SERVER` to your SQL Server hostname (use host.docker.internal for localhost)

### Production Considerations

- Use external SQL Server (Azure SQL, AWS RDS)
- Add Nginx reverse proxy for SSL termination
- Configure persistent volumes for logs
- Set `ENVIRONMENT=production` in `.env`
- Use secrets management (Azure Key Vault, AWS Secrets Manager)

---

## 🛠️ Troubleshooting

### Issue: "pyodbc.Error: Data source name not found"
**Solution**: Install ODBC Driver 17 from [Microsoft](https://learn.microsoft.com/en-us/sql/connect/odbc/). Verify with:
```bash
python -c "import pyodbc; print(pyodbc.drivers())"
```

### Issue: "Cannot connect to SQL Server"
**Solutions**:
- Check SQL Server is running: `services.msc` → SQL Server
- Enable TCP/IP in SQL Server Configuration Manager
- Allow port 1433 in firewall
- Use `localhost\SQLEXPRESS` if using SQL Express
- Verify credentials in `.env` are correct

### Issue: "ModuleNotFoundError: No module named 'flask'"
**Solution**: Install dependencies:
```bash
pip install -r requirements.txt
```

### Issue: Setup wizard redirects in a loop
**Solution**: Delete `instance/config.json` and restart the app. If issue persists, check database connectivity.

### Issue: "401 Unauthorized" on API calls
**Solutions**:
- Check token is included in `Authorization: Bearer <token>` header
- Verify token is not expired (default: 24 hours)
- Ensure token key is `miw_token` in localStorage (if using frontend)

### Issue: OpenAI API errors
**Solutions**:
- Verify `OPENAI_API_KEY` is set in `.env`
- Check API key is valid at [OpenAI Platform](https://platform.openai.com/)
- Ensure you have available credits/quota

### Issue: Payment webhook not working
**Solutions**:
- Use ngrok for local testing: `ngrok http 5000`
- Configure webhook URL in Stripe/Razorpay dashboard
- Verify webhook secret matches `.env` configuration

### Issue: Redis connection errors
**Solution**: Redis is optional. Comment out Celery imports in `app.py` if not using background tasks, or install Redis:
- Windows: [Download Redis](https://github.com/microsoftarchive/redis/releases)
- Linux: `sudo apt install redis-server`

---

## 📚 Database Schema

**39 Tables** organized into logical domains:

- **Auth**: users, roles, permissions, role_permissions, user_roles
- **Products**: products, categories, product_categories, product_images, product_variants, product_attributes, product_attribute_values, custom_product_fields
- **Orders**: orders, order_items, order_status_history, return_requests
- **Customers**: customers, addresses, wishlists, wishlist_items
- **Payments**: payment_transactions
- **Bookings**: services, service_slots, bookings
- **CMS**: cms_pages, cms_blogs, cms_menus, cms_menu_items, cms_banners
- **Communications**: notification_templates, notification_logs
- **Theme**: themes, theme_tokens
- **Rules**: rules, rule_conditions, rule_actions
- **AI**: product_enrichment_queue
- **Social**: social_agent_conversations, social_agent_messages
- **Analytics**: analytics_snapshots
- **Admin**: staff_members, audit_logs, carts, cart_items

See [migrations/V1__initial_schema.sql](migrations/V1__initial_schema.sql) for complete DDL.

---

## 🚀 Production Deployment

### Pre-Deployment Checklist

- [ ] Run `python validate.py` and fix any errors
- [ ] Update all secrets in `.env` (SECRET_KEY, JWT_SECRET_KEY, DB_PASSWORD)
- [ ] Set `ENVIRONMENT=production`
- [ ] Enable HTTPS (Let's Encrypt / cloud provider SSL)
- [ ] Configure production database (Azure SQL / AWS RDS)
- [ ] Set up Redis for background tasks
- [ ] Configure SMTP for email notifications
- [ ] Test payment gateway webhooks
- [ ] Enable audit logging
- [ ] Set up monitoring (Application Insights / Datadog)
- [ ] Configure backups (database, instance/config.json)
- [ ] Review security checklist above

### Azure Deployment

1. **Create Azure SQL Database**
2. **Create App Service** (Python 3.11+)
3. **Configure Application Settings** (environment variables)
4. **Deploy code**:
   ```bash
   az webapp up --name makeinwood --runtime PYTHON:3.11
   ```
5. **Run setup wizard** at `https://makeinwood.azurewebsites.net/setup`

### AWS Deployment

1. **Launch RDS SQL Server** instance
2. **Create Elastic Beanstalk** environment (Python 3.11)
3. **Set environment variables** in EB console
4. **Deploy**:
   ```bash
   eb init -p python-3.11 makeinwood
   eb create makeinwood-prod
   ```

---

## 🧪 Development

### Tech Stack

- **Framework**: Flask 3.0.0
- **Database**: SQL Server via pyodbc 5.1.0
- **Authentication**: PyJWT 2.8.0 + bcrypt 4.1.2
- **Validation**: marshmallow 3.20.2
- **AI**: openai 1.12.0 (GPT-4)
- **Background Jobs**: celery 5.3.6 + redis 5.0.1
- **Image Processing**: Pillow 10.2.0
- **Theming**: scikit-learn 1.4.0, colormath 3.0.0
- **Logging**: structlog 24.1.0

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run tests
pytest

# With coverage
pytest --cov=. --cov-report=html
```

### Code Style

```bash
# Install linters
pip install flake8 black

# Format code
black .

# Lint
flake8 .
```

---

## 📞 Support

For issues, questions, or feature requests:
- Check [Troubleshooting](#-troubleshooting) section
- Review [API_SPEC.md](API_SPEC.md) for endpoint documentation
- Check audit logs at `/admin/audit-log` for errors

---

## 📄 License

Proprietary — All rights reserved.
