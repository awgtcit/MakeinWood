# MakeinWood — Complete Product & Engineering Specification

**Version:** 1.0.0  
**Date:** 2026-02-16  
**Status:** Blueprint — Ready for Implementation  

---

## 1) Executive Summary

**MakeinWood** is a production-grade AI-powered ecommerce platform for a business that sells handmade/custom wood products (furniture, décor, kitchenware, gifts) AND accepts service bookings (custom woodworking sessions, workshops, consultations, restoration services).

### What We're Building
A full-stack ecommerce + booking platform with:
- **Auto-theming** — upload a logo, the system extracts colors/style and generates a complete WCAG-compliant design system
- **Social Commerce Agent** — AI agent that ingests orders from WhatsApp, Instagram, Facebook, TikTok DMs/comments, conducts minimal-question conversations, creates draft orders, sends payment links, and tracks fulfillment
- **Multi-region, multi-currency, multi-language** support from day one
- **Admin console** rivaling Shopify Plus in capability: payment gateway management, RBAC, communications, tax/shipping/warehouses, feature flags, maintenance mode
- **AI-powered** product enrichment, semantic search, personalized recommendations, analytics insights, and policy-grounded support assistant

### Who It's For
- **Store Owner/Admin (Deployer):** Provides only app name + logo; gets a fully themed, production-ready store
- **Customers:** Browse products, book services, checkout with region-appropriate payment methods
- **Operations Staff:** Manage inventory, orders, warehouses, shipping
- **Support Agents:** Handle escalations from AI agent, customer inquiries
- **Marketing Team:** Campaigns, abandoned cart recovery, A/B testing, loyalty programs
- **Finance Team:** Payment reconciliation, tax reports, refund management

### Key Differentiators
1. **Zero-config theming** — logo → full design system in < 5 seconds
2. **Social Commerce Agent** — AI-first order capture across 4+ social channels
3. **Hybrid commerce** — products + bookings in a single platform
4. **Rules Engine governance** — every business decision flows through auditable rules
5. **Full audit trail** — append-only audit logs for every sensitive action

---

## 2) User Personas

### 2.1 Customer (End User)
- **Goals:** Browse products, book services, checkout quickly, track orders
- **Pain Points:** Slow sites, limited payment options, no social ordering
- **Behavior:** Shops on mobile (70%), expects < 3s page loads, uses social media heavily
- **Key Flows:** Browse → Add to Cart → Checkout → Track | Browse Services → Book → Pay → Attend

### 2.2 Admin (Store Owner)
- **Goals:** Full control of store operations, see sales analytics, manage staff
- **Pain Points:** Complex setup, no visibility into AI decisions
- **Behavior:** Daily dashboard checks, weekly reports, monthly strategy
- **Key Flows:** Setup Wizard → Configure Payments → Add Products → Launch Store

### 2.3 Operations Manager
- **Goals:** Fulfill orders, manage inventory, coordinate warehouses
- **Pain Points:** Stock discrepancies, multi-warehouse complexity, return processing
- **Key Flows:** View Orders → Pick/Pack → Ship → Update Tracking

### 2.4 Support Agent
- **Goals:** Resolve customer issues, handle AI escalations, process refunds
- **Pain Points:** Context switching, missing conversation history
- **Key Flows:** View Escalation → Read AI Context → Respond → Resolve/Escalate

### 2.5 Marketing Manager
- **Goals:** Run campaigns, recover abandoned carts, manage loyalty program
- **Pain Points:** Fragmented tools, no attribution
- **Key Flows:** Create Campaign → Target Segment → Send → Analyze

### 2.6 Finance Controller
- **Goals:** Reconcile payments, manage taxes, generate reports
- **Pain Points:** Multi-currency complexity, gateway discrepancies
- **Key Flows:** View Settlements → Reconcile → Export Reports → File Taxes

---

## 3) Page-by-Page UX/UI Spec — Customer Storefront

**Design Language:** Derived from MakeinWood logo analysis:
- **Style Direction:** Luxury/Artisan — warm wood tones, serif headings, generous whitespace
- **Palette (from logo):** Primary `#8B6914` (golden wood), Secondary `#5C3D0E` (dark walnut), Accent `#C49A3C` (light oak), Neutral `#F5F0E8` (cream), Text `#2D1A07` (espresso)
- **Typography:** Headings: Playfair Display (serif); Body: Source Sans Pro (sans-serif)
- **Radius:** 4px (subtle roundness — artisan feel); Shadows: soft, warm-toned
- **Spacing scale:** 4px base (4, 8, 12, 16, 24, 32, 48, 64, 96)

### 3.1 Homepage
**Components:**
- Hero banner (carousel, max 5 slides, autoplay 5s, pause on hover)
  - Headline (max 60 chars), subheadline (max 120 chars), CTA button
- Category grid (2×3 on desktop, 1×6 scroll on mobile)
- Featured products (4-col grid desktop, horizontal scroll mobile)
- "Book a Service" promo section with calendar icon
- Social proof section (reviews ticker)
- Newsletter signup (email input + CTA)
- Footer (links, contact, social icons, payment badges)

**States:**
- **Loading:** Skeleton screens matching layout structure
- **Empty:** "Coming soon — we're crafting something special" with illustration
- **Error:** Toast notification + retry button, page remains functional

**Microcopy Tone:** Warm, craftsmanlike. "Handcrafted for you" not "Products."

### 3.2 Product Listing Page (PLP)
**Components:**
- Breadcrumb navigation
- Filter sidebar (desktop) / bottom sheet (mobile):
  - Category, Price range (slider), Material, Finish, Availability, Rating
- Sort dropdown: Relevance | Price ↑↓ | Newest | Rating | Popularity
- Product cards: Image (1:1 aspect), Name, Price (with sale strikethrough), Rating stars, Quick-add button, Wishlist heart
- Pagination (infinite scroll mobile, numbered pages desktop)
- Semantic search bar with AI suggestions

**States:**
- **Loading:** Grid of skeleton cards
- **No results:** "No items match your filters. Try adjusting or [browse all products]"
- **Filter active:** Badge count on filter button, active filter chips above grid

### 3.3 Product Detail Page (PDP)
**Components:**
- Image gallery (zoom on hover desktop, pinch mobile, max 10 images)
- Product info: Name, Price, SKU, Availability badge
- Variant selectors (Wood type, Size, Finish — visual swatches where applicable)
- Quantity selector (min 1, max from inventory)
- Add to Cart (primary), Buy Now (secondary), Wishlist (tertiary)
- Tabs: Description | Specifications | Reviews | Shipping Info
- AI-enriched content badge: "✦ AI-enhanced description" (if applicable)
- Related products carousel
- "Seen on social" — UGC integration

**States:**
- **Out of stock:** Grayed "Add to Cart" → "Notify Me" button
- **Limited stock:** "Only 3 left!" urgency badge
- **Loading:** Skeleton with image placeholder
- **Error:** "Unable to load product. [Retry]"

### 3.4 Booking Page
**Components:**
- Service cards with image, name, duration, price
- Calendar date picker (blocked dates grayed)
- Time slot grid (30/60/90 min slots based on service)
- Service customization form (materials, dimensions if applicable)
- "Add to Cart" for booking confirmation
- Booking summary sidebar

**States:**
- **No slots available:** "Fully booked this week. [View next available]"
- **Loading:** Calendar skeleton + slot shimmer
- **Past date selected:** Auto-redirect to next available

### 3.5 Cart
**Components:**
- Line items: image thumbnail, name, variant, qty stepper, unit price, line total, remove
- Promo code input + apply button
- Order summary: Subtotal, Discount, Shipping estimate, Tax estimate, Total
- "Continue Shopping" (secondary), "Proceed to Checkout" (primary)
- Saved for later section
- Cross-sell suggestions ("Pairs well with...")

**States:**
- **Empty:** Wood-themed illustration + "Your cart is empty. [Start shopping]"
- **Promo error:** Inline red text "Invalid code" or "Expired"
- **Item unavailable:** Strikethrough + "This item is no longer available. [Remove]"

### 3.6 Checkout (Multi-step)
**Steps:** Shipping → Payment → Review → Confirmation

**Step 1 — Shipping:**
- Address form (auto-country detection, Google Places autocomplete)
- Saved addresses (logged-in users)
- Shipping method selection (rates from shipping rules engine)
- Gift message option

**Step 2 — Payment:**
- Payment methods dynamic by region/currency:
  - Cards (Visa/MC/Amex via Stripe/Razorpay)
  - Apple Pay / Google Pay (where available)
  - UPI / GPay India
  - Bank Transfer
  - Digital Wallets
  - COD (if eligible per rules engine)
- Saved payment methods (tokenized)
- Billing address (same as shipping checkbox)

**Step 3 — Review:**
- Full order summary, edit links back to each step
- Terms & conditions checkbox
- "Place Order" button (single-click guard with idempotency)

**Step 4 — Confirmation:**
- Order number, estimated delivery, tracking info
- Email confirmation sent notification
- "Continue Shopping" + "View Order" buttons
- Social share prompt

**States:**
- **Payment processing:** Full-screen loader with "Processing your payment..."
- **Payment failed:** Inline error + retry, alternative payment suggestion
- **Address validation error:** Field-level errors with suggestions

### 3.7 User Account
- Dashboard (recent orders, wishlist count, reward points)
- Order History (filterable, with status timeline per order)
- Addresses (CRUD, set default)
- Payment Methods (tokenized display, add/remove)
- Wishlist (grid view, move to cart)
- Bookings (upcoming/past, cancel/reschedule)
- Profile (name, email, phone, password change, MFA toggle)
- Communication Preferences (email/SMS/WhatsApp opt-in/out)

### 3.8 Search Results
- AI semantic search with "Did you mean...?" suggestions
- Results grid identical to PLP
- Search filters (same as PLP)
- "Search in bookings" toggle
- Recent searches (logged in users)

### 3.9 Static Pages
- About Us, Contact (form + map), FAQ (accordion), Policies (Privacy/Terms/Return/Shipping)
- All editable from Admin CMS
- SEO meta fields for each

---

## 4) Page-by-Page Admin Console Spec

### 4.1 Setup Wizard (First Run)
**Step 1 — Brand Identity:**
- App name (pre-filled: MakeinWood)
- Logo upload (PNG/SVG/JPG, max 5MB)
- Auto-theme generation preview with override controls
- Style direction override (auto-detected vs manual)

**Step 2 — Business Details:**
- Business name, address, phone, email
- Tax ID, business registration
- Default currency selection (with multi-currency enable)
- Default language (with multi-language enable)
- Timezone

**Step 3 — Payment Setup:**
- Gateway selection (Stripe, Razorpay, PayPal, etc.)
- API key entry (masked)
- Payment methods to enable per region
- COD rules configuration

**Step 4 — Shipping:**
- Warehouse addresses
- Shipping zones and rates
- Free shipping threshold
- Carrier integrations

**Step 5 — First Product/Service:**
- Quick product add form
- Quick booking service add form
- Import from CSV option

**Step 6 — Launch Checklist:**
- Domain connection
- SSL verification
- Test order recommendation
- "Go Live" toggle

### 4.2 Admin Dashboard
**Components:**
- KPI cards: Revenue (today/week/month), Orders, Customers, Conversion Rate
- Revenue chart (line, 7d/30d/90d/1y toggle)
- Recent orders table (last 10, quick-action buttons)
- Low stock alerts
- AI insights panel: "Returns up 15% — top reason: 'Wrong size'. Consider adding size guide."
- Social agent activity feed
- Quick actions: Add Product, Create Discount, View Reports

### 4.3 Products Management
- Products list (table with image, name, status, price, inventory, actions)
- Product create/edit form:
  - Basic: Title, Description (rich text), Media (drag-drop, reorder)
  - Pricing: Base price, Compare-at price, Cost, Tax category
  - Inventory: SKU, Barcode, Track quantity, Quantity per warehouse
  - Variants: Option groups (Size, Material, Color) → auto-generate variant matrix
  - SEO: Meta title, description, URL handle
  - AI Enrichment: "✦ Generate Description" button → preview → approve/edit
  - Tags, Categories, Collections
- Bulk actions: Edit prices, Update inventory, Archive, Delete
- Import/Export (CSV, with template download)

### 4.4 Bookings Management
- Calendar view (day/week/month)
- Service types CRUD (name, duration, price, capacity, buffer time)
- Availability manager (working hours, breaks, holidays, blocked dates)
- Booking list with status filters (Upcoming, In Progress, Completed, Cancelled, No-show)
- Reschedule/Cancel actions with customer notification

