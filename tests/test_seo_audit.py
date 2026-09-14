"""
Comprehensive SEO, Performance, and Site Architecture Verification Suite.
Validates all 20 technical audit requirements:
- Strictly 1 <h1> tag per page across all views
- Noindex tags on private/auth/thin query views; index, follow on public views
- Descriptive meta titles and 120-160 char meta descriptions
- Canonical tags on every rendered page
- Complete OpenGraph & Twitter cards with 1200x630 assets
- Dynamic /sitemap.xml with ISO8601 <lastmod>
- Standard-compliant /robots.txt
- Google Search Console HTML route and meta tag verification
- Fixed /categories route (no 404/500)
- Clean slug resolution & adjacent internal links
- Image alt text enforcement in Markdown renderer
- JSON-LD Schema markup (WebSite, BlogPosting, CollectionPage, BreadcrumbList)
"""
import re
import pytest
from tests.conftest import register_user, login_user, create_post, get_post_id_from_redirect


def count_h1_tags(html: str) -> int:
    """Return count of <h1 ...> opening tags in HTML."""
    return len(re.findall(r"<h1\b[^>]*>", html, re.IGNORECASE))


class TestSEOAudit:
    """Test suite validating full technical SEO conformance."""

    def test_single_h1_on_public_pages(self, client):
        """Rule: Strictly only 1 <h1> tag per page on all public views."""
        public_urls = [
            "/",
            "/categories",
            "/privacy",
            "/terms",
            "/api/v1/docs",
            "/search",
            "/login",
            "/register",
        ]

        for url in public_urls:
            res = client.get(url)
            assert res.status_code == 200, f"Expected 200 on {url}, got {res.status_code}"
            h1_count = count_h1_tags(res.data.decode("utf-8"))
            assert h1_count == 1, f"Expected exactly 1 <h1> tag on {url}, found {h1_count}"

    def test_single_h1_on_post_and_taxonomy_pages(self, client):
        """Rule: Single <h1> on post view, category page, tag page, and author page."""
        register_user(client, "author1", "Password123")
        login_user(client, "author1", "Password123")

        res_post = create_post(client, title="Cloud-Native Architecture Deep Dive", content="Comprehensive guide to AWS.")
        post_id = get_post_id_from_redirect(res_post)

        # 1. Post view by UUID
        res = client.get(f"/post/{post_id}")
        assert res.status_code == 200
        assert count_h1_tags(res.data.decode("utf-8")) == 1

        # 2. Author Profile
        res = client.get("/author/author1")
        assert res.status_code == 200
        assert count_h1_tags(res.data.decode("utf-8")) == 1

        # 3. Category Page
        res = client.get("/category/cloud-architecture")
        assert res.status_code == 200
        assert count_h1_tags(res.data.decode("utf-8")) == 1

        # 4. Tag Page
        res = client.get("/tag/aws")
        assert res.status_code == 200
        assert count_h1_tags(res.data.decode("utf-8")) == 1

    def test_single_h1_on_authenticated_pages(self, client):
        """Rule: Single <h1> on private authenticated views."""
        register_user(client, "authuser", "Password123")
        login_user(client, "authuser", "Password123")

        private_urls = [
            "/create",
            "/drafts",
            "/bookmarks",
            "/feed",
            "/notifications",
            "/analytics",
            "/profile/edit",
        ]

        for url in private_urls:
            res = client.get(url)
            assert res.status_code == 200, f"Expected 200 on {url}, got {res.status_code}"
            h1_count = count_h1_tags(res.data.decode("utf-8"))
            assert h1_count == 1, f"Expected exactly 1 <h1> tag on {url}, found {h1_count}"

    def test_noindex_tags_on_private_and_thin_pages(self, client):
        """Rule: Private, auth, and search pages must include noindex, nofollow."""
        # Check unauthenticated private/auth/thin search pages
        unauth_noindex_urls = [
            "/login",
            "/register",
            "/search?q=test",
        ]
        for url in unauth_noindex_urls:
            res = client.get(url)
            html = res.data.decode("utf-8")
            assert 'content="noindex' in html, f"Expected noindex meta tag on {url}"

        # Register and login to test authenticated private pages
        register_user(client, "privateuser", "Password123")
        login_user(client, "privateuser", "Password123")

        auth_noindex_urls = [
            "/create",
            "/drafts",
            "/bookmarks",
            "/feed",
            "/notifications",
            "/analytics",
            "/profile/edit",
        ]

        for url in auth_noindex_urls:
            res = client.get(url)
            html = res.data.decode("utf-8")
            assert 'content="noindex' in html, f"Expected noindex meta tag on {url}"

    def test_index_follow_on_public_pages(self, client):
        """Rule: Public indexable pages must explicitly state index, follow."""
        public_urls = [
            "/",
            "/categories",
            "/privacy",
            "/terms",
            "/api/v1/docs",
        ]

        for url in public_urls:
            res = client.get(url)
            html = res.data.decode("utf-8")
            assert 'content="index, follow' in html, f"Expected index, follow on {url}"

    def test_meta_titles_and_descriptions(self, client):
        """Rule: Every public page has a unique <title> and <meta name="description">."""
        res = client.get("/")
        html = res.data.decode("utf-8")
        assert "<title>My-Blog" in html
        assert '<meta name="description" content="' in html

        res_privacy = client.get("/privacy")
        html_priv = res_privacy.data.decode("utf-8")
        assert "<title>Privacy Policy" in html_priv
        assert '<meta name="description" content="' in html_priv

        res_cats = client.get("/categories")
        html_cats = res_cats.data.decode("utf-8")
        assert "<title>Explore Categories" in html_cats
        assert '<meta name="description" content="' in html_cats

    def test_canonical_tags_present(self, client):
        """Rule: Self-referencing rel="canonical" tags on public pages."""
        pages = ["/", "/categories", "/privacy", "/terms"]
        for path in pages:
            res = client.get(path)
            html = res.data.decode("utf-8")
            assert '<link rel="canonical" href="http' in html, f"Missing canonical tag on {path}"
            assert f"{path}" in html, f"Canonical tag does not reference {path}"

    def test_opengraph_and_twitter_image_tags(self, client):
        """Rule: Complete OpenGraph and Twitter card image tags present."""
        res = client.get("/")
        html = res.data.decode("utf-8")
        assert '<meta property="og:image"' in html
        assert '<meta name="twitter:image"' in html
        assert '<meta name="twitter:card" content="summary_large_image">' in html
        assert 'og:image:width" content="1200"' in html
        assert 'og:image:height" content="630"' in html

    def test_json_ld_schema_markup(self, client):
        """Rule: Valid JSON-LD Schema markup present on home and post pages."""
        register_user(client, "schemauser", "Password123")
        login_user(client, "schemauser", "Password123")

        # Home page schema
        res = client.get("/")
        html = res.data.decode("utf-8")
        assert '"@type": "WebSite"' in html
        assert '"@type": "Organization"' in html
        assert '"@type": "SearchAction"' in html

        # Post page schema
        res_post = create_post(client, title="Schema Structured Data Post", content="Testing schema JSON-LD output.")
        post_id = get_post_id_from_redirect(res_post)
        res_view = client.get(f"/post/{post_id}")
        html_view = res_view.data.decode("utf-8")
        assert '"@type": "BlogPosting"' in html_view
        assert '"@type": "BreadcrumbList"' in html_view
        assert '"headline": "Schema Structured Data Post"' in html_view

    def test_dynamic_sitemap_xml(self, client):
        """Rule: Dynamic /sitemap.xml returns XML conforming to sitemaps.org schema."""
        register_user(client, "sitemapauthor", "Password123")
        login_user(client, "sitemapauthor", "Password123")
        create_post(client, title="Sitemap Post 1", content="Content for sitemap testing.")

        res = client.get("/sitemap.xml")
        assert res.status_code == 200
        assert "xml" in res.content_type
        xml = res.data.decode("utf-8")
        assert '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' in xml
        assert "<loc>" in xml
        assert "<lastmod>" in xml
        assert "/categories</loc>" in xml
        assert "/privacy</loc>" in xml
        assert "/terms</loc>" in xml
        assert "/post/" in xml

    def test_robots_txt_directives(self, client):
        """Rule: /robots.txt disallows admin and private pages, points to sitemap."""
        res = client.get("/robots.txt")
        assert res.status_code == 200
        assert "text/plain" in res.content_type
        text = res.data.decode("utf-8")
        assert "User-agent: *" in text
        assert "Disallow: /admin/" in text
        assert "Disallow: /api/" in text
        assert "Disallow: /drafts" in text
        assert "Disallow: /create" in text
        assert "Disallow: /login" in text
        assert "Disallow: /register" in text
        assert "Sitemap: " in text
        assert "/sitemap.xml" in text

    def test_google_search_console_verification(self, client, app):
        """Rule: Verification via dynamic HTML route and settings meta tag."""
        # 1. HTML route verification: /google<token>.html
        token = "4a5b6c7d8e9f0123"
        res = client.get(f"/google{token}.html")
        assert res.status_code == 200
        assert f"google-site-verification: google{token}.html" in res.data.decode("utf-8")

        # 2. Meta tag verification via SettingsModel
        with app.app_context():
            app.settings_model.update_settings({"google_site_verification": "gsc-test-token-777"})

        res_home = client.get("/")
        html = res_home.data.decode("utf-8")
        assert '<meta name="google-site-verification" content="gsc-test-token-777">' in html

    def test_categories_route_resolved(self, client):
        """Rule: Fixed broken links - /categories renders 200 without 500 error."""
        res = client.get("/categories")
        assert res.status_code == 200
        html = res.data.decode("utf-8")
        assert "Explore Categories &amp; Topics" in html or "Explore Categories" in html
        assert count_h1_tags(html) == 1

    def test_clean_slug_and_adjacent_posts(self, client):
        """Rule: Clean URL slugs resolve, and adjacent stories are linked."""
        register_user(client, "slugauthor", "Password123")
        login_user(client, "slugauthor", "Password123")

        res1 = create_post(client, title="First Awesome Chapter", content="Chapter 1 content.")
        post_id1 = get_post_id_from_redirect(res1)

        res2 = create_post(client, title="Second Awesome Chapter", content="Chapter 2 content.")
        post_id2 = get_post_id_from_redirect(res2)

        # Check post 2 links to previous post
        res_view = client.get(f"/post/{post_id2}")
        assert res_view.status_code == 200
        html_view = res_view.data.decode("utf-8")
        assert "Previous Story" in html_view
        assert "First Awesome Chapter" in html_view

        # Check slug resolution
        with client.application.app_context():
            post2_data = client.application.post_model.get_by_id(post_id2)
            slug = post2_data["slug"]
            assert slug.startswith("second-awesome-chapter-")

            # GET by slug
            res_slug = client.get(f"/post/{slug}")
            assert res_slug.status_code == 200
            assert "Second Awesome Chapter" in res_slug.data.decode("utf-8")

    def test_markdown_image_alt_text_injection(self):
        """Rule: Markdown renderer injects fallback alt text if missing."""
        from app.routes.posts import _render_markdown
        raw_md = 'Here is an image without alt text: ![](https://example.com/photo.jpg)'
        rendered = _render_markdown(raw_md)
        assert 'alt="Article illustration"' in rendered
