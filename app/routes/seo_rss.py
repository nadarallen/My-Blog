import html

from flask import Blueprint, current_app, Response, render_template, url_for

seo_bp = Blueprint("seo", __name__)


def _safe_xml(val) -> str:
    if not val:
        return ""
    return html.escape(html.unescape(str(val)), quote=True)


@seo_bp.route("/sitemap.xml")
def sitemap():
    posts, _ = current_app.post_model.get_all_paginated(page=1, per_page=500, status="published", visibility="public")
    categories = current_app.taxonomy_model.list_categories()
    
    # Collect unique tags and authors from published posts
    tags_seen = set()
    authors_seen = set()
    for post in posts:
        for tag in post.get("tags", []):
            if tag and tag.strip():
                tags_seen.add(tag.strip().lower())
        if post.get("author"):
            authors_seen.add(post["author"])
    
    xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    
    # High-priority core landing pages
    xml.append(f"  <url><loc>{url_for('posts.index', _external=True)}</loc><changefreq>daily</changefreq><priority>1.0</priority></url>")
    xml.append(f"  <url><loc>{url_for('taxonomy.list_categories', _external=True)}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>")
    xml.append(f"  <url><loc>{url_for('search.search', _external=True)}</loc><changefreq>weekly</changefreq><priority>0.6</priority></url>")
    xml.append(f"  <url><loc>{url_for('api.api_docs', _external=True)}</loc><changefreq>monthly</changefreq><priority>0.4</priority></url>")
    xml.append(f"  <url><loc>{url_for('seo.privacy_policy', _external=True)}</loc><changefreq>monthly</changefreq><priority>0.3</priority></url>")
    xml.append(f"  <url><loc>{url_for('seo.terms_of_service', _external=True)}</loc><changefreq>monthly</changefreq><priority>0.3</priority></url>")
    
    # Category landing hubs
    for cat in categories:
        slug = cat.get("slug")
        if slug:
            xml.append(f"  <url><loc>{url_for('taxonomy.category_view', slug=slug, _external=True)}</loc><changefreq>weekly</changefreq><priority>0.7</priority></url>")
        
    # Tag index pages
    for tag in sorted(tags_seen):
        xml.append(f"  <url><loc>{url_for('taxonomy.tag_view', slug=tag, _external=True)}</loc><changefreq>weekly</changefreq><priority>0.6</priority></url>")

    # Public author profile pages
    for author in sorted(authors_seen):
        xml.append(f"  <url><loc>{url_for('auth.author_profile', username=author, _external=True)}</loc><changefreq>monthly</changefreq><priority>0.5</priority></url>")

    # Published blog posts with canonical URLs
    for post in posts:
        post_slug = post.get("slug") or post.get("post_id")
        loc = url_for('posts.view_post', post_id=post_slug, _external=True)
        raw_date = post.get("updated_at") or post.get("created_at") or ""
        lastmod = raw_date[:10] if len(raw_date) >= 10 else ""
        lastmod_tag = f"<lastmod>{lastmod}</lastmod>" if lastmod else ""
        xml.append(f"  <url><loc>{loc}</loc>{lastmod_tag}<changefreq>weekly</changefreq><priority>0.8</priority></url>")
        
    xml.append("</urlset>")
    return Response("\n".join(xml), mimetype="application/xml")


@seo_bp.route("/robots.txt")
def robots():
    content = f"""User-agent: *
Allow: /
Disallow: /admin/
Disallow: /api/
Disallow: /drafts
Disallow: /create
Disallow: /edit/
Disallow: /delete/
Disallow: /login
Disallow: /register
Disallow: /notifications
Disallow: /bookmarks
Disallow: /account/

Sitemap: {url_for('seo.sitemap', _external=True)}
"""
    return Response(content, mimetype="text/plain")


@seo_bp.route("/google<token>.html")
def google_search_console_verify(token: str):
    """Google Search Console HTML file verification endpoint."""
    return Response(f"google-site-verification: google{token}.html\n", mimetype="text/plain")



@seo_bp.route("/privacy")
def privacy_policy():
    return render_template("privacy.html")


@seo_bp.route("/terms")
def terms_of_service():
    return render_template("terms.html")


@seo_bp.route("/favicon.ico")
def favicon():
    return current_app.send_static_file("favicon.ico")


@seo_bp.route("/feed.xml")
def rss_feed():
    posts, _ = current_app.post_model.get_all_paginated(page=1, per_page=20, status="published")
    settings = current_app.settings_model.get_settings()
    
    site_title = _safe_xml(settings.get("site_name", "My-Blog"))
    site_desc = _safe_xml(settings.get("site_description", "Blog Feed"))

    xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    xml.append('<rss version="2.0">')
    xml.append('  <channel>')
    xml.append(f'    <title>{site_title}</title>')
    xml.append(f'    <link>{url_for("posts.index", _external=True)}</link>')
    xml.append(f'    <description>{site_desc}</description>')
    xml.append('    <language>en-us</language>')
    
    for post in posts:
        title = _safe_xml(post.get("title", ""))
        excerpt = _safe_xml(post.get("excerpt", ""))
        author = _safe_xml(post.get("author", ""))
        created_at = _safe_xml(post.get("created_at", ""))
        guid = _safe_xml(post.get("post_id", ""))
        link = url_for("posts.view_post", post_id=post["post_id"], _external=True)

        xml.append('    <item>')
        xml.append(f'      <title>{title}</title>')
        xml.append(f'      <link>{link}</link>')
        xml.append(f'      <description>{excerpt}</description>')
        xml.append(f'      <author>{author}</author>')
        xml.append(f'      <pubDate>{created_at}</pubDate>')
        xml.append(f'      <guid>{guid}</guid>')
        xml.append('    </item>')
        
    xml.append('  </channel>')
    xml.append('</rss>')
    return Response("\n".join(xml), mimetype="application/xml")
