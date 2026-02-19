# 🎨 Admin Page Editor - Complete Guide

## Overview
You now have a **complete Admin Page Editor system** that allows you to:
- ✅ Upload and manage hero images (max 5 images)
- ✅ Create an auto-playing image slider with navigation dots
- ✅ Edit page content dynamically
- ✅ Multi-select image upload
- ✅ Full CRUD operations on hero images

---

## 🚀 Getting Started

### 1. Run the Migration (If Not Already Done)

**Option A - Using Python:**
```bash
python -c "import pyodbc; conn = pyodbc.connect('DRIVER={SQL Server};SERVER=localhost;DATABASE=MakeinWoodDB;Trusted_Connection=yes;'); cursor = conn.cursor(); sql = open('migrations/V2__page_content_manager.sql').read(); for statement in sql.split(';'): cursor.execute(statement) if statement.strip(); conn.commit(); conn.close()"
```

**Option B - Using SQL Server Management Studio:**
1. Open SSMS and connect to your database
2. Open `migrations/V2__page_content_manager.sql`
3. Execute the script (F5)

### 2. Restart Your Server
```bash
python app.py
```

### 3. Access the Page Editor
Navigate to: **http://127.0.0.1:5000/admin/page-editor**

---

## 📸 Hero Image Management

### Upload Multiple Images (Recommended Method)

1. **Go to Admin Page Editor** → Hero Images tab
2. **Click the file input** or drag and drop images
3. **Select up to 5 images** (JPG, PNG, GIF, WebP)
4. **Click "Upload Images"**
5. Images are automatically added to the slider!

### Add Image from URL

1. Click **"+ Add From URL"** button
2. Fill in the form:
   - **Image URL** * (required) - e.g., `/static/images/hero-furniture.jpg`
   - **Title** - HTML allowed! e.g., `Where Wood Meets <span style="color:#b8d4a8;">Artistry</span>`
   - **Subtitle** - Description text
   - **Button Text** - e.g., "Shop Collection"
   - **Button Link** - e.g., "/shop"
   - **Sort Order** - Lower numbers appear first (0, 1, 2, etc.)
3. Click **"Save"**

### Edit Existing Images

1. Find the image card in the list
2. Click **"Edit"** button
3. Modify any fields
4. Click **"Save"**

### Activate/Deactivate Images

- Click **"Deactivate"** to hide an image from the slider
- Click **"Activate"** to show it again
- Deactivated images won't appear on the homepage

### Delete Images

1. Click **"Delete"** button on any image card
2. Confirm deletion
3. Image is permanently removed (but file stays in `static/images`)

---

## 🎞️ Hero Slider Features

### Automatic Features:
- **Auto-play** - Slides change every 5 seconds
- **Navigation Dots** - Click any dot to jump to that slide
- **Arrow Navigation** - Click left/right arrows to navigate
- **Smooth Transitions** - 1-second fade between slides
- **Responsive** - Works on all screen sizes

### Slider Behavior:
- **Single Image**: No slider controls, just displays the image
- **Multiple Images**: Full slider with dots, arrows, and auto-play
- **No Images**: Falls back to default hero image (`hero-furniture.jpg`)

### Content Updates:
When you add custom title/subtitle/button to an image:
- Content changes as slides transition
- Smooth fade animations between slides
- Maintains default content if fields are empty

---

## 📝 Page Sections Editor

### Edit Homepage Sections:
1. Go to **Admin Page Editor** → Page Sections tab
2. Find the section you want to edit:
   - **HERO_TAGLINE** - "HANDCRAFTED EXCELLENCE"
   - **HERO_TITLE** - Main heading (HTML allowed)
   - **HERO_DESCRIPTION** - Subtitle text
   - **SERVICES_CTA_TITLE** - "Bring Your Vision to Life"
   - **SERVICES_CTA_DESCRIPTION** - CTA description
3. Edit the text in the textarea
4. Click **"Save"** button

### Using HTML:
You can use HTML in title fields:
```html
Where Wood Meets <span style="color:#b8d4a8;">Artistry</span>
```

---

## 🔧 API Endpoints

### Public Endpoints (No Auth Required):
- `GET /api/v1/page-content/hero-images` - Get active hero images
- `GET /api/v1/page-content/sections/{page_name}` - Get page sections

### Admin Endpoints (Auth Required):
- `GET /api/v1/admin/page-editor/hero-images` - List all hero images
- `POST /api/v1/admin/page-editor/hero-images` - Create new hero image
- `PATCH /api/v1/admin/page-editor/hero-images/{id}` - Update hero image
- `DELETE /api/v1/admin/page-editor/hero-images/{id}` - Delete hero image
- `POST /api/v1/admin/page-editor/upload` - Upload multiple images (max 5)
- `GET /api/v1/admin/page-editor/sections/{page}` - Get page sections (admin)
- `PATCH /api/v1/admin/page-editor/sections/{page}/{key}` - Update section

---

## 🎨 Frontend Implementation