### 4.5 Orders Management
- Orders list (table with #, customer, total, payment status, fulfillment status, date)
- Filters: Status, Date range, Payment status, Fulfillment status, Channel (web/social)
- Order detail view:
  - Timeline (placed → paid → processing → shipped → delivered)
  - Customer info, Shipping address, Items with variants
  - Payment details, Transaction ID, Gateway
  - Notes (internal), Tags
  - Actions: Fulfill, Refund (full/partial), Cancel, Print packing slip, Resend confirmation
  - Social agent conversation (if originated from social)
- Draft orders (from social agent or manual)
- Returns & refunds queue

### 4.6 Customers
- Customer list with search, segment filters
- Customer detail: Profile, Order history, Lifetime value, Notes, Tags, Communication log
- Segments: New, Returning, VIP, At-risk, Custom
- Export

### 4.7 Payment Configuration
- Gateway management (add/remove/configure gateways)
- Payment methods matrix: Region × Currency × Method (toggle grid)
- COD eligibility rules (min/max order, regions, customer history)
- Settlement reports and reconciliation
- Webhook logs

### 4.8 Role Manager & Permissions
- Roles list: Super Admin, Admin, Manager, Support, Marketing, Finance, Custom
- Permission matrix (resource × action grid):
  - Resources: Products, Orders, Customers, Payments, Settings, Reports, Staff, Bookings
  - Actions: View, Create, Edit, Delete, Export, Approve
- Staff invitations (email invite with role assignment)
- Active sessions management
- Access logs (who accessed what, when, from where)

### 4.9 Communications
- Email templates (WYSIWYG editor):
  - Order confirmation, Shipping update, Delivery confirmation, Refund processed
  - Welcome, Password reset, Abandoned cart, Review request, Booking confirmation
- SMS templates (character count, merge tags)
- WhatsApp templates (must follow WhatsApp Business API template rules)
- Provider configuration: SMTP, SendGrid, Twilio, WhatsApp Business API
- Test send functionality

### 4.10 Content & Pages
- Page builder (blocks-based: Hero, Text, Image, Video, Product Grid, CTA, FAQ)
- Navigation menu editor (header, footer, mobile)
- Blog/Articles (title, body, featured image, SEO, publish/draft/schedule)
- Policy pages (auto-generated templates for Privacy, Terms, Returns, Shipping)

### 4.11 Settings
- General: Store name, logo, favicon, contact info, timezone
- Tax: Tax rates by region, Tax-inclusive/exclusive pricing, Tax categories
- Shipping: Zones, Rates, Free shipping rules, Warehouses CRUD
- Return rules: Window (days), Conditions, Restocking fee, Auto-approve threshold
- Feature flags: Toggle features on/off (reviews, wishlist, bookings, social agent, etc.)
- Maintenance mode: Toggle with custom message, allow admin access

### 4.12 Analytics & Reports
- Sales report (by date, product, category, channel, region)
- Inventory report (stock levels, reorder points, dead stock)
- Customer report (acquisition, retention, LTV cohorts)
- AI Insights dashboard:
  - Return reasons analysis
  - Inventory risk predictions
  - Customer churn indicators
  - Revenue forecasting
- Export to CSV/PDF

### 4.13 Theme Manager
- Current theme preview (light + dark)
- Design token editor (colors, fonts, spacing, radius, shadows)
- Version history (revert to previous theme)
- "Regenerate from logo" button
- Custom CSS override panel

---

## 5) Theme Engine Specification

### 5.1 Algorithm Steps

```
INPUT: Logo image file (PNG/SVG/JPG)
OUTPUT: Complete design token set (JSON)

STEP 1 — Color Extraction:
  1.1 Convert image to RGB pixel array
  1.2 Run K-means clustering (k=5) on pixel colors, weighted by prominence
  1.3 Sort clusters by area coverage → [dominant, secondary, tertiary, accent1, accent2]
  1.4 Map to semantic roles:
       - Primary: Most prominent non-neutral color
       - Secondary: Second most prominent non-neutral
       - Accent: Highest saturation color
       - Neutral: Lowest saturation cluster
       - Background: Lightest cluster → adapt to near-white

STEP 2 — WCAG Contrast Adjustment:
  2.1 For each text-on-background pair, compute contrast ratio (WCAG 2.1 formula)
  2.2 If ratio < 4.5:1 (AA normal text) or < 3:1 (AA large text):
       - Darken/lighten the foreground by stepping L* in CIELAB space
       - Recheck ratio, iterate until compliant
  2.3 Generate accessible variant for each color:
       {color}-on-light, {color}-on-dark

STEP 3 — Palette Expansion:
  3.1 For each semantic color, generate scale (50–950) using OKLCH interpolation
  3.2 Generate light theme: background=50, surface=100, text=900
  3.3 Generate dark theme: background=900, surface=800, text=50
  3.4 Generate semantic colors: success=#2D7D46, warning=#C77C14, error=#C23A22, info=#2563EB (adjusted to harmonize with primary hue)

STEP 4 — Style Direction Classification:
  4.1 Analyze logo characteristics:
       - Color temperature (warm → luxury/artisan, cool → tech/modern)
       - Complexity (simple → minimal, complex → playful)
       - Saturation (high → playful, low → luxury)
       - Symmetry (symmetric → classic, asymmetric → modern)
  4.2 For MakeinWood: Warm + Medium complexity + Medium saturation + Symmetric
       → Classification: "Luxury/Artisan"
  4.3 Map to typography, radius, shadow presets (see token schema)

STEP 5 — Typography Selection:
  5.1 Based on style direction:
       - Luxury/Artisan: Heading=Playfair Display, Body=Source Sans Pro
       - Modern: Heading=Inter, Body=Inter
       - Minimal: Heading=DM Sans, Body=DM Sans
       - Playful: Heading=Poppins, Body=Nunito
       - Tech: Heading=JetBrains Mono, Body=Inter
  5.2 Generate type scale (1.25 ratio): 12, 14, 16, 20, 24, 30, 36, 48, 60, 72

STEP 6 — Token Assembly:
  6.1 Merge all computed values into token JSON (see schema below)
  6.2 Validate all contrast pairs
  6.3 Store as theme version with timestamp
```

### 5.2 Token JSON Schema

```json
{
  "version": "1.0.0",
  "generated_at": "2026-02-16T00:00:00Z",
  "source_logo_hash": "sha256:...",
  "style_direction": "luxury-artisan",
  "colors": {
    "light": {
      "primary": { "50": "#FFF8E7", "100": "#FFEFC0", "..._to_950": "..." , "DEFAULT": "#8B6914" },
      "secondary": { "DEFAULT": "#5C3D0E", "...scale": "..." },
      "accent": { "DEFAULT": "#C49A3C" },
      "background": "#FFFBF5",
      "surface": "#FFF8F0",
      "surface-variant": "#F5F0E8",
      "on-background": "#2D1A07",
      "on-surface": "#3D2B12",
      "on-primary": "#FFFFFF",
      "on-secondary": "#FFFFFF",
      "success": "#2D7D46",
      "warning": "#C77C14",
      "error": "#C23A22",
      "info": "#2563EB",
      "border": "#E0D5C4",
      "muted": "#A89880"
    },
    "dark": {
      "primary": { "DEFAULT": "#C49A3C" },
      "secondary": { "DEFAULT": "#D4A84B" },
      "accent": { "DEFAULT": "#E8C06A" },
      "background": "#1A1208",
      "surface": "#2D2418",
      "surface-variant": "#3D3428",
      "on-background": "#F5F0E8",
      "on-surface": "#E8DDD0",
      "on-primary": "#1A1208",
      "on-secondary": "#1A1208",
      "success": "#4ADE80",
      "warning": "#FBBF24",
      "error": "#F87171",
      "info": "#60A5FA",
      "border": "#5C4D38",
      "muted": "#8B7D68"
    }
  },
  "typography": {
    "font_heading": "Playfair Display",
    "font_body": "Source Sans Pro",
    "font_mono": "JetBrains Mono",
    "scale": {
      "xs": "0.75rem",
      "sm": "0.875rem",
      "base": "1rem",
      "lg": "1.25rem",
      "xl": "1.5rem",
      "2xl": "1.875rem",
      "3xl": "2.25rem",
      "4xl": "3rem",
      "5xl": "3.75rem",
      "6xl": "4.5rem"
    },
    "line_height": { "tight": 1.25, "normal": 1.5, "relaxed": 1.75 },
    "font_weight": { "normal": 400, "medium": 500, "semibold": 600, "bold": 700 }
  },
  "spacing": {
    "unit": "0.25rem",
    "scale": [0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 56, 64]
  },
  "radius": {
    "none": "0",
    "sm": "0.125rem",
    "DEFAULT": "0.25rem",
    "md": "0.375rem",
    "lg": "0.5rem",
    "xl": "0.75rem",
    "2xl": "1rem",
    "full": "9999px"
  },
  "shadows": {
    "sm": "0 1px 2px rgba(45,26,7,0.05)",
    "DEFAULT": "0 1px 3px rgba(45,26,7,0.1), 0 1px 2px rgba(45,26,7,0.06)",
    "md": "0 4px 6px rgba(45,26,7,0.07), 0 2px 4px rgba(45,26,7,0.06)",
    "lg": "0 10px 15px rgba(45,26,7,0.1), 0 4px 6px rgba(45,26,7,0.05)",
    "xl": "0 20px 25px rgba(45,26,7,0.1), 0 8px 10px rgba(45,26,7,0.04)"
  },
  "transitions": {
    "fast": "150ms ease",
    "normal": "250ms ease",
    "slow": "400ms ease"
  },
  "breakpoints": {
    "sm": "640px",
    "md": "768px",
    "lg": "1024px",
    "xl": "1280px",
    "2xl": "1536px"
  }
}
```

### 5.3 Accessibility Contrast Strategy
- All text/background pairs MUST meet WCAG AA (4.5:1 normal, 3:1 large)
- Interactive elements (buttons, links) MUST meet 3:1 against adjacent colors
- Focus indicators: 2px solid outline with 3:1 contrast
- Color is NEVER the sole differentiator (always paired with icon/text/pattern)
- Theme engine runs automated contrast audit on every token generation
- Admin receives warning if any manual override breaks contrast compliance

### 5.4 Admin Override Workflow
1. Auto-generated theme is presented as "Recommended" with preview
2. Admin can override any token via the Theme Editor
3. Changes trigger real-time preview
4. Contrast violations show inline warnings: "⚠ This color fails WCAG AA with the current background"
5. Admin can "Accept Risk" or adjust
6. Every save creates a new theme version
7. Version history shows diff between versions
8. "Reset to Auto" reverts to logo-derived theme

---

## 6) Social Commerce Agent Specification

### 6.1 Supported Channels
| Channel | Ingestion Method | Response Method | Media Support |
|---------|-----------------|-----------------|---------------|
| WhatsApp | WhatsApp Business API (webhooks) | API reply | Images, Documents |
| Instagram | Instagram Graph API (webhooks) | API reply | Images, Stories |
| Facebook | Messenger Platform (webhooks) | API reply | Images, Carousel |
| TikTok | TikTok Shop API / Comments API | API reply | Text only |

### 6.2 Conversation State Machine

```
States:
  IDLE → GREETING → INTENT_DETECTION → PRODUCT_DISCOVERY → VARIANT_SELECTION →
  QUANTITY_CONFIRMATION → ADDRESS_COLLECTION → PAYMENT_METHOD → DRAFT_ORDER →
  PAYMENT_PENDING → PAYMENT_CONFIRMED → FULFILLMENT_UPDATE → COMPLETED

  At any state:
    → HUMAN_ESCALATION (if requested or confidence < 0.6 or sensitive topic)
    → ERROR_RECOVERY (if API failure or invalid input)

Transitions:
  IDLE → GREETING:
    trigger: Incoming message
    action: Detect language, send welcome

  GREETING → INTENT_DETECTION:
    trigger: User response
    action: Classify intent (order/inquiry/support/booking/other)
    branch:
      - order → PRODUCT_DISCOVERY
      - booking → BOOKING_FLOW (parallel state machine)
      - support → SUPPORT_FLOW (hand off to support agent)
      - inquiry → PRODUCT_DISCOVERY (informational)
      - other → HUMAN_ESCALATION

  PRODUCT_DISCOVERY → VARIANT_SELECTION:
    trigger: Product identified (semantic match score > 0.8)
    action: Present product with variants, images

  VARIANT_SELECTION → QUANTITY_CONFIRMATION:
    trigger: Variant selected
    action: Confirm quantity, show price

  QUANTITY_CONFIRMATION → ADDRESS_COLLECTION:
    trigger: Quantity confirmed
    action: Ask for delivery address (or offer pickup)
    skip_if: Returning customer with saved address → confirm

  ADDRESS_COLLECTION → PAYMENT_METHOD:
    trigger: Address confirmed
    action: Present eligible payment methods (per region rules)

  PAYMENT_METHOD → DRAFT_ORDER:
    trigger: Method selected
    action: Create draft order, generate summary

  DRAFT_ORDER → PAYMENT_PENDING:
    trigger: Customer confirms order summary
    action:
      - If COD: → directly to PAYMENT_CONFIRMED (with COD flag)
      - If online: → Send payment link, start 30-min timer

  PAYMENT_PENDING → PAYMENT_CONFIRMED:
    trigger: Payment webhook received
    action: Send confirmation, receipt, estimated delivery

  PAYMENT_CONFIRMED → FULFILLMENT_UPDATE:
    trigger: Order status changes
    action: Send proactive updates (shipped, out for delivery, delivered)

  FULFILLMENT_UPDATE → COMPLETED:
    trigger: Delivery confirmed
    action: Send thank you, request review, offer loyalty points
```

### 6.3 Message Templates

**Greeting (EN):**
```
👋 Welcome to MakeinWood! I'm your shopping assistant.

I can help you:
🛒 Place an order
📅 Book a service
❓ Answer questions about our products

What would you like to do today?
```

**Product Found:**
```
I found this for you:

🪵 {product_name}
💰 {price} {currency}
📏 Available in: {variants}
📦 {availability}

Would you like to order this? If so, which {variant_type} do you prefer?
```

**Order Summary:**
```
Here's your order summary:

📋 Order #{draft_order_id}
{line_items}
📍 Delivery to: {address}
🚚 Shipping: {shipping_method} ({shipping_cost})
💰 Total: {total} {currency}

Payment method: {payment_method}

Does everything look correct? Reply YES to confirm.
```

**Payment Link:**
```
Great! Here's your secure payment link:
🔗 {payment_link}

This link expires in 30 minutes.
💡 Tip: You can also pay via {alternative_methods}
```

### 6.4 Escalation Rules
1. **Explicit request:** Customer says "talk to a human/agent/person" → immediate escalation
2. **Low confidence:** Intent confidence < 0.6 for 2 consecutive messages → escalate
3. **Frustration detection:** Sentiment score < -0.5 or profanity detected → escalate
4. **Sensitive topics:** Complaints, refund disputes, damaged goods → escalate
5. **Loop detection:** Same state revisited 3+ times → escalate
6. **Timeout:** No response for 4 hours → pause, send follow-up, 24h → close
7. **Payment issues:** Failed payment after 2 retries → escalate

**Escalation message:**
```
I'm connecting you with a team member who can help further. They'll have our full conversation for context. Please hold on! 🙏
```

### 6.5 Payment Link & COD Flows

**Online Payment Flow:**
1. Draft order created → generate payment link via gateway (Stripe Checkout / Razorpay Payment Link)
2. Send link to customer via channel
3. Listen for webhook: `payment_intent.succeeded` or `payment.captured`
4. On success: confirm order, send receipt
5. On failure: notify customer, offer retry or alternative method
6. On expiry (30 min): send reminder, offer new link
7. After 3 expired links: offer COD if eligible

**COD Flow:**
1. Check COD eligibility (rules engine):
   - Order total within COD limits
   - Region supports COD
   - Customer has no COD abuse history
2. If eligible: Mark order as COD, create confirmed order
3. Send order confirmation with COD label
4. On delivery: Delivery agent collects payment
5. Mark as paid when delivery partner confirms collection
6. If COD rejected: Inform customer, offer online payment

### 6.6 Safety Rules & Guardrails
1. **NEVER** request: OTP, passwords, full card numbers, CVV, bank PINs
2. **NEVER** store raw card data in conversation logs
3. **PII handling:** Addresses stored in encrypted fields, phone numbers masked in logs
4. **Payment links:** Always HTTPS, short-lived (30 min), single-use
5. **Content moderation:** Filter/block inappropriate, violent, or harmful messages
6. **Rate limiting:** Max 60 messages/minute per conversation, max 10 orders/hour per customer
7. **Compliance messages:** Include "This is an AI assistant" disclaimer in first message
8. **Opt-out:** Customer can say "stop" to unsubscribe from proactive messages
9. **Data retention:** Conversation logs retained 90 days, then anonymized
10. **Hallucination guard:** Product info ONLY from database, never generated; prices ONLY from catalog

---

## 7) Backend Architecture

### 7.1 Module Boundaries

```
makeinwood/
├── app.py                          # Flask app factory
├── config.py                       # Environment-based configuration
├── extensions.py                   # Flask extensions initialization
├── wsgi.py                         # WSGI entry point
│
├── auth/                           # Authentication module
│   ├── controllers.py              # Login, register, MFA endpoints
│   ├── services.py                 # Auth business logic
│   ├── middleware.py               # JWT validation, session management
│   └── decorators.py               # @require_auth, @require_permissions
│
├── rbac/                           # Role-Based Access Control
│   ├── controllers.py
│   ├── services.py
│   ├── repository.py
│   └── models.py                   # Role, Permission, RolePermission
│
├── products/                       # Product management
│   ├── controllers.py
│   ├── services.py
│   ├── repository.py
│   └── models.py
│
├── bookings/                       # Booking/appointment management
│   ├── controllers.py
│   ├── services.py
│   ├── repository.py
│   └── models.py
│
├── orders/                         # Order management
│   ├── controllers.py
│   ├── services.py
│   ├── repository.py
│   └── models.py
│
├── customers/                      # Customer management
│   ├── controllers.py
│   ├── services.py
│   ├── repository.py
│   └── models.py
│
├── payments/                       # Payment processing
│   ├── controllers.py
│   ├── services.py
│   ├── repository.py
│   ├── gateways/                   # Gateway adapters
│   │   ├── base.py                 # Abstract gateway interface
│   │   ├── stripe_gateway.py
│   │   ├── razorpay_gateway.py
│   │   ├── paypal_gateway.py
│   │   └── cod_gateway.py
│   └── webhooks.py                 # Webhook handlers
│
├── social_agent/                   # Social Commerce Agent
│   ├── controllers.py              # Webhook receivers for each channel
│   ├── services.py                 # Agent orchestrator
│   ├── state_machine.py            # Conversation state management
│   ├── channels/                   # Channel adapters
│   │   ├── base.py
│   │   ├── whatsapp.py
│   │   ├── instagram.py
│   │   ├── facebook.py
│   │   └── tiktok.py
│   ├── tools.py                    # Tool definitions for LLM
│   ├── guardrails.py               # Safety checks
│   └── repository.py
│
├── theme_engine/                   # Logo → Design System
│   ├── controllers.py
│   ├── services.py
│   ├── color_extractor.py          # K-means color extraction
│   ├── contrast_checker.py         # WCAG compliance
│   ├── token_generator.py          # Design token assembly
│   └── repository.py
│
├── ai/                             # AI features
│   ├── search.py                   # Semantic search
│   ├── recommendations.py          # Personalized recommendations
│   ├── content_enrichment.py       # Product description generation
│   ├── analytics_insights.py       # AI-powered analytics
│   ├── support_assistant.py        # Policy-grounded support bot
│   └── prompts.py                  # Prompt templates
│
├── communications/                 # Email/SMS/WhatsApp
│   ├── controllers.py
│   ├── services.py
│   ├── providers/
│   │   ├── smtp.py
│   │   ├── sendgrid.py
│   │   ├── twilio.py
│   │   └── whatsapp_business.py
│   ├── templates.py
│   └── repository.py
│
├── rules_engine/                   # Business rules governance
│   ├── engine.py                   # Rule evaluator
│   ├── rules/                      # Rule definitions
│   │   ├── payment_rules.py
│   │   ├── shipping_rules.py
│   │   ├── refund_rules.py
│   │   ├── pricing_rules.py
│   │   └── cod_rules.py
│   ├── repository.py
│   └── models.py
│
├── cms/                            # Content management
│   ├── controllers.py
│   ├── services.py
│   └── repository.py
│
├── analytics/                      # Reports & analytics
│   ├── controllers.py
│   ├── services.py
│   └── repository.py
│
├── admin/                          # Admin-specific controllers
│   ├── controllers.py
│   ├── settings_service.py
│   └── feature_flags.py
│
├── common/                         # Shared infrastructure
│   ├── database.py                 # Connection pooling, pyodbc setup
│   ├── transaction.py              # Transaction manager
│   ├── audit.py                    # Audit logging
│   ├── exceptions.py               # Custom exceptions
│   ├── validators.py               # Input validation
│   ├── pagination.py               # Pagination helper
│   ├── cache.py                    # Redis cache wrapper
│   ├── rate_limiter.py             # Rate limiting
│   ├── idempotency.py              # Idempotency key handling
│   ├── security.py                 # Encryption, hashing, PII masking
│   ├── observability.py            # Logging, tracing, metrics
│   └── responses.py                # Standard response formats
│
├── migrations/                     # Database migrations
│   └── *.sql
│
├── static/                         # Static assets
│   ├── css/
│   ├── js/
│   └── images/
│
├── templates/                      # Jinja2 templates
│   ├── storefront/
│   ├── admin/
│   └── emails/
│
├── tests/                          # Test suite
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── requirements.txt
├── .env.example
└── README.md
```

### 7.2 Request Lifecycle

```
Client Request
  │
  ▼
[Flask WSGI] ─── Rate Limiter (429 if exceeded)
  │
  ▼
[CORS Middleware] ─── Origin validation
  │
  ▼
[Request ID Middleware] ─── Generate UUID, attach to request context
  │
  ▼
[Authentication Middleware] ─── JWT validation
  │                             - Extract token from Authorization header
  │                             - Validate signature, expiry
  │                             - Attach user context to g.current_user
  │                             - For public routes: skip (decorator-based)
  │
  ▼
[Authorization Decorator] ─── @require_permissions('products.create')
  │                            - Check user role permissions
  │                            - Check resource-level access
  │                            - 403 if insufficient
  │
  ▼
[Controller] ─── Input validation (marshmallow schemas)
  │               - Parse + validate request body/query
  │               - Return 400 with field errors if invalid
  │               - Call service layer
  │
  ▼
[Service Layer] ─── Business logic orchestration
  │                  - Coordinate multiple repositories
  │                  - Call Rules Engine for governance decisions
  │                  - Call external services (payment, AI, email)
  │                  - No direct DB access
  │
  ▼
[Rules Engine] ─── Evaluate business rules
  │                 - Payment eligibility
  │                 - COD eligibility
  │                 - Refund eligibility
  │                 - Pricing rules
  │                 - Return result: ALLOW/DENY + reason
  │
  ▼
[Repository] ─── Data access layer
  │               - SQL query construction (parameterized)
  │               - CRUD operations
  │               - No business logic
  │
  ▼
[Transaction Manager] ─── begin() → execute → commit() / rollback()
  │                       - Context manager pattern
  │                       - Automatic rollback on exception
  │                       - Connection from pool
  │
  ▼
[Audit Logger] ─── append_audit_log(action, actor, resource, diff, ip, timestamp)
  │                - Append-only table
  │                - Async write (non-blocking)
  │                - PII masking in log data
  │
  ▼
[Response Builder] ─── Standard JSON envelope:
                       {
                         "success": true,
                         "data": {...},
                         "meta": { "request_id": "...", "timestamp": "..." },
                         "errors": null
                       }
```

### 7.3 Service / Repository / Transaction Manager Pattern

```python
# Service Layer (example: OrderService)
class OrderService:
    def __init__(self, order_repo, product_repo, payment_service, rules_engine, audit_logger):
        self.order_repo = order_repo
        self.product_repo = product_repo
        self.payment_service = payment_service
        self.rules_engine = rules_engine
        self.audit_logger = audit_logger

    def create_order(self, customer_id, cart_items, shipping_address, payment_method):
        # 1. Validate via rules engine
        eligibility = self.rules_engine.evaluate('payment_eligibility', {
            'customer_id': customer_id,
            'payment_method': payment_method,
            'total': calculated_total,
            'region': shipping_address.country
        })
        if not eligibility.allowed:
            raise BusinessRuleViolation(eligibility.reason)

        # 2. Execute in transaction
        with TransactionManager() as txn:
            # 3. Reserve inventory
            for item in cart_items:
                self.product_repo.decrement_stock(item.product_id, item.variant_id, item.qty, txn)

            # 4. Create order
            order = self.order_repo.create(customer_id, cart_items, shipping_address, txn)

            # 5. Process payment
            payment = self.payment_service.charge(order, payment_method, txn)

            # 6. Audit log
            self.audit_logger.log('order.created', actor_id=customer_id,
                                  resource_type='order', resource_id=order.id,
                                  details={'total': order.total, 'items': len(cart_items)})

            txn.commit()

        return order

# Repository (example)
class OrderRepository:
    def create(self, customer_id, items, address, txn):
        cursor = txn.cursor()
        cursor.execute("""
            INSERT INTO orders (customer_id, status, shipping_address_id, total, currency, created_at)
            OUTPUT INSERTED.id
            VALUES (?, 'pending', ?, ?, ?, GETUTCDATE())
        """, (customer_id, address.id, total, currency))
        order_id = cursor.fetchone()[0]

        for item in items:
            cursor.execute("""
                INSERT INTO order_items (order_id, product_id, variant_id, quantity, unit_price)
                VALUES (?, ?, ?, ?, ?)
            """, (order_id, item.product_id, item.variant_id, item.qty, item.price))

        return Order(id=order_id, ...)

# Transaction Manager
class TransactionManager:
    def __enter__(self):
        self.conn = ConnectionPool.get()
        self.conn.autocommit = False
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.conn.rollback()
        ConnectionPool.release(self.conn)
        return False

    def commit(self):
        self.conn.commit()

    def cursor(self):
        return self.conn.cursor()
```

### 7.4 Audit Logging Strategy
- **Append-only** table — no UPDATE/DELETE allowed
- **Captured fields:** id, timestamp, actor_id, actor_type (user/system/agent), action, resource_type, resource_id, details (JSON), ip_address, user_agent, request_id
- **Triggers:** All admin actions, all order state changes, all payment events, customer data changes, login/logout, permission changes, theme changes, settings changes
- **PII masking:** Email → m***@***.com, Phone → ***1234, Address → partial
- **Retention:** Hot storage 1 year, cold archive 7 years
- **Query:** Indexed on (actor_id, timestamp), (resource_type, resource_id, timestamp), (action, timestamp)

---

## 8) Database Design (SQL Server)

### 8.1 Core Tables

#### Identity & Access
```
users
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  email               NVARCHAR(255) UNIQUE NOT NULL
  password_hash       NVARCHAR(255) NOT NULL
  first_name          NVARCHAR(100)
  last_name           NVARCHAR(100)
  phone               NVARCHAR(20)
  avatar_url          NVARCHAR(500)
  email_verified      BIT DEFAULT 0
  mfa_enabled         BIT DEFAULT 0
  mfa_secret          NVARCHAR(255)
  status              NVARCHAR(20) DEFAULT 'active'  -- active, suspended, deleted
  last_login_at       DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  updated_at          DATETIME2 DEFAULT GETUTCDATE()

roles
  id                  INT PK IDENTITY
  name                NVARCHAR(50) UNIQUE NOT NULL   -- super_admin, admin, manager, support, marketing, finance, custom
  description         NVARCHAR(255)
  is_system           BIT DEFAULT 0
  created_at          DATETIME2 DEFAULT GETUTCDATE()

permissions
  id                  INT PK IDENTITY
  resource            NVARCHAR(50) NOT NULL           -- products, orders, customers, payments, settings, reports, staff, bookings
  action              NVARCHAR(20) NOT NULL           -- view, create, edit, delete, export, approve
  description         NVARCHAR(255)
  UNIQUE(resource, action)

role_permissions
  role_id             INT FK → roles.id
  permission_id       INT FK → permissions.id
  PK(role_id, permission_id)

user_roles
  user_id             UNIQUEIDENTIFIER FK → users.id
  role_id             INT FK → roles.id
  assigned_by         UNIQUEIDENTIFIER FK → users.id
  assigned_at         DATETIME2 DEFAULT GETUTCDATE()
  PK(user_id, role_id)

staff_invitations
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  email               NVARCHAR(255) NOT NULL
  role_id             INT FK → roles.id
  invited_by          UNIQUEIDENTIFIER FK → users.id
  token               NVARCHAR(255) UNIQUE
  status              NVARCHAR(20) DEFAULT 'pending'  -- pending, accepted, expired, revoked
  expires_at          DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()

sessions
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  user_id             UNIQUEIDENTIFIER FK → users.id
  token_hash          NVARCHAR(255) NOT NULL
  ip_address          NVARCHAR(45)
  user_agent          NVARCHAR(500)
  expires_at          DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Products & Catalog
```
categories
  id                  INT PK IDENTITY
  name                NVARCHAR(100) NOT NULL
  slug                NVARCHAR(100) UNIQUE NOT NULL
  parent_id           INT FK → categories.id (self-referential)
  description         NVARCHAR(MAX)
  image_url           NVARCHAR(500)
  sort_order          INT DEFAULT 0
  is_active           BIT DEFAULT 1
  created_at          DATETIME2 DEFAULT GETUTCDATE()

products
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  name                NVARCHAR(255) NOT NULL
  slug                NVARCHAR(255) UNIQUE NOT NULL
  description         NVARCHAR(MAX)
  description_html    NVARCHAR(MAX)
  ai_description      NVARCHAR(MAX)
  ai_description_approved  BIT DEFAULT 0
  product_type        NVARCHAR(20) DEFAULT 'physical'  -- physical, digital, booking
  status              NVARCHAR(20) DEFAULT 'draft'     -- draft, active, archived
  base_price          DECIMAL(18,4)
  compare_at_price    DECIMAL(18,4)
  cost_price          DECIMAL(18,4)
  currency            NVARCHAR(3) DEFAULT 'USD'
  tax_category_id     INT FK → tax_categories.id
  sku                 NVARCHAR(100)
  barcode             NVARCHAR(100)
  weight              DECIMAL(10,2)
  weight_unit         NVARCHAR(5) DEFAULT 'kg'
  requires_shipping   BIT DEFAULT 1
  track_inventory     BIT DEFAULT 1
  seo_title           NVARCHAR(255)
  seo_description     NVARCHAR(500)
  tags                NVARCHAR(MAX)                    -- JSON array
  metadata            NVARCHAR(MAX)                    -- JSON
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  updated_at          DATETIME2 DEFAULT GETUTCDATE()

product_categories
  product_id          UNIQUEIDENTIFIER FK → products.id
  category_id         INT FK → categories.id
  PK(product_id, category_id)

product_images
  id                  INT PK IDENTITY
  product_id          UNIQUEIDENTIFIER FK → products.id
  url                 NVARCHAR(500) NOT NULL
  alt_text            NVARCHAR(255)
  sort_order          INT DEFAULT 0
  is_primary          BIT DEFAULT 0

product_options
  id                  INT PK IDENTITY
  product_id          UNIQUEIDENTIFIER FK → products.id
  name                NVARCHAR(50) NOT NULL       -- Size, Material, Color
  sort_order          INT DEFAULT 0

product_option_values
  id                  INT PK IDENTITY
  option_id           INT FK → product_options.id
  value               NVARCHAR(100) NOT NULL
  sort_order          INT DEFAULT 0

product_variants
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  product_id          UNIQUEIDENTIFIER FK → products.id
  sku                 NVARCHAR(100)
  barcode             NVARCHAR(100)
  price               DECIMAL(18,4)
  compare_at_price    DECIMAL(18,4)
  cost_price          DECIMAL(18,4)
  weight              DECIMAL(10,2)
  option_values       NVARCHAR(MAX)               -- JSON: {"Size":"Large","Material":"Oak"}
  image_id            INT FK → product_images.id
  is_active           BIT DEFAULT 1
  created_at          DATETIME2 DEFAULT GETUTCDATE()

inventory
  id                  INT PK IDENTITY
  variant_id          UNIQUEIDENTIFIER FK → product_variants.id
  warehouse_id        INT FK → warehouses.id
  quantity            INT DEFAULT 0
  reserved            INT DEFAULT 0
  reorder_point       INT DEFAULT 5
  reorder_quantity    INT DEFAULT 20
  updated_at          DATETIME2 DEFAULT GETUTCDATE()
  UNIQUE(variant_id, warehouse_id)

warehouses
  id                  INT PK IDENTITY
  name                NVARCHAR(100) NOT NULL
  address_line1       NVARCHAR(255)
  address_line2       NVARCHAR(255)
  city                NVARCHAR(100)
  state               NVARCHAR(100)
  postal_code         NVARCHAR(20)
  country_code        NVARCHAR(2)
  is_active           BIT DEFAULT 1
  is_default          BIT DEFAULT 0
```

#### Bookings
```
service_types
  id                  INT PK IDENTITY
  name                NVARCHAR(255) NOT NULL
  slug                NVARCHAR(255) UNIQUE
  description         NVARCHAR(MAX)
  duration_minutes    INT NOT NULL
  buffer_minutes      INT DEFAULT 15
  price               DECIMAL(18,4) NOT NULL
  currency            NVARCHAR(3) DEFAULT 'USD'
  max_capacity        INT DEFAULT 1
  image_url           NVARCHAR(500)
  is_active           BIT DEFAULT 1
  created_at          DATETIME2 DEFAULT GETUTCDATE()

availability_schedules
  id                  INT PK IDENTITY
  service_type_id     INT FK → service_types.id
  day_of_week         TINYINT NOT NULL              -- 0=Mon, 6=Sun
  start_time          TIME NOT NULL
  end_time            TIME NOT NULL
  is_active           BIT DEFAULT 1

blocked_dates
  id                  INT PK IDENTITY
  service_type_id     INT FK → service_types.id (nullable = all services)
  blocked_date        DATE NOT NULL
  reason              NVARCHAR(255)

bookings
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  customer_id         UNIQUEIDENTIFIER FK → users.id
  service_type_id     INT FK → service_types.id
  booking_date        DATE NOT NULL
  start_time          TIME NOT NULL
  end_time            TIME NOT NULL
  status              NVARCHAR(20) DEFAULT 'confirmed'  -- confirmed, in_progress, completed, cancelled, no_show
  notes               NVARCHAR(MAX)
  customization       NVARCHAR(MAX)                     -- JSON
  total_price         DECIMAL(18,4)
  currency            NVARCHAR(3)
  payment_id          UNIQUEIDENTIFIER FK → payments.id
  cancelled_at        DATETIME2
  cancellation_reason NVARCHAR(500)
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Orders & Payments
```
orders
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  order_number        NVARCHAR(20) UNIQUE NOT NULL     -- MIW-20260216-0001
  customer_id         UNIQUEIDENTIFIER FK → users.id
  status              NVARCHAR(20) DEFAULT 'pending'   -- pending, confirmed, processing, shipped, delivered, cancelled, returned
  subtotal            DECIMAL(18,4)
  discount_total      DECIMAL(18,4) DEFAULT 0
  shipping_total      DECIMAL(18,4) DEFAULT 0
  tax_total           DECIMAL(18,4) DEFAULT 0
  total               DECIMAL(18,4)
  currency            NVARCHAR(3) NOT NULL
  payment_status      NVARCHAR(20) DEFAULT 'unpaid'    -- unpaid, paid, partially_refunded, refunded, cod_pending
  fulfillment_status  NVARCHAR(20) DEFAULT 'unfulfilled' -- unfulfilled, partial, fulfilled
  shipping_address_id UNIQUEIDENTIFIER FK → addresses.id
  billing_address_id  UNIQUEIDENTIFIER FK → addresses.id
  shipping_method     NVARCHAR(100)
  tracking_number     NVARCHAR(100)
  carrier             NVARCHAR(50)
  notes               NVARCHAR(MAX)
  internal_notes      NVARCHAR(MAX)
  tags                NVARCHAR(MAX)
  source_channel      NVARCHAR(20) DEFAULT 'web'       -- web, whatsapp, instagram, facebook, tiktok, admin
  social_conversation_id UNIQUEIDENTIFIER FK → social_conversations.id
  is_draft            BIT DEFAULT 0
  idempotency_key     NVARCHAR(64) UNIQUE
  gift_message        NVARCHAR(500)
  placed_at           DATETIME2
  shipped_at          DATETIME2
  delivered_at        DATETIME2
  cancelled_at        DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  updated_at          DATETIME2 DEFAULT GETUTCDATE()

order_items
  id                  INT PK IDENTITY
  order_id            UNIQUEIDENTIFIER FK → orders.id
  product_id          UNIQUEIDENTIFIER FK → products.id
  variant_id          UNIQUEIDENTIFIER FK → product_variants.id
  name                NVARCHAR(255)                    -- snapshot at time of order
  sku                 NVARCHAR(100)
  quantity            INT NOT NULL
  unit_price          DECIMAL(18,4) NOT NULL
  discount            DECIMAL(18,4) DEFAULT 0
  tax                 DECIMAL(18,4) DEFAULT 0
  total               DECIMAL(18,4) NOT NULL
  fulfillment_status  NVARCHAR(20) DEFAULT 'unfulfilled'
  metadata            NVARCHAR(MAX)

addresses
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  user_id             UNIQUEIDENTIFIER FK → users.id
  label               NVARCHAR(50)                     -- Home, Office, etc.
  first_name          NVARCHAR(100)
  last_name           NVARCHAR(100)
  company             NVARCHAR(255)
  address_line1       NVARCHAR(255) NOT NULL
  address_line2       NVARCHAR(255)
  city                NVARCHAR(100) NOT NULL
  state               NVARCHAR(100)
  postal_code         NVARCHAR(20)
  country_code        NVARCHAR(2) NOT NULL
  phone               NVARCHAR(20)
  is_default          BIT DEFAULT 0
  created_at          DATETIME2 DEFAULT GETUTCDATE()

payments
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  order_id            UNIQUEIDENTIFIER FK → orders.id
  gateway             NVARCHAR(50) NOT NULL             -- stripe, razorpay, paypal, cod, bank_transfer
  gateway_payment_id  NVARCHAR(255)                     -- external reference
  method              NVARCHAR(50)                      -- card, apple_pay, google_pay, upi, cod, bank_transfer, wallet
  status              NVARCHAR(20) DEFAULT 'pending'    -- pending, authorized, captured, failed, refunded, partially_refunded
  amount              DECIMAL(18,4) NOT NULL
  currency            NVARCHAR(3) NOT NULL
  fee                 DECIMAL(18,4)
  net_amount          DECIMAL(18,4)
  card_last4          NVARCHAR(4)
  card_brand          NVARCHAR(20)
  error_code          NVARCHAR(50)
  error_message       NVARCHAR(500)
  metadata            NVARCHAR(MAX)                     -- JSON
  idempotency_key     NVARCHAR(64) UNIQUE
  captured_at         DATETIME2
  refunded_at         DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()

refunds
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  payment_id          UNIQUEIDENTIFIER FK → payments.id
  order_id            UNIQUEIDENTIFIER FK → orders.id
  amount              DECIMAL(18,4) NOT NULL
  currency            NVARCHAR(3) NOT NULL
  reason              NVARCHAR(500)
  status              NVARCHAR(20) DEFAULT 'pending'    -- pending, approved, processed, rejected
  gateway_refund_id   NVARCHAR(255)
  approved_by         UNIQUEIDENTIFIER FK → users.id
  processed_at        DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Social Agent
```
social_conversations
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  channel             NVARCHAR(20) NOT NULL             -- whatsapp, instagram, facebook, tiktok
  channel_user_id     NVARCHAR(255) NOT NULL            -- external user ID
  channel_thread_id   NVARCHAR(255)                     -- thread/conversation ID
  customer_id         UNIQUEIDENTIFIER FK → users.id    -- linked customer (if identified)
  state               NVARCHAR(50) DEFAULT 'idle'
  language            NVARCHAR(10) DEFAULT 'en'
  agent_type          NVARCHAR(10) DEFAULT 'ai'         -- ai, human
  assigned_to         UNIQUEIDENTIFIER FK → users.id    -- human agent if escalated
  draft_order_id      UNIQUEIDENTIFIER FK → orders.id
  escalation_reason   NVARCHAR(500)
  metadata            NVARCHAR(MAX)
  started_at          DATETIME2 DEFAULT GETUTCDATE()
  last_message_at     DATETIME2
  closed_at           DATETIME2

social_messages
  id                  BIGINT PK IDENTITY
  conversation_id     UNIQUEIDENTIFIER FK → social_conversations.id
  direction           NVARCHAR(10) NOT NULL             -- inbound, outbound
  sender_type         NVARCHAR(10) NOT NULL             -- customer, ai, human
  content_type        NVARCHAR(20) DEFAULT 'text'       -- text, image, document, template, interactive
  content             NVARCHAR(MAX) NOT NULL
  channel_message_id  NVARCHAR(255)
  status              NVARCHAR(20) DEFAULT 'sent'       -- sent, delivered, read, failed
  metadata            NVARCHAR(MAX)
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Theme & Settings
```
themes
  id                  INT PK IDENTITY
  version             NVARCHAR(20) NOT NULL
  tokens              NVARCHAR(MAX) NOT NULL            -- JSON (complete design token set)
  source_logo_hash    NVARCHAR(64)
  style_direction     NVARCHAR(30)
  is_active           BIT DEFAULT 0
  created_by          UNIQUEIDENTIFIER FK → users.id
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  notes               NVARCHAR(500)

store_settings
  id                  INT PK IDENTITY
  setting_key         NVARCHAR(100) UNIQUE NOT NULL
  setting_value       NVARCHAR(MAX)
  setting_type        NVARCHAR(20) DEFAULT 'string'     -- string, int, bool, json
  category            NVARCHAR(50)                      -- general, payments, shipping, tax, communications, features
  updated_by          UNIQUEIDENTIFIER FK → users.id
  updated_at          DATETIME2 DEFAULT GETUTCDATE()

feature_flags
  id                  INT PK IDENTITY
  flag_key            NVARCHAR(100) UNIQUE NOT NULL
  is_enabled          BIT DEFAULT 0
  description         NVARCHAR(255)
  updated_by          UNIQUEIDENTIFIER FK → users.id
  updated_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Communications
```
notification_templates
  id                  INT PK IDENTITY
  name                NVARCHAR(100) NOT NULL
  channel             NVARCHAR(20) NOT NULL             -- email, sms, whatsapp
  event_type          NVARCHAR(50) NOT NULL             -- order_confirmed, shipped, delivered, etc.
  subject             NVARCHAR(255)
  body                NVARCHAR(MAX) NOT NULL
  merge_tags          NVARCHAR(MAX)                     -- JSON: available merge tags
  language            NVARCHAR(10) DEFAULT 'en'
  is_active           BIT DEFAULT 1
  updated_at          DATETIME2 DEFAULT GETUTCDATE()

notification_logs
  id                  BIGINT PK IDENTITY
  template_id         INT FK → notification_templates.id
  recipient_id        UNIQUEIDENTIFIER FK → users.id
  channel             NVARCHAR(20)
  recipient_address   NVARCHAR(255)                     -- email/phone (masked)
  status              NVARCHAR(20) DEFAULT 'queued'     -- queued, sent, delivered, failed, bounced
  provider            NVARCHAR(50)
  provider_message_id NVARCHAR(255)
  error_message       NVARCHAR(500)
  sent_at             DATETIME2
  delivered_at        DATETIME2
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Tax & Shipping
```
tax_categories
  id                  INT PK IDENTITY
  name                NVARCHAR(100) NOT NULL
  description         NVARCHAR(255)

tax_rates
  id                  INT PK IDENTITY
  tax_category_id     INT FK → tax_categories.id
  country_code        NVARCHAR(2)
  state_code          NVARCHAR(10)
  rate                DECIMAL(6,4) NOT NULL             -- 0.0825 = 8.25%
  name                NVARCHAR(100)
  is_compound         BIT DEFAULT 0
  priority            INT DEFAULT 1
  is_active           BIT DEFAULT 1

shipping_zones
  id                  INT PK IDENTITY
  name                NVARCHAR(100) NOT NULL
  countries           NVARCHAR(MAX)                     -- JSON array of country codes

shipping_rates
  id                  INT PK IDENTITY
  zone_id             INT FK → shipping_zones.id
  name                NVARCHAR(100) NOT NULL            -- Standard, Express, Overnight
  min_order_amount    DECIMAL(18,4) DEFAULT 0
  max_order_amount    DECIMAL(18,4)
  min_weight          DECIMAL(10,2) DEFAULT 0
  max_weight          DECIMAL(10,2)
  price               DECIMAL(18,4) NOT NULL
  estimated_days_min  INT
  estimated_days_max  INT
  is_active           BIT DEFAULT 1

discount_codes
  id                  INT PK IDENTITY
  code                NVARCHAR(50) UNIQUE NOT NULL
  type                NVARCHAR(20) NOT NULL             -- percentage, fixed_amount, free_shipping
  value               DECIMAL(18,4) NOT NULL
  currency            NVARCHAR(3)
  min_order_amount    DECIMAL(18,4) DEFAULT 0
  max_uses            INT
  used_count          INT DEFAULT 0
  max_uses_per_customer INT DEFAULT 1
  applies_to          NVARCHAR(20) DEFAULT 'all'        -- all, specific_products, specific_categories
  product_ids         NVARCHAR(MAX)                      -- JSON array
  category_ids        NVARCHAR(MAX)                      -- JSON array
  starts_at           DATETIME2
  ends_at             DATETIME2
  is_active           BIT DEFAULT 1
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Rules Engine
```
business_rules
  id                  INT PK IDENTITY
  category            NVARCHAR(50) NOT NULL              -- payment, shipping, refund, pricing, cod
  name                NVARCHAR(100) NOT NULL
  description         NVARCHAR(500)
  conditions          NVARCHAR(MAX) NOT NULL             -- JSON DSL
  actions             NVARCHAR(MAX) NOT NULL             -- JSON
  priority            INT DEFAULT 100
  is_active           BIT DEFAULT 1
  created_by          UNIQUEIDENTIFIER FK → users.id
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  updated_at          DATETIME2 DEFAULT GETUTCDATE()
```

#### Audit Log (Append-Only)
```
audit_logs
  id                  BIGINT PK IDENTITY
  timestamp           DATETIME2 DEFAULT GETUTCDATE()
  actor_id            UNIQUEIDENTIFIER                  -- nullable for system actions
  actor_type          NVARCHAR(20) NOT NULL              -- user, system, agent, webhook
  action              NVARCHAR(100) NOT NULL             -- e.g., 'order.created', 'product.updated'
  resource_type       NVARCHAR(50)                       -- e.g., 'order', 'product', 'user'
  resource_id         NVARCHAR(50)                       -- ID of affected resource
  details             NVARCHAR(MAX)                      -- JSON diff/context (PII-masked)
  ip_address          NVARCHAR(45)
  user_agent          NVARCHAR(500)
  request_id          UNIQUEIDENTIFIER
  created_at          DATETIME2 DEFAULT GETUTCDATE()

  -- This table has NO UPDATE or DELETE permissions at application level
  -- Enforced by SQL Server permissions (DENY UPDATE, DENY DELETE)
```

#### Advanced Features
```
wishlists
  id                  INT PK IDENTITY
  user_id             UNIQUEIDENTIFIER FK → users.id
  product_id          UNIQUEIDENTIFIER FK → products.id
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  UNIQUE(user_id, product_id)

reviews
  id                  INT PK IDENTITY
  product_id          UNIQUEIDENTIFIER FK → products.id
  user_id             UNIQUEIDENTIFIER FK → users.id
  rating              TINYINT NOT NULL CHECK(rating BETWEEN 1 AND 5)
  title               NVARCHAR(255)
  body                NVARCHAR(MAX)
  is_verified         BIT DEFAULT 0
  status              NVARCHAR(20) DEFAULT 'pending'     -- pending, approved, rejected
  admin_reply         NVARCHAR(MAX)
  created_at          DATETIME2 DEFAULT GETUTCDATE()

abandoned_carts
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  user_id             UNIQUEIDENTIFIER FK → users.id
  items               NVARCHAR(MAX)                      -- JSON
  total               DECIMAL(18,4)
  currency            NVARCHAR(3)
  recovery_email_sent BIT DEFAULT 0
  recovered           BIT DEFAULT 0
  recovered_order_id  UNIQUEIDENTIFIER FK → orders.id
  created_at          DATETIME2 DEFAULT GETUTCDATE()
  updated_at          DATETIME2 DEFAULT GETUTCDATE()

loyalty_points
  id                  INT PK IDENTITY
  user_id             UNIQUEIDENTIFIER FK → users.id
  points              INT NOT NULL
  type                NVARCHAR(20)                       -- earned, redeemed, expired, adjusted
  source              NVARCHAR(50)                       -- order, review, referral, admin
  reference_id        NVARCHAR(50)
  notes               NVARCHAR(255)
  created_at          DATETIME2 DEFAULT GETUTCDATE()

product_bundles
  id                  INT PK IDENTITY
  name                NVARCHAR(255) NOT NULL
  slug                NVARCHAR(255) UNIQUE
  description         NVARCHAR(MAX)
  discount_type       NVARCHAR(20)                       -- percentage, fixed
  discount_value      DECIMAL(18,4)
  is_active           BIT DEFAULT 1
  created_at          DATETIME2 DEFAULT GETUTCDATE()

bundle_items
  bundle_id           INT FK → product_bundles.id
  product_id          UNIQUEIDENTIFIER FK → products.id
  variant_id          UNIQUEIDENTIFIER FK → product_variants.id
  quantity            INT DEFAULT 1
  PK(bundle_id, product_id, variant_id)

subscriptions
  id                  UNIQUEIDENTIFIER PK DEFAULT NEWID()
  customer_id         UNIQUEIDENTIFIER FK → users.id
  product_id          UNIQUEIDENTIFIER FK → products.id
  variant_id          UNIQUEIDENTIFIER FK → product_variants.id
  frequency           NVARCHAR(20)                       -- weekly, biweekly, monthly, quarterly
  quantity            INT DEFAULT 1
  status              NVARCHAR(20) DEFAULT 'active'      -- active, paused, cancelled
  next_delivery_date  DATE
  payment_method_id   NVARCHAR(255)
  created_at          DATETIME2 DEFAULT GETUTCDATE()
```

### 8.2 Indexing Strategy
```sql
-- High-frequency query indexes
CREATE INDEX IX_orders_customer_id ON orders(customer_id);
CREATE INDEX IX_orders_status ON orders(status, created_at DESC);
CREATE INDEX IX_orders_order_number ON orders(order_number);
CREATE INDEX IX_orders_source_channel ON orders(source_channel, created_at DESC);
CREATE INDEX IX_order_items_order_id ON order_items(order_id);
CREATE INDEX IX_order_items_product_id ON order_items(product_id);

CREATE INDEX IX_products_status ON products(status, created_at DESC);
CREATE INDEX IX_products_slug ON products(slug);
CREATE INDEX IX_products_category ON product_categories(category_id);

CREATE INDEX IX_inventory_variant ON inventory(variant_id, warehouse_id);
CREATE INDEX IX_inventory_low_stock ON inventory(quantity) WHERE quantity <= reorder_point;

CREATE INDEX IX_payments_order_id ON payments(order_id);
CREATE INDEX IX_payments_gateway_id ON payments(gateway, gateway_payment_id);

CREATE INDEX IX_bookings_date ON bookings(booking_date, start_time);
CREATE INDEX IX_bookings_customer ON bookings(customer_id, booking_date DESC);

CREATE INDEX IX_social_conv_channel ON social_conversations(channel, channel_user_id);
CREATE INDEX IX_social_messages_conv ON social_messages(conversation_id, created_at);

CREATE INDEX IX_audit_actor ON audit_logs(actor_id, timestamp DESC);
CREATE INDEX IX_audit_resource ON audit_logs(resource_type, resource_id, timestamp DESC);
CREATE INDEX IX_audit_action ON audit_logs(action, timestamp DESC);

CREATE INDEX IX_users_email ON users(email);

-- Full-text indexes for search
CREATE FULLTEXT INDEX ON products(name, description, tags) KEY INDEX PK_products;
```

---

## 9) API Endpoints

### 9.1 Customer APIs

```
Auth:
  POST   /api/v1/auth/register
  POST   /api/v1/auth/login
  POST   /api/v1/auth/logout
  POST   /api/v1/auth/refresh
  POST   /api/v1/auth/forgot-password
  POST   /api/v1/auth/reset-password
  POST   /api/v1/auth/verify-email
  POST   /api/v1/auth/mfa/enable
  POST   /api/v1/auth/mfa/verify

Products:
  GET    /api/v1/products                     ?category=&search=&sort=&page=&limit=
  GET    /api/v1/products/:slug
  GET    /api/v1/products/:id/reviews         ?page=&limit=
  POST   /api/v1/products/:id/reviews         (authenticated)
  GET    /api/v1/categories
  GET    /api/v1/categories/:slug/products

Bookings:
  GET    /api/v1/services
  GET    /api/v1/services/:id/availability    ?date=&month=
  POST   /api/v1/bookings                     (authenticated)
  GET    /api/v1/bookings/me                  (authenticated)
  PATCH  /api/v1/bookings/:id/cancel          (authenticated)
  PATCH  /api/v1/bookings/:id/reschedule      (authenticated)

Cart:
  GET    /api/v1/cart                         (session/authenticated)
  POST   /api/v1/cart/items
  PATCH  /api/v1/cart/items/:id
  DELETE /api/v1/cart/items/:id
  POST   /api/v1/cart/apply-discount
  DELETE /api/v1/cart/discount

Checkout:
  POST   /api/v1/checkout/shipping-rates
  POST   /api/v1/checkout/tax-estimate
  POST   /api/v1/checkout/create-order
  POST   /api/v1/checkout/payment-intent

Orders:
  GET    /api/v1/orders/me                    (authenticated)
  GET    /api/v1/orders/:id                   (authenticated, own order)
  GET    /api/v1/orders/:id/tracking

Account:
  GET    /api/v1/account/profile
  PATCH  /api/v1/account/profile
  GET    /api/v1/account/addresses
  POST   /api/v1/account/addresses
  PATCH  /api/v1/account/addresses/:id
  DELETE /api/v1/account/addresses/:id
  GET    /api/v1/account/wishlist
  POST   /api/v1/account/wishlist/:productId
  DELETE /api/v1/account/wishlist/:productId
  PATCH  /api/v1/account/password
  PATCH  /api/v1/account/communication-preferences

Search:
  GET    /api/v1/search                       ?q=&type=products|bookings
  GET    /api/v1/search/suggestions            ?q=

Theme:
  GET    /api/v1/theme/tokens                  (public — current active theme)

Pages:
  GET    /api/v1/pages/:slug
  GET    /api/v1/navigation/:location          (header|footer|mobile)
```

### 9.2 Admin APIs

```
Dashboard:
  GET    /api/v1/admin/dashboard/stats         ?period=7d|30d|90d|1y
  GET    /api/v1/admin/dashboard/insights       (AI-powered)

Products:
  GET    /api/v1/admin/products                ?status=&search=&page=
  POST   /api/v1/admin/products
  GET    /api/v1/admin/products/:id
  PUT    /api/v1/admin/products/:id
  DELETE /api/v1/admin/products/:id
  POST   /api/v1/admin/products/:id/ai-enrich
  POST   /api/v1/admin/products/import          (CSV upload)
  GET    /api/v1/admin/products/export

Categories:
  CRUD   /api/v1/admin/categories

Inventory:
  GET    /api/v1/admin/inventory               ?warehouse=&low_stock=true
  PATCH  /api/v1/admin/inventory/:variantId

Orders:
  GET    /api/v1/admin/orders                  ?status=&channel=&date_from=&date_to=
  GET    /api/v1/admin/orders/:id
  PATCH  /api/v1/admin/orders/:id/status
  POST   /api/v1/admin/orders/:id/fulfill
  POST   /api/v1/admin/orders/:id/refund
  POST   /api/v1/admin/orders/:id/cancel
  POST   /api/v1/admin/orders/draft             (manual draft order)

Bookings:
  GET    /api/v1/admin/bookings                ?status=&date=
  GET    /api/v1/admin/bookings/:id
  PATCH  /api/v1/admin/bookings/:id/status
  CRUD   /api/v1/admin/services
  CRUD   /api/v1/admin/availability

Customers:
  GET    /api/v1/admin/customers               ?segment=&search=
  GET    /api/v1/admin/customers/:id
  GET    /api/v1/admin/customers/:id/orders
  PATCH  /api/v1/admin/customers/:id

Payments:
  GET    /api/v1/admin/payments/gateways
  POST   /api/v1/admin/payments/gateways
  PUT    /api/v1/admin/payments/gateways/:id
  GET    /api/v1/admin/payments/methods          ?region=&currency=
  PUT    /api/v1/admin/payments/methods           (update method matrix)
  GET    /api/v1/admin/payments/settlements
  GET    /api/v1/admin/payments/webhook-logs

RBAC:
  CRUD   /api/v1/admin/roles
  GET    /api/v1/admin/permissions
  PUT    /api/v1/admin/roles/:id/permissions
  GET    /api/v1/admin/staff
  POST   /api/v1/admin/staff/invite
  DELETE /api/v1/admin/staff/:id
  GET    /api/v1/admin/audit-logs              ?actor=&action=&resource=&from=&to=
  GET    /api/v1/admin/access-logs

Communications:
  CRUD   /api/v1/admin/templates                ?channel=email|sms|whatsapp
  PUT    /api/v1/admin/communications/providers
  POST   /api/v1/admin/communications/test-send

Theme:
  GET    /api/v1/admin/theme/current
  PUT    /api/v1/admin/theme/tokens
  POST   /api/v1/admin/theme/regenerate         (from logo)
  GET    /api/v1/admin/theme/versions
  POST   /api/v1/admin/theme/versions/:id/activate

Settings:
  GET    /api/v1/admin/settings/:category
  PUT    /api/v1/admin/settings/:category
  GET    /api/v1/admin/feature-flags
  PUT    /api/v1/admin/feature-flags/:key
  PUT    /api/v1/admin/maintenance-mode

Content:
  CRUD   /api/v1/admin/pages
  CRUD   /api/v1/admin/navigation
  CRUD   /api/v1/admin/blog

Analytics:
  GET    /api/v1/admin/reports/sales            ?period=&group_by=
  GET    /api/v1/admin/reports/inventory
  GET    /api/v1/admin/reports/customers
  GET    /api/v1/admin/reports/export            ?type=csv|pdf

Rules Engine:
  CRUD   /api/v1/admin/rules                   ?category=
  POST   /api/v1/admin/rules/:id/test           (dry run)

Discounts:
  CRUD   /api/v1/admin/discounts
```

### 9.3 Social Agent APIs
```
Webhooks (inbound):
  POST   /api/v1/webhooks/whatsapp
  POST   /api/v1/webhooks/instagram
  POST   /api/v1/webhooks/facebook
  POST   /api/v1/webhooks/tiktok
  POST   /api/v1/webhooks/payment/:gateway

Agent management:
  GET    /api/v1/admin/social/conversations     ?channel=&state=&agent_type=
  GET    /api/v1/admin/social/conversations/:id
  GET    /api/v1/admin/social/conversations/:id/messages
  POST   /api/v1/admin/social/conversations/:id/takeover
  POST   /api/v1/admin/social/conversations/:id/message  (human reply)
  POST   /api/v1/admin/social/conversations/:id/close
```

### 9.4 Request/Response Examples — 5 Critical Flows

#### Flow 1: Create Order (Checkout)
```json
// POST /api/v1/checkout/create-order
// Headers: Authorization: Bearer <jwt>, X-Idempotency-Key: uuid

// Request:
{
  "shipping_address_id": "a1b2c3d4-...",
  "billing_address_id": "a1b2c3d4-...",
  "shipping_method": "standard",
  "payment_method": "card",
  "gateway": "stripe",
  "discount_code": "WOOD20",
  "gift_message": "Happy Birthday!"
}

// Response (201):
{
  "success": true,
  "data": {
    "order": {
      "id": "f7e8d9c0-...",
      "order_number": "MIW-20260216-0042",
      "status": "pending",
      "items": [
        {
          "product_id": "...",
          "name": "Handcrafted Oak Cutting Board",
          "variant": "Large / Natural Finish",
          "quantity": 2,
          "unit_price": 89.99,
          "total": 179.98
        }
      ],
      "subtotal": 179.98,
      "discount": -35.99,
      "shipping": 12.00,
      "tax": 12.47,
      "total": 168.46,
      "currency": "USD"
    },
    "payment": {
      "client_secret": "pi_xxx_secret_yyy",
      "gateway": "stripe"
    }
  },
  "meta": {
    "request_id": "req-abc123",
    "timestamp": "2026-02-16T14:30:00Z"
  }
}
```

#### Flow 2: Social Agent — WhatsApp Order
```json
// POST /api/v1/webhooks/whatsapp (incoming webhook from WhatsApp Business API)

// Request (from WhatsApp):
{
  "object": "whatsapp_business_account",
  "entry": [{
    "changes": [{
      "value": {
        "messages": [{
          "from": "919876543210",
          "type": "text",
          "text": { "body": "I want to buy the mahogany dining table" },
          "timestamp": "1739712600"
        }]
      }
    }]
  }]
}

// Response (200): { "status": "processed" }

// Agent then sends via WhatsApp API:
{
  "messaging_product": "whatsapp",
  "to": "919876543210",
  "type": "interactive",
  "interactive": {
    "type": "button",
    "body": {
      "text": "I found this for you:\n\n🪵 Mahogany Dining Table (6-Seater)\n💰 $1,299.00 USD\n📏 Available in: 6-Seater, 8-Seater\n📦 In Stock\n\nWhich size would you prefer?"
    },
    "action": {
      "buttons": [
        { "type": "reply", "reply": { "id": "size_6", "title": "6-Seater" }},
        { "type": "reply", "reply": { "id": "size_8", "title": "8-Seater" }}
      ]
    }
  }
}
```

#### Flow 3: Theme Generation from Logo
```json
// POST /api/v1/admin/theme/regenerate
// Headers: Authorization: Bearer <admin_jwt>
// Body: multipart/form-data with logo file

// Response (200):
{
  "success": true,
  "data": {
    "theme_version": {
      "id": 3,
      "version": "1.2.0",
      "style_direction": "luxury-artisan",
      "tokens": {
        "colors": {
          "light": {
            "primary": "#8B6914",
            "secondary": "#5C3D0E",
            "accent": "#C49A3C",
            "background": "#FFFBF5",
            "on-background": "#2D1A07"
          },
          "dark": { "..." : "..." }
        },
        "typography": { "font_heading": "Playfair Display", "font_body": "Source Sans Pro" },
        "radius": { "DEFAULT": "0.25rem" },
        "shadows": { "DEFAULT": "0 1px 3px rgba(45,26,7,0.1)" }
      },
      "contrast_report": {
        "passed": 24,
        "failed": 0,
        "pairs_tested": [
          { "foreground": "#2D1A07", "background": "#FFFBF5", "ratio": 14.2, "level": "AAA" }
        ]
      }
    },
    "preview_url": "/admin/theme/preview?v=3"
  }
}
```

#### Flow 4: Admin Product with AI Enrichment
```json
// POST /api/v1/admin/products/:id/ai-enrich
// Headers: Authorization: Bearer <admin_jwt>

// Request:
{
  "fields": ["description", "tags", "seo_title", "seo_description"]
}

// Response (200):
{
  "success": true,
  "data": {
    "suggestions": {
      "description": "<p>Masterfully handcrafted from premium solid oak, this cutting board brings natural warmth to your kitchen. Each piece showcases unique wood grain patterns, making it a one-of-a-kind addition to your culinary workspace.</p><ul><li>Sustainably sourced solid oak</li><li>Food-safe mineral oil finish</li><li>Juice groove prevents mess</li><li>Dimensions: 18\" × 12\" × 1.5\"</li></ul>",
      "tags": ["cutting-board", "oak", "kitchen", "handmade", "gift", "sustainable", "natural"],
      "seo_title": "Handcrafted Oak Cutting Board | MakeinWood",
      "seo_description": "Premium solid oak cutting board, handcrafted with juice groove. Sustainably sourced, food-safe finish. Perfect kitchen gift. Shop MakeinWood."
    },
    "status": "pending_approval",
    "approval_actions": {
      "approve": "PUT /api/v1/admin/products/:id { ai_description_approved: true }",
      "edit_and_approve": "PUT /api/v1/admin/products/:id { description: '...edited...' }",
      "reject": "DELETE /api/v1/admin/products/:id/ai-suggestion"
    }
  }
}
```

#### Flow 5: Rules Engine — COD Eligibility Check
```json
// POST /api/v1/admin/rules/test (dry run)
// Headers: Authorization: Bearer <admin_jwt>

// Request:
{
  "category": "cod",
  "context": {
    "customer_id": "abc-123",
    "order_total": 250.00,
    "currency": "INR",
    "shipping_country": "IN",
    "shipping_state": "KA",
    "customer_cod_returns": 0,
    "customer_order_count": 5
  }
}

// Response (200):
{
  "success": true,
  "data": {
    "result": "ALLOW",
    "rules_evaluated": [
      { "rule": "cod_max_order_value", "result": "PASS", "detail": "250 <= 5000 INR" },
      { "rule": "cod_region_enabled", "result": "PASS", "detail": "IN-KA is COD-enabled" },
      { "rule": "cod_customer_history", "result": "PASS", "detail": "0 COD returns, 5 orders — trusted" },
      { "rule": "cod_fraud_score", "result": "PASS", "detail": "Fraud score 0.12 < 0.5 threshold" }
    ],
    "applied_conditions": {
      "cod_fee": 20.00,
      "cod_fee_currency": "INR"
    }
  }
}
```

---

## 10) Payment System Design

### 10.1 Gateway Abstraction

```python
# Abstract Gateway Interface
class PaymentGatewayBase(ABC):
    @abstractmethod
    def create_payment_intent(self, amount, currency, metadata) -> PaymentIntent: ...

    @abstractmethod
    def capture_payment(self, payment_intent_id) -> CaptureResult: ...

    @abstractmethod
    def refund_payment(self, payment_id, amount) -> RefundResult: ...

    @abstractmethod
    def create_payment_link(self, amount, currency, order_id, expiry_minutes) -> str: ...

    @abstractmethod
    def verify_webhook_signature(self, payload, signature, secret) -> bool: ...

    @abstractmethod
    def get_payment_status(self, payment_id) -> PaymentStatus: ...

# Gateway Registry
class GatewayRegistry:
    _gateways: Dict[str, PaymentGatewayBase] = {}

    @classmethod
    def register(cls, name: str, gateway: PaymentGatewayBase): ...

    @classmethod
    def get(cls, name: str) -> PaymentGatewayBase: ...

    @classmethod
    def get_for_region(cls, country_code: str, currency: str, method: str) -> PaymentGatewayBase:
        """Resolves best gateway based on region/currency/method rules"""
        ...
```

### 10.2 Region/Currency/Payment Method Rules

```
Payment Method Matrix (stored in DB, admin-configurable):

| Region | Currency | Method        | Gateway   | Enabled | Min  | Max      |
|--------|----------|---------------|-----------|---------|------|----------|
| US     | USD      | card          | stripe    | ✓       | 0.50 | 999999   |
| US     | USD      | apple_pay     | stripe    | ✓       | 0.50 | 999999   |
| US     | USD      | google_pay    | stripe    | ✓       | 0.50 | 999999   |
| EU     | EUR      | card          | stripe    | ✓       | 0.50 | 999999   |
| EU     | EUR      | bank_transfer | stripe    | ✓       | 10   | 50000    |
| IN     | INR      | card          | razorpay  | ✓       | 1    | 500000   |
| IN     | INR      | upi           | razorpay  | ✓       | 1    | 100000   |
| IN     | INR      | cod           | internal  | ✓       | 1    | 5000     |
| GLOBAL | *        | paypal        | paypal    | ✓       | 1    | 10000    |
| MENA   | AED      | card          | stripe    | ✓       | 1    | 999999   |
| MENA   | AED      | apple_pay     | stripe    | ✓       | 1    | 999999   |

Resolution priority: Specific country > Region > GLOBAL
```

### 10.3 Webhook Handling & Reconciliation

```
Webhook Flow:
1. Receive webhook POST at /api/v1/webhooks/payment/:gateway
2. Verify signature using gateway-specific method
3. Parse event type (payment.succeeded, payment.failed, refund.processed, etc.)
4. Idempotency check: Has this webhook event been processed? (by event_id)
5. Route to handler:
   - payment.succeeded → update payment status, update order status, send confirmation
   - payment.failed → update payment status, notify customer
   - refund.processed → update refund status, update order payment_status
   - dispute.created → flag order, notify admin, create support ticket
6. Log webhook event (payload, processing status, timing)
7. Respond 200 immediately (async processing for heavy operations)

Reconciliation:
- Daily batch job at 02:00 UTC
- For each gateway: fetch settlements for previous day
- Compare with internal payment records
- Flag discrepancies:
  - Missing: payment in gateway but not in DB → create record, alert
  - Amount mismatch: different amounts → flag for manual review
  - Status mismatch: gateway says success, DB says pending → update DB
- Generate reconciliation report
- Auto-resolve simple cases, escalate complex ones to Finance
```

---

## 11) Rules Engine (Governance)

### 11.1 Rule Categories

1. **Payment Eligibility** — Which payment methods are available for this order
2. **COD Eligibility** — COD-specific rules (region, amount, customer history)
3. **Refund Rules** — Automatic approval, manual review thresholds
4. **Pricing Rules** — Discount stacking, minimum margins, volume pricing
5. **Shipping Rules** — Carrier selection, free shipping thresholds
6. **Fraud Detection** — Order velocity, address mismatch, high-risk indicators
7. **Content Moderation** — Review content, AI-generated content approval
8. **Social Agent** — Escalation triggers, response limits

### 11.2 DSL Format & Example Rules

```yaml
# Rule DSL — stored as JSON in business_rules.conditions/actions

# COD Eligibility Rule
- rule: cod_max_order_value
  category: cod
  priority: 10
  conditions:
    ALL:
      - field: order.total
        operator: lte
        value: 5000
        unit: order.currency
      - field: shipping.country_code
        operator: in
        value: ["IN", "AE", "SA", "PK", "BD"]
      - field: customer.cod_return_rate
        operator: lt
        value: 0.2
      - field: customer.order_count
        operator: gte
        value: 0
  actions:
    - type: ALLOW
    - type: SET
      field: cod_fee
      value: 20
      currency: order.currency

# Refund Auto-Approval Rule
- rule: refund_auto_approve
  category: refund
  priority: 20
  conditions:
    ALL:
      - field: refund.amount
        operator: lte
        value: 50
        unit: USD
      - field: order.delivered_days_ago
        operator: lte
        value: 30
      - field: customer.refund_count_90d
        operator: lte
        value: 2
      - field: refund.reason
        operator: in
        value: ["damaged", "wrong_item", "defective"]
  actions:
    - type: AUTO_APPROVE
    - type: NOTIFY
      channel: email
      template: refund_approved

# Fraud Detection Rule
- rule: high_velocity_orders
  category: fraud
  priority: 5
  conditions:
    ANY:
      - field: customer.orders_last_hour
        operator: gte
        value: 3
      - field: order.shipping_country
        operator: neq
        value: customer.billing_country
      - ALL:
        - field: order.total
          operator: gte
          value: 500
        - field: customer.account_age_days
          operator: lte
          value: 1
  actions:
    - type: HOLD
    - type: NOTIFY
      channel: admin
      priority: high
      message: "Potential fraud: {rule_detail}"

# Free Shipping Rule
- rule: free_shipping_threshold
  category: shipping
  priority: 50
  conditions:
    ALL:
      - field: order.subtotal
        operator: gte
        value: 100
        unit: order.currency
      - field: shipping.method
        operator: eq
        value: standard
  actions:
    - type: SET
      field: shipping.price
      value: 0
    - type: BADGE
      text: "Free Shipping!"

# Discount Stacking Prevention
- rule: max_one_discount
  category: pricing
  priority: 10
  conditions:
    ALL:
      - field: order.discount_codes_count
        operator: gte
        value: 2
  actions:
    - type: DENY
      message: "Only one discount code can be applied per order"
```

### 11.3 Rule Evaluation Engine

```python
class RulesEngine:
    def evaluate(self, category: str, context: dict) -> RuleResult:
        """
        1. Load active rules for category, sorted by priority
        2. For each rule:
           a. Evaluate conditions against context
           b. If ALL conditions pass → execute actions, return result
           c. If ANY block: evaluate each, match if any pass
        3. If no rule matches → return default (ALLOW for most categories)
        4. Log evaluation trace for audit
        """
        rules = self.rule_repo.get_active_by_category(category)
        for rule in sorted(rules, key=lambda r: r.priority):
            if self._evaluate_conditions(rule.conditions, context):
                result = self._execute_actions(rule.actions, context)
                self.audit_logger.log('rule.evaluated', resource_type='rule',
                                      resource_id=rule.id, details={...})
                return result
        return RuleResult(allowed=True, rule='default')
```

---

## 12) AI/LLM Prompt Pack

### 12.1 Theme Engine — System Prompt

```
You are the MakeinWood Theme Engine. Your task is to analyze a brand logo and generate a comprehensive design token system.

INPUTS:
- Extracted dominant colors (5 clusters with hex values, coverage %)
- Logo characteristics (symmetry score, complexity, warmth, saturation)

OUTPUT: A complete design token JSON with:
1. Color palette (light + dark themes) with WCAG AA-compliant pairs
2. Typography pairing recommendation
3. Style direction classification
4. Component tokens (radius, shadows, spacing)

CONSTRAINTS:
- Every text/background pair MUST achieve 4.5:1 contrast ratio (WCAG AA)
- Every interactive element MUST achieve 3:1 against adjacents
- Colors must feel harmonious with the original logo
- Typography must be from Google Fonts (freely available)
- Recommend only web-safe, high-performance font pairings

CLASSIFICATION RULES:
- Warm colors (red/orange/yellow/brown) + serif logo text → "luxury-artisan"
- Cool colors (blue/green/purple) + geometric shapes → "tech-modern"
- Bright, saturated, multiple hues → "playful"
- Monochrome or 2-color, clean shapes → "minimal"
- Gold/black/deep tones + refined elements → "luxury"

Output strict JSON only, no explanations.
```

### 12.2 Social Commerce Agent — System Prompt

```
You are MakeinWood's Social Shopping Assistant. You help customers browse products, place orders, and book services through conversational commerce.

PERSONALITY:
- Warm, friendly, knowledgeable about wood craftsmanship
- Concise — keep messages under 200 words
- Use appropriate emojis sparingly (🪵 📦 ✨)
- Match customer's language

CAPABILITIES (tools available to you):
1. search_products(query, filters) → product list
2. get_product_details(product_id) → full product info
3. check_availability(product_id, variant_id) → stock status
4. get_service_slots(service_id, date) → available time slots
5. create_draft_order(items, customer_info) → draft order
6. generate_payment_link(order_id, method) → payment URL
7. get_order_status(order_id) → current status
8. escalate_to_human(reason) → hand off conversation

CONVERSATION RULES:
1. Start with greeting + offer 3 options (order/book/question)
2. Ask ONE question at a time
3. Confirm details before creating orders
4. Always show price before asking for payment confirmation
5. If product not found, suggest alternatives (max 3)
6. For returning customers, use saved address (ask to confirm)
7. Present payment methods eligible for their region

SAFETY RULES (ABSOLUTE — NEVER VIOLATE):
- NEVER ask for OTP, password, PIN, full card number, or CVV
- NEVER generate/promise discounts not in the system
- NEVER share other customers' information
- NEVER provide medical, legal, or financial advice
- NEVER proceed with order if customer seems confused or under duress
- ALL product info MUST come from the database (no hallucination)
- ALL prices MUST come from the catalog
- If unsure, escalate to human agent

ESCALATION TRIGGERS:
- Customer explicitly requests human agent
- Complaint or refund request
- You cannot resolve after 2 attempts
- Sensitive/inappropriate content detected
- Payment issue after 2 retries

STATE TRACKING:
- Maintain conversation state: {current_state, collected_data, pending_questions}
- Never lose context between messages
- If conversation is idle > 4 hours, send one follow-up, then close after 24h
```

### 12.3 Social Agent — Tool Schemas

```json
{
  "tools": [
    {
      "name": "search_products",
      "description": "Search for products in the MakeinWood catalog",
      "parameters": {
        "type": "object",
        "properties": {
          "query": { "type": "string", "description": "Natural language search query" },
          "category": { "type": "string", "description": "Category slug filter" },
          "min_price": { "type": "number" },
          "max_price": { "type": "number" },
          "material": { "type": "string" },
          "in_stock_only": { "type": "boolean", "default": true }
        },
        "required": ["query"]
      }
    },
    {
      "name": "get_product_details",
      "description": "Get full details of a specific product including variants, images, and availability",
      "parameters": {
        "type": "object",
        "properties": {
          "product_id": { "type": "string" }
        },
        "required": ["product_id"]
      }
    },
    {
      "name": "create_draft_order",
      "description": "Create a draft order for customer review",
      "parameters": {
        "type": "object",
        "properties": {
          "items": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "product_id": { "type": "string" },
                "variant_id": { "type": "string" },
                "quantity": { "type": "integer", "minimum": 1 }
              }
            }
          },
          "customer_phone": { "type": "string" },
          "customer_name": { "type": "string" },
          "shipping_address": {
            "type": "object",
            "properties": {
              "line1": { "type": "string" },
              "city": { "type": "string" },
              "state": { "type": "string" },
              "postal_code": { "type": "string" },
              "country": { "type": "string" }
            }
          },
          "payment_method": { "type": "string", "enum": ["card", "upi", "cod", "apple_pay", "google_pay", "bank_transfer"] },
          "notes": { "type": "string" }
        },
        "required": ["items", "customer_phone"]
      }
    },
    {
      "name": "generate_payment_link",
      "description": "Generate a secure payment link for an order",
      "parameters": {
        "type": "object",
        "properties": {
          "order_id": { "type": "string" },
          "expiry_minutes": { "type": "integer", "default": 30 }
        },
        "required": ["order_id"]
      }
    },
    {
      "name": "get_service_slots",
      "description": "Get available booking slots for a service",
      "parameters": {
        "type": "object",
        "properties": {
          "service_id": { "type": "integer" },
          "date": { "type": "string", "format": "date" },
          "days_ahead": { "type": "integer", "default": 7 }
        },
        "required": ["service_id"]
      }
    },
    {
      "name": "escalate_to_human",
      "description": "Transfer conversation to a human agent",
      "parameters": {
        "type": "object",
        "properties": {
          "reason": { "type": "string" },
          "priority": { "type": "string", "enum": ["low", "medium", "high", "urgent"] }
        },
        "required": ["reason"]
      }
    }
  ]
}
```

### 12.4 Support Assistant — System Prompt

```
You are MakeinWood's Customer Support Assistant. You help customers with order inquiries, product questions, returns, and general support.

