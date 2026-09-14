# Google Search Console Verification & Indexing Setup Guide

This guide details how to verify domain ownership of your **My-Blog** instance in Google Search Console (GSC), submit the dynamic XML sitemap, monitor Core Web Vitals, and manage indexing.

---

## 1. Creating Your Search Console Property

1. Navigate to [Google Search Console](https://search.google.com/search-console).
2. Click **Add Property** in the left sidebar dropdown.
3. Choose one of two property types:
   - **URL prefix property** (e.g., `https://yourdomain.com`): Recommended for immediate verification using our built-in meta tag or HTML route.
   - **Domain property** (e.g., `yourdomain.com`): Requires DNS TXT record verification through your DNS registrar (Route 53, Cloudflare, Namecheap).

---

## 2. Built-in Verification Methods

My-Blog supports **two instantaneous zero-downtime verification methods** without modifying server code or redeploying Docker containers:

### Method A: HTML Meta Tag Verification (Recommended)

1. In Search Console, select **HTML tag** under "Other verification methods".
2. Google will provide a `<meta>` tag like:
   ```html
   <meta name="google-site-verification" content="abcdef1234567890_XYZ" />
   ```
3. Copy either the entire token (`abcdef1234567890_XYZ`) or the full tag.
4. Log in to your My-Blog admin account.
5. Go to **Admin Console** → **Site Settings** (`/admin/settings`).
6. Paste the token into the **Google Search Console Verification** field.
7. Click **Save Platform Settings**.
8. Return to Search Console and click **Verify**. Google immediately detects the meta tag in the `<head>` of your homepage.

### Method B: Dynamic HTML File Route Verification

1. In Search Console, select **HTML file** verification.
2. Google specifies a filename such as:
   `google4b8f029a1c890def.html`
3. My-Blog includes a native dynamic endpoint matching `@seo_bp.route("/google<token>.html")` in `app/routes/seo_rss.py`.
4. When Google crawlers make an HTTP GET request to `https://yourdomain.com/google4b8f029a1c890def.html`, My-Blog responds with `HTTP 200 OK` and body:
   `google-site-verification: google4b8f029a1c890def.html`
5. Click **Verify** in Search Console to confirm ownership instantly.

---

## 3. Submitting the Dynamic XML Sitemap

My-Blog dynamically generates a comprehensive, real-time XML sitemap conforming to Sitemaps.org 0.9 schema at `/sitemap.xml`.

### Steps:
1. In the Google Search Console sidebar, navigate to **Index** → **Sitemaps**.
2. Under "Add a new sitemap", enter:
   `sitemap.xml`
3. Click **Submit**.
4. GSC will fetch and parse the sitemap. Status should show **Success** with discovered URLs.

### What is Included in `/sitemap.xml`:
- Core landing pages: `/`, `/categories`, `/search`, `/api/v1/docs`, `/privacy`, `/terms`
- All active category hub pages: `/category/<category_slug>`
- All published tag archive pages: `/tag/<tag_name>`
- All active author profile pages: `/author/<username>`
- All published blog stories with their clean slug URLs: `/post/<slug>`
- Real-time `<lastmod>` timestamps in ISO 8601 format (`YYYY-MM-DDTHH:MM:SSZ`)
- Automatic crawler change frequency (`weekly`, `daily`, `monthly`) and priorities (`1.0` to `0.4`).

---

## 4. Robots.txt Compliance Check

Ensure Googlebot can properly crawl public assets:
1. Navigate to `https://yourdomain.com/robots.txt`.
2. Confirm that:
   - `User-agent: *` is present.
   - Public pages (`/post/`, `/category/`, `/tag/`, `/author/`) are allowed.
   - Private endpoints (`/admin/`, `/api/`, `/drafts`, `/create`, `/edit/`, `/delete/`, `/login`, `/register`, `/notifications`, `/bookmarks`, `/account/`) are disallowed.
   - `Sitemap: https://yourdomain.com/sitemap.xml` is declared at the bottom.

---

## 5. Requesting Instant Indexing for New Posts

After publishing an article:
1. Copy the full article URL (e.g., `https://yourdomain.com/post/cloud-native-security-9a7d3f11`).
2. In GSC, paste the URL into the top search bar (**Inspect any URL in "yourdomain.com"**).
3. If not yet indexed, click **Request Indexing**.
4. The Googlebot crawler is queued to inspect the page within a few minutes to hours.

---

## 6. Monitoring Core Web Vitals & Search Performance

1. **Page Experience & Core Web Vitals**:
   - Navigate to **Experience** → **Core Web Vitals**.
   - Monitor **LCP** (Largest Contentful Paint < 2.5s), **FID/INP** (Interaction to Next Paint < 200ms), and **CLS** (Cumulative Layout Shift < 0.1).
   - Our modern optimizations (`fetchpriority="high"`, WebP compression, explicit CSS aspect-ratio on cards and post covers) ensure green scores.
2. **Performance Report**:
   - Check queries, impressions, clicks, and average CTR under **Performance** → **Search Results**.