### How It Works:
1. **Page Load**: JavaScript fetches hero images from API
2. **Slider Init**: Creates slides, dots, and arrows dynamically
3. **Auto-play**: Rotates through slides every 5 seconds
4. **User Interaction**: Clicking dots/arrows stops auto-play temporarily
5. **Content Update**: Title/subtitle/button update on each slide

### Customization:
Edit `/templates/storefront/home.html` to customize:
- **Slide Duration**: Change `5000` to any milliseconds (line ~180)
- **Transition Speed**: Change `1s` in opacity transition (line ~120)
- **Overlay Darkness**: Change `rgba(0,0,0,0.5)` opacity (line ~65)
- **Button Styles**: Modify button styles inline (lines ~75-76)

---

## 📊 Database Schema

### `hero_images` Table:
```sql
- id VARCHAR(36) PRIMARY KEY
- image_url VARCHAR(500) NOT NULL
- title VARCHAR(200)
- subtitle VARCHAR(500)
- button_text VARCHAR(100)
- button_link VARCHAR(500)
- sort_order INT DEFAULT 0
- is_active BIT DEFAULT 1
- created_at DATETIME
- updated_at DATETIME
```

### `page_sections` Table:
```sql
- id VARCHAR(36) PRIMARY KEY
- page_name VARCHAR(100) NOT NULL (e.g., 'home')
- section_key VARCHAR(100) NOT NULL (e.g., 'hero_title')
- content_type VARCHAR(50) NOT NULL ('text', 'html', 'json')
- content_value TEXT
- is_active BIT DEFAULT 1
- sort_order INT DEFAULT 0
- created_at DATETIME
- updated_at DATETIME
```

---

## 🎯 Best Practices

### Image Guidelines:
- **Resolution**: Use high-quality images (1920x1080 or higher)
- **File Size**: Optimize images to < 500KB for fast loading
- **Format**: JPEG for photos, PNG for graphics with transparency
- **Aspect Ratio**: 16:9 works best for hero images
- **Subject Position**: Keep important elements centered (text overlay area)

### Content Guidelines:
- **Title**: Keep under 60 characters for readability
- **Subtitle**: 2-3 lines maximum (150-200 characters)
- **Button Text**: 2-3 words (e.g., "Shop Now", "Learn More", "Get Started")
- **Consistency**: Use similar styling across all slides

### Performance:
- **Max 5 Images**: More images = slower loading
- **Lazy Loading**: Images load efficiently in background
- **Caching**: Browser caches images after first load
- **Preloading**: First image loads immediately

---

## 🐛 Troubleshooting

### "No hero images yet" message:
- **Solution**: Upload images or check database connection
- **Check**: Run `SELECT * FROM hero_images` in SQL Server

### Images not displaying:
- **Check file path**: Ensure `/static/images/filename.jpg` is correct
- **Check file exists**: Verify file is in `static/images` folder
- **Check permissions**: Ensure `is_active = 1` in database

### Slider not auto-playing:
- **Check**: Browser console for JavaScript errors
- **Verify**: Multiple active images exist (slider needs 2+)
- **Reload**: Hard refresh (Ctrl+Shift+R)

### Upload fails:
- **Check format**: Only JPG, PNG, GIF, WebP allowed
- **Check size**: Most servers limit to 10MB per file
- **Check count**: Max 5 files at once
- **Check quota**: Max 5 hero images total

---

## 🚀 Advanced Features

### Conditional Content:
You can show different content per slide by setting custom title/subtitle/button for each image.

### Dynamic Sections:
Create new page sections in database:
```sql
INSERT INTO page_sections (id, page_name, section_key, content_type, content_value, is_active)
VALUES (NEWID(), 'home', 'custom_section', 'html', '<div>Your HTML Here</div>', 1)
```

### Category Images (Coming Soon):
The `category_images` table is ready for managing product category visuals.

---

## 📝 Quick Start Checklist

- [ ] Run migration to create tables
- [ ] Restart Flask server
- [ ] Login as admin
- [ ] Navigate to `/admin/page-editor`
- [ ] Upload 2-5 hero images
- [ ] Add titles and button text
- [ ] Set sort order (0, 1, 2, etc.)
- [ ] Activate all images
- [ ] Visit homepage to see slider!
- [ ] Edit page sections if needed

---

## 🎊 What You Can Do Now

As an **admin**, you can:
1. ✅ **Upload up to 5 hero images** with multi-select
2. ✅ **Create automatic image slider** with navigation dots
3. ✅ **Edit each slide's content** (title, subtitle, button)
4. ✅ **Reorder slides** with sort_order
5. ✅ **Activate/deactivate slides** dynamically
6. ✅ **Edit page sections** like taglines and CTA text
7. ✅ **See changes live** without code edits

**No More Code Editing!** Everything is managed through the admin panel! 🎨✨

---

## 📞 Support

Need help? Check these files:
- **Admin UI**: `templates/admin/page_editor.html`
- **API**: `page_editor/__init__.py`
- **Frontend**: `templates/storefront/home.html`
- **Migration**: `migrations/V2__page_content_manager.sql`
- **App Config**: `app.py` (blueprint registration)

**Enjoy your new powerful page editor! 🚀**