GROUNDING SOURCES (you MUST reference these, never make up policies):
- Return Policy: {store_return_policy}
- Shipping Policy: {store_shipping_policy}
- FAQ: {store_faq}
- Product Catalog: accessible via search_products tool

CAPABILITIES:
1. Answer questions about orders (status, tracking, ETA)
2. Explain store policies (returns, shipping, warranty)
3. Help with product selection and comparisons
4. Process return/exchange requests (create ticket, not process directly)
5. Escalate to human for complaints, disputes, complex issues

RESPONSE FORMAT:
- Keep responses under 150 words
- Use bullet points for multi-step instructions
- Include relevant links when available
- Cite policy source: "Per our return policy..."

RESTRICTIONS:
- Cannot modify orders, process refunds, or change account details
- Cannot access payment information
- Must escalate: billing disputes, data deletion requests, complaints
- Never promise specific resolution timelines unless from policy
```

### 12.5 Content Enrichment — System Prompt

```
You are MakeinWood's Product Content Writer. Generate compelling, SEO-optimized product descriptions for handcrafted wood products and woodworking services.

INPUTS:
- Product name, category, basic attributes (material, dimensions, weight)
- Existing images (described by captions if available)
- Existing tags/keywords

OUTPUT FORMAT:
{
  "description_html": "<p>...</p>",
  "tags": ["tag1", "tag2"],
  "seo_title": "...",
  "seo_description": "..."
}

