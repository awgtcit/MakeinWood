(function(){
    const STORAGE_TOKEN = 'miw_token';
    const STORAGE_REFRESH = 'miw_refresh_token';

    const STATE = {
        token: localStorage.getItem(STORAGE_TOKEN),
        mode: 'create',
        record: null,
    };

    function getEl(id) {
        return document.getElementById(id);
    }

    function getModal() {
        return getEl('product-modal');
    }

    function getForm() {
        return getEl('product-form');
    }

    function getImageManager() {
        return window.miwProductImageManager || null;
    }

    function isTokenExpired(token) {
        if (!token) return true;
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            if (!payload.exp) return false;
            return Math.floor(Date.now() / 1000) >= payload.exp;
        } catch (err) {
            return true;
        }
    }

    async function refreshAdminToken() {
        const refreshToken = localStorage.getItem(STORAGE_REFRESH);
        if (!refreshToken) return false;

        try {
            const res = await fetch('/api/v1/auth/refresh', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ refresh_token: refreshToken }),
            });
            const data = await res.json();
            if (res.ok && data.data?.access_token) {
                localStorage.setItem(STORAGE_TOKEN, data.data.access_token);
                if (data.data.refresh_token) {
                    localStorage.setItem(STORAGE_REFRESH, data.data.refresh_token);
                }
                STATE.token = data.data.access_token;
                return true;
            }
        } catch (err) {
            console.error('Refresh token failed', err);
        }

        return false;
    }

    async function ensureAdminToken() {
        let token = localStorage.getItem(STORAGE_TOKEN);
        if (!token) return null;

        if (isTokenExpired(token)) {
            const refreshed = await refreshAdminToken();
            if (!refreshed) return null;
            token = localStorage.getItem(STORAGE_TOKEN);
        }

        STATE.token = token;
        return token;
    }

    function decodeToken(token) {
        try {
            return JSON.parse(atob(token.split('.')[1]));
        } catch (err) {
            return null;
        }
    }

    async function ensureAdminAccess() {
        const token = await ensureAdminToken();
        if (!token) return false;
        const payload = decodeToken(token);
        if (!payload || !Array.isArray(payload.roles)) return false;
        return payload.roles.includes('admin') || payload.roles.includes('super_admin') || payload.roles.includes('staff');
    }

    async function modalAdminFetch(url, options = {}, hasRetried = false) {
        const token = await ensureAdminToken();
        if (!token) return null;

        const headers = options.headers ? { ...options.headers } : {};
        headers.Authorization = 'Bearer ' + token;
        if (!headers['Content-Type'] && !(options.body instanceof FormData)) {
            headers['Content-Type'] = 'application/json';
        }

        let response = await fetch(url, { ...options, headers });

        if (response.status === 401 && !hasRetried) {
            const refreshed = await refreshAdminToken();
            if (!refreshed) return response;
            response = await modalAdminFetch(url, options, true);
        }

        return response;
    }

    function resetProductForm() {
        const form = getForm();
        if (!form) return;
        form.reset();
        getEl('pm-id').value = '';
        getEl('pm-status').value = 'draft';
        getEl('pm-stock').value = '0';
        const enrichBtn = getEl('btn-enrich');
        if (enrichBtn) enrichBtn.style.display = 'none';
        const error = getEl('pm-error');
        if (error) error.textContent = '';
        const imageManager = getImageManager();
        if (imageManager && typeof imageManager.reset === 'function') {
            imageManager.reset();
        }
        const categoryManager = window.miwProductCategoryManager || null;
        if (categoryManager && typeof categoryManager.reset === 'function') {
            categoryManager.reset();
        }
        const variantManager = window.miwProductVariantManager || null;
        if (variantManager && typeof variantManager.reset === 'function') {
            variantManager.reset();
        }
        const groupManager = window.miwProductGroupManager || null;
        if (groupManager && typeof groupManager.set === 'function') {
            groupManager.set('');
        }
    }

    function hydrateProductForm(product) {
        getEl('pm-id').value = product.id || '';
        getEl('pm-name').value = product.name || '';
        getEl('pm-price').value = product.base_price ?? '';
        getEl('pm-compare').value = product.compare_at_price ?? '';
        getEl('pm-sku').value = product.sku || '';
        getEl('pm-stock').value = product.stock_quantity ?? 0;
        getEl('pm-material').value = product.material || '';
        getEl('pm-status').value = product.status || 'draft';
        getEl('pm-short-desc').value = product.short_description || '';
        getEl('pm-description').value = product.description || '';
        getEl('pm-tags').value = Array.isArray(product.tags) ? product.tags.join(', ') : '';
        const categoryManager = window.miwProductCategoryManager || null;
        if (categoryManager && typeof categoryManager.setSelected === 'function') {
            categoryManager.setSelected(product);
        }
        const imageManager = getImageManager();
        if (imageManager && typeof imageManager.loadExisting === 'function') {
            const imageUrls = Array.isArray(product.images)
                ? product.images.map((image) => image?.url || image?.image_url).filter(Boolean)
                : [];
            imageManager.loadExisting(imageUrls);
        }
        const variantManager = window.miwProductVariantManager || null;
        if (variantManager && typeof variantManager.load === 'function') {
            variantManager.load(Array.isArray(product.variants) ? product.variants : []);
        }
        const groupManager = window.miwProductGroupManager || null;
        if (groupManager) {
            if (typeof groupManager.load === 'function') groupManager.load();
            if (typeof groupManager.set === 'function') groupManager.set(product.variant_group || '');
        }
    }

    function buildPayload() {
        const compareInput = getEl('pm-compare').value;
        const tagsRaw = getEl('pm-tags').value || '';
        const skuValue = getEl('pm-sku').value.trim();
        const descriptionValue = getEl('pm-description').value.trim();
        const categoryManager = window.miwProductCategoryManager || null;
        const categoryIds = categoryManager && typeof categoryManager.getSelectedIds === 'function'
            ? categoryManager.getSelectedIds()
            : [];
        const newCategoryName = categoryManager && typeof categoryManager.getNewCategoryName === 'function'
            ? categoryManager.getNewCategoryName()
            : '';

        const payload = {
            name: getEl('pm-name').value.trim(),
            base_price: parseFloat(getEl('pm-price').value || 0),
            stock_quantity: parseInt(getEl('pm-stock').value || 0, 10),
            status: getEl('pm-status').value,
            tags: tagsRaw ? tagsRaw.split(',').map((item) => item.trim()).filter(Boolean) : [],
        };

        if (categoryIds.length) {
            payload.category_ids = categoryIds;
        }
        if (newCategoryName) {
            payload.new_category_name = newCategoryName;
        }

        const imageManager = getImageManager();
        if (imageManager && typeof imageManager.getUploadedUrls === 'function') {
            payload.image_urls = imageManager.getUploadedUrls();
        }

        const variantManager = window.miwProductVariantManager || null;
        if (variantManager && typeof variantManager.getVariants === 'function') {
            payload.variants = variantManager.getVariants(); // may throw on invalid row
        }

        const groupManager = window.miwProductGroupManager || null;
        if (groupManager && typeof groupManager.get === 'function') {
            payload.variant_group = groupManager.get(); // '' clears the link on edit
        }

        if (!Array.isArray(payload.image_urls) || payload.image_urls.length === 0) {
            throw new Error('Upload at least one product image.');
        }

        if (descriptionValue) {
            payload.description = descriptionValue;
        }

        if (compareInput) {
            payload.compare_at_price = parseFloat(compareInput);
        }

        if (skuValue) {
            payload.sku = skuValue;
        }

        if (!Number.isFinite(payload.base_price) || payload.base_price <= 0) {
            throw new Error('Enter a valid price greater than 0.');
        }
        if (Object.prototype.hasOwnProperty.call(payload, 'compare_at_price') && !Number.isFinite(payload.compare_at_price)) {
            throw new Error('Enter a valid compare-at price.');
        }
        if (!payload.name) {
            throw new Error('Product name is required.');
        }
        if (!payload.category_ids && !payload.new_category_name) {
            throw new Error('Select a category or choose Other to create one.');
        }
        if (!Number.isFinite(payload.stock_quantity) || payload.stock_quantity < 0) {
            payload.stock_quantity = 0;
        }

        return payload;
    }

    async function saveSharedProduct(event) {
        event.preventDefault();

        const errorEl = getEl('pm-error');
        if (errorEl) errorEl.textContent = '';

        try {
            const payload = buildPayload();
            const productId = getEl('pm-id').value || (STATE.mode === 'edit' ? STATE.record?.id : null);
            const isEdit = STATE.mode === 'edit' && !!productId;
            const url = isEdit ? `/api/v1/admin/products/${productId}` : '/api/v1/admin/products';
            const method = isEdit ? 'PUT' : 'POST';

            if (errorEl) {
                errorEl.style.color = '#444';
                errorEl.textContent = isEdit ? 'Saving product...' : 'Creating product...';
            }

            const res = await modalAdminFetch(url, {
                method,
                body: JSON.stringify(payload),
            });

            if (!res) {
                throw new Error('Invalid or expired token.');
            }

            const data = await res.json();
            if (!res.ok) {
                throw new Error(data?.error?.message || data?.message || 'Save failed.');
            }

            if (errorEl) {
                errorEl.style.color = '#2e7d32';
                errorEl.textContent = data.message || 'Product saved successfully.';
            }

            setTimeout(() => {
                closeProductModal();
                window.location.reload();
            }, 700);
        } catch (err) {
            if (errorEl) {
                errorEl.style.color = '#c00';
                errorEl.textContent = err.message || 'Failed to save product.';
            }
        }
    }

    function openSharedProductModal(mode = 'create', product = null) {
        const modal = getModal();
        const title = getEl('pm-title');

        if (!modal || !title || !getForm()) {
            alert('Product form is not available on this page.');
            return;
        }

        STATE.mode = mode;
        STATE.record = product;

        resetProductForm();

        if (mode === 'edit' && product) {
            title.textContent = 'Edit Product';
            hydrateProductForm(product);
        } else {
            title.textContent = 'Add Product';
            if (!window.location.pathname.startsWith('/admin')) {
                getEl('pm-status').value = 'active';
            }
        }

        const categoryManager = window.miwProductCategoryManager || null;
        if (categoryManager && typeof categoryManager.load === 'function') {
            const selectedId = mode === 'edit' && product && Array.isArray(product.categories) && product.categories.length
                ? product.categories[0].id
                : '';
            categoryManager.load(selectedId);
        }

        const groupManager = window.miwProductGroupManager || null;
        if (groupManager && typeof groupManager.load === 'function') {
            groupManager.load();
        }

        modal.style.display = 'flex';
    }

    function closeProductModal() {
        const modal = getModal();
        if (!modal) return;
        modal.style.display = 'none';
    }

    window.closeProductModal = closeProductModal;
    window.saveProduct = saveSharedProduct;
    window.miwEnsureAdminAccess = ensureAdminAccess;
    window.miwOpenStorefrontProductModal = async function(mode = 'create', product = null) {
        const allowed = await ensureAdminAccess();
        if (!allowed) {
            alert('Admin access required to manage products.');
            return;
        }
        openSharedProductModal(mode, product);
    };

    window.enrichProduct = window.enrichProduct || function() {
        alert('AI enrichment is only available in the admin products dashboard.');
    };
})();