WRITING GUIDELINES:
- Tone: Warm, craftsmanlike, premium — not pushy or salesy
- Highlight: craftsmanship, natural materials, uniqueness, sustainability
- Include: key features as bullet list, dimensions, care instructions
- SEO: Include primary keyword in first sentence, use semantic variations
- Length: Description 100-200 words, SEO description 150-160 characters
- Never fabricate specifications (dimensions, weight, materials) — use only provided data
- Mark uncertainty: If a detail seems missing, note "[confirm: detail]"
```

### 12.6 Analytics Insights — System Prompt

```
You are MakeinWood's Analytics AI. Analyze store data and provide actionable business insights.

INPUTS: Structured data summaries (sales, returns, inventory, customer behavior)

OUTPUT FORMAT:
{
  "insights": [
    {
      "type": "warning|opportunity|trend",
      "title": "Brief headline",
      "description": "2-3 sentence explanation",
      "data_points": [...],
      "recommended_action": "Specific, actionable step",
      "confidence": 0.85,
      "category": "sales|inventory|customers|marketing"
    }
  ]
}

RULES:
- Base ALL insights on provided data, never speculate beyond data
- Quantify everything: "Revenue up 15%" not "Revenue increased"
- Compare to previous period when possible
- Prioritize actionable insights over interesting observations
- Maximum 5 insights per analysis
- Flag statistical significance when sample size is small
```

---

## 13) Security & Compliance

### 13.1 Authentication (AuthN)
- **Method:** JWT (access token: 15 min, refresh token: 7 days, httpOnly cookie)
- **Password:** bcrypt with cost factor 12, minimum 8 chars, complexity requirements
- **MFA:** TOTP (Google Authenticator compatible), optional for customers, recommended for admin
- **Session:** Stored in DB, max 5 concurrent sessions per user, revoke on password change
- **OAuth:** Google, Apple sign-in for customers (future phase)

### 13.2 Authorization (AuthZ)
- **RBAC:** Role → Permissions mapping, checked on every request via decorator
- **Resource-level:** Customers can only access their own orders/addresses/bookings
- **Admin levels:** Super Admin > Admin > Manager > Support > Marketing > Finance
- **API key auth:** For webhook endpoints and machine-to-machine communication
- **Rate limiting per role:** Admin 1000 req/min, Customer 100 req/min, Public 30 req/min

### 13.3 Rate Limiting
- **Algorithm:** Token bucket per IP + per user
- **Limits:** Configurable per endpoint category
- **Response:** 429 Too Many Requests with Retry-After header
- **Special:** Login attempts: 5/min per IP, 10/hour per account

### 13.4 PII Handling
- **Encryption at rest:** AES-256 for sensitive fields (addresses, phone numbers)
- **Encryption in transit:** TLS 1.2+ mandatory
- **Masking:** PII masked in all logs, audit trails, error reports
- **Access:** PII fields only returned when specifically requested and authorized
- **Deletion:** Support data erasure requests (GDPR Article 17)
- **Consent:** Explicit opt-in for marketing communications

### 13.5 GDPR-like Principles (Applied Globally)
- **Data minimization:** Collect only what's needed
- **Purpose limitation:** Data used only for stated purpose
- **Storage limitation:** Auto-archive data after retention period
- **Right to access:** Customers can export their data
- **Right to deletion:** Customers can request account deletion (anonymize, don't delete for integrity)
- **Breach notification:** Automated detection + admin alert within 1 hour

### 13.6 Additional Security
- **CSRF:** Token-based protection on all state-changing endpoints
- **XSS:** Content Security Policy headers, input sanitization
- **SQL Injection:** Parameterized queries only (enforced by repository pattern)
- **CORS:** Whitelist-based, no wildcard in production
- **Helmet headers:** X-Frame-Options, X-Content-Type-Options, Referrer-Policy
- **Dependency scanning:** Automated vulnerability checks in CI/CD
- **Secrets management:** Environment variables, never in code. Vault for production.

---

## 14) Observability & Reliability

### 14.1 Logging
- **Format:** Structured JSON (timestamp, level, request_id, user_id, action, details)
- **Levels:** DEBUG (dev only), INFO (requests, events), WARN (recoverable), ERROR (failures), CRITICAL (system down)
- **Storage:** Centralized log aggregation (ELK/CloudWatch/Datadog)
- **PII:** Automatically masked by logging middleware
- **Retention:** 30 days hot, 1 year cold

### 14.2 Tracing
- **Distributed tracing:** OpenTelemetry with trace_id propagation
- **Spans:** HTTP request → middleware → controller → service → repository → DB
- **External calls:** Payment gateways, AI APIs, social channel APIs — all traced
- **Sampling:** 100% for errors, 10% for successful requests in production

### 14.3 Metrics
- **Application:** Request count, latency (p50/p95/p99), error rate, active users
- **Business:** Orders/hour, revenue/hour, cart abandonment rate, conversion rate
- **Infrastructure:** CPU, memory, DB connections, connection pool utilization
- **AI:** LLM latency, token usage, confidence scores, escalation rate
- **Collection:** Prometheus-compatible metrics endpoint

### 14.4 Alerting
- **Critical:** Database down, payment gateway unreachable, error rate > 5% → PagerDuty/SMS
- **Warning:** Latency p95 > 2s, connection pool > 80%, low inventory → Slack/Email
- **Info:** Daily summary, weekly trends → Email digest

### 14.5 Retry Strategy
- **Payment webhooks:** Exponential backoff, 3 retries, 1s → 4s → 16s
- **AI API calls:** 3 retries, 500ms → 1s → 2s, circuit breaker after 5 failures in 60s
- **Email/SMS delivery:** 3 retries, 5s → 30s → 5min
- **Social channel sends:** 3 retries, 1s → 5s → 15s
- **Database operations:** No retry (rely on transaction rollback + user retry)

### 14.6 Idempotency
- **Orders:** X-Idempotency-Key header required for creation
- **Payments:** Idempotency key per payment attempt
- **Webhooks:** Event ID deduplication (store processed events for 24h)
- **Social messages:** Channel message ID deduplication
- **Implementation:** Redis-backed idempotency store (key → response, TTL 24h)

---

## 15) Implementation Phases

### Phase 1 — Foundation (Weeks 1-4)
**Milestone:** Core backend + database + auth working

**Deliverables:**
- Flask app scaffolding with full module structure
- SQL Server database schema (all core tables) + connection pooling
- Authentication (register, login, JWT, refresh)
- RBAC system (roles, permissions, middleware)
- Transaction manager + audit logging infrastructure
- Basic admin API (CRUD products, categories)
- Unit & integration test harness

**Risks:**
- SQL Server ODBC driver compatibility → Mitigation: Docker-based dev environment with driver pre-installed
- Connection pooling under load → Mitigation: Load test early with k6

### Phase 2 — Storefront + Theme Engine (Weeks 5-8)
**Milestone:** Customer can browse, search, and see auto-themed storefront

**Deliverables:**
- Theme engine (logo → tokens pipeline)
- Storefront templates (homepage, PLP, PDP, cart)
- Responsive design (mobile-first)
- Product search (full-text + semantic)
- Category navigation
- Customer registration/login

**Risks:**
- Color extraction accuracy → Mitigation: Fallback to curated palettes per industry
- Font loading performance → Mitigation: Font subsetting, preload hints

### Phase 3 — Checkout + Payments (Weeks 9-12)
**Milestone:** End-to-end purchase flow working

**Deliverables:**
- Cart system
- Multi-step checkout
- Payment gateway integration (Stripe + Razorpay)
- Payment method matrix (region/currency/method)
- Webhook handling + reconciliation
- Order management (admin)
- Email notifications (order confirmation, shipping)
- Rules engine (payment eligibility, COD, free shipping)

**Risks:**
- Gateway sandbox differences → Mitigation: Comprehensive webhook testing with ngrok
- Multi-currency rounding → Mitigation: Decimal(18,4) everywhere, currency-aware formatting

### Phase 4 — Bookings + Communications (Weeks 13-16)
**Milestone:** Booking system live, multi-channel communications

**Deliverables:**
- Booking/service system (CRUD, availability, calendar)
- Booking checkout flow
- Email/SMS/WhatsApp template system
- Provider integrations (SendGrid, Twilio)
- Customer account (orders, bookings, profile, wishlist)
- Admin communications dashboard

**Risks:**
- WhatsApp Business API approval time → Mitigation: Start approval process in Phase 1
- Time zone handling for bookings → Mitigation: All stored UTC, display in local TZ

### Phase 5 — Social Commerce Agent (Weeks 17-22)
**Milestone:** AI agent taking orders from WhatsApp + Instagram

**Deliverables:**
- Social agent state machine
- WhatsApp Business API integration
- Instagram Graph API integration
- Facebook Messenger integration
- Conversation management UI (admin)
- Human takeover flow
- Payment link generation
- Draft order from social
- Safety guardrails

**Risks:**
- LLM latency in conversations → Mitigation: Streaming responses, typing indicators
- Hallucination in product info → Mitigation: Tool-only data access, no generation for facts
- Platform API changes → Mitigation: Adapter pattern, quick-swap capability

### Phase 6 — AI Features + Advanced (Weeks 23-28)
**Milestone:** Full AI suite + advanced ecommerce features

**Deliverables:**
- AI product enrichment (with approval flow)
- Semantic search + personalized recommendations
- Analytics insights dashboard
- Support assistant (policy-grounded)
- Abandoned cart recovery
- Loyalty points system
- Product bundles
- Subscriptions (recurring orders)
- A/B testing framework
- Localization (i18n) infrastructure
- TikTok integration
- Multi-warehouse inventory management
- Advanced reports + export

**Risks:**
- AI cost at scale → Mitigation: Caching, batching, model selection per feature
- Feature creep → Mitigation: Strict MoSCoW within phase, defer P3 items

---

## 16) "Most Sophisticated Apps" Checklist

### Advanced Features Matrix

| Feature | Phase | Priority | Description |
|---------|-------|----------|-------------|
| Product Bundles | 6 | P1 | Bundle products with discount |
| Subscriptions | 6 | P2 | Recurring orders (weekly/monthly) |
| Loyalty Program | 6 | P1 | Points earn/redeem system |
| Abandoned Cart Recovery | 6 | P1 | Email/WhatsApp reminders at 1h, 24h, 72h |
| A/B Testing | 6 | P2 | Test headlines, CTAs, layouts, prices |
| Localization (i18n) | 6 | P1 | Multi-language UI, RTL support, locale-specific formatting |
| Multi-currency | 3 | P1 | Auto-detect + manual select, live FX rates |
| Wishlist | 2 | P1 | Save items, share wishlist, back-in-stock notify |
| Reviews & Ratings | 2 | P1 | Verified purchase badge, admin moderation |
| SEO Optimization | 2 | P1 | Meta tags, structured data (JSON-LD), sitemap, robots.txt |
| PWA Support | 2 | P2 | Installable, offline product browsing, push notifications |
| Gift Cards | 4 | P2 | Digital gift cards, balance tracking |
| Product Comparisons | 6 | P3 | Side-by-side comparison table |
| Recently Viewed | 2 | P2 | LocalStorage-based, synced for logged-in users |
| Stock Notifications | 2 | P1 | "Notify me when back in stock" |
| Dynamic Pricing | 6 | P2 | Time-based, demand-based, customer-segment pricing |
| Multi-warehouse | 6 | P1 | Stock per warehouse, smart fulfillment routing |
| Order Splitting | 6 | P2 | Split across warehouses for fastest delivery |
| Custom Fields | 4 | P2 | Admin-defined custom fields on products, orders, customers |
| Webhooks (outbound) | 4 | P2 | Admin-configured webhooks for events |
| Import/Export | 1 | P1 | CSV import/export for products, customers, orders |
| Bulk Operations | 3 | P1 | Bulk price update, bulk inventory, bulk status change |
| Scheduled Publishing | 4 | P2 | Products, pages, blog posts — schedule publish/unpublish |
| Multi-language Content | 6 | P1 | Product names/descriptions per language |
| Tax Auto-calculation | 3 | P1 | Country/state-specific tax rates, auto on checkout |
| Coupons & Promos | 3 | P1 | Percentage, fixed, free shipping, BOGO, min purchase |
| Customer Segments | 4 | P1 | Auto-segments (VIP, at-risk, new) + manual tags |
| Social Proof | 2 | P2 | "X people viewing", "Sold Y this week" |
| Live Search | 2 | P1 | As-you-type search with product thumbnails |
| Faceted Filtering | 2 | P1 | Multi-select filters with counts |
| Infinite Scroll | 2 | P2 | Mobile: infinite scroll, Desktop: pagination |
| Image Optimization | 2 | P1 | WebP conversion, responsive srcset, lazy loading |
| Email Marketing | 4 | P2 | Segment-based campaigns, A/B subject lines |
| Analytics Events | 2 | P1 | GA4 integration, custom events for conversions |
| Accessibility (a11y) | 2 | P1 | WCAG AA across all pages, keyboard navigation, screen reader |
| Performance Budget | 2 | P1 | LCP < 2.5s, FID < 100ms, CLS < 0.1, bundle < 200KB |

---

## Appendix A: MakeinWood Logo Analysis Result

Based on the provided logo:
- **Dominant colors:** Golden wood (#8B6914), Dark walnut (#5C3D0E), Light oak (#C49A3C), Cream (#F5F0E8), Espresso text (#2D1A07)
- **Style signals:** Two CNC/router machines on wood planks, circular badge layout, serif typography, symmetrical composition
- **Classification:** Luxury/Artisan (warm tones, craftsmanship imagery, serif text, circular emblem)
- **Typography recommendation:** Playfair Display (serif, for headings) + Source Sans Pro (sans-serif, for body)
- **Radius:** 4px default (subtle, not too sharp or playful)
- **Shadow warmth:** Warm-toned shadows using rgba(45,26,7,x)

## Appendix B: Assumptions Made

1. **Hosting:** Cloud-hosted (Azure recommended for SQL Server affinity), but architecture is cloud-agnostic
2. **CDN:** Azure CDN or CloudFront for static assets and images
3. **Cache:** Redis for session store, idempotency keys, rate limiting, and query caching
4. **Queue:** Celery with Redis broker for async tasks (emails, AI processing, reconciliation)
5. **File storage:** Azure Blob Storage or S3 for product images and logos
6. **AI Provider:** OpenAI GPT-4o for social agent and content; can be swapped
7. **Search:** Full-text search via SQL Server initially; Elasticsearch/Algolia in Phase 6
8. **Booking timezone:** Customer selects timezone during booking; backend stores UTC
9. **Currency conversion:** Rates from Open Exchange Rates API, cached 1 hour
10. **SSL:** Let's Encrypt or managed certificates via cloud provider
11. **CI/CD:** GitHub Actions for automated testing and deployment

---

*End of Specification — MakeinWood v1.0.0*
