"""
Posts Blueprint — /, /post/<id>, /create, /edit/<id>, /delete/<id>

Security measures applied:
  - CSRF token required on all state-changing operations (POST/delete)
  - Delete is POST-only — cannot be triggered via GET (image tag attack)
  - Edit/Delete guarded by @author_required (checks author == user OR admin)
  - File uploads validated: extension + magic bytes (content sniffing)
  - Content sanitized with bleach before storage (XSS prevention)
  - Markdown rendered server-side then sanitized before sending to client
  - S3 images served via presigned URLs (private bucket — no direct access)
  - Title length capped at 200 chars
"""
import re
from flask import jsonify
import markdown2
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from ..extensions import limiter
from ..utils.decorators import author_required, login_required
from ..utils.security import (
    allowed_extension,
    is_valid_image,
    sanitize_rendered_markdown,
    sanitize_text,
)
from ..utils.storage import delete_image, get_presigned_url, upload_image

posts_bp = Blueprint("posts", __name__)


def _add_image_urls(posts: list) -> list:
    """Attach presigned S3 URLs to a list of post dicts in-place."""
    for post in posts:
        key = post.get("image_key")
        post["image_url"] = get_presigned_url(key) if key else None
    return posts


def _render_markdown(content: str) -> str:
    """Convert Markdown to sanitized HTML with guaranteed image alt attributes."""
    raw_html = markdown2.markdown(
        content,
        extras=["fenced-code-blocks", "tables", "strike", "break-on-newline", "header-ids"],
    )
    sanitized = sanitize_rendered_markdown(raw_html)
    # Guarantee alt attribute presence on any embedded image tags for SEO & accessibility
    sanitized = re.sub(r'<img(?![^>]*\balt=)([^>]*)>', r'<img alt="Article illustration"\1>', sanitized)
    sanitized = re.sub(r'<img([^>]*)\balt=["\']\s*["\']([^>]*)>', r'<img\1 alt="Article illustration"\2>', sanitized)
    return sanitized


def _handle_image_upload():
    """
    Validate and upload an image from the current request.
    Returns (image_key, error_message). One of them will be None.
    """
    file = request.files.get("image")
    if not file or not file.filename:
        return None, None  # No file provided — acceptable

    allowed = current_app.config["ALLOWED_EXTENSIONS"]

    if not allowed_extension(file.filename, allowed):
        return None, "Invalid file type. Allowed: PNG, JPG, GIF, WebP."

    if not is_valid_image(file.stream):
        return None, "File content is not a valid image (magic byte check failed)."

    key = upload_image(file, allowed)
    if not key:
        return None, "Image upload failed. Please try again."

    return key, None


# ──────────────────────────────────────────────────────────────────
# Index — post grid with pagination and search
# ──────────────────────────────────────────────────────────────────

@posts_bp.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    # Clamp page to reasonable bounds
    page = max(1, min(page, 9999))
    search = request.args.get("q", "").strip()

    per_page = current_app.config["POSTS_PER_PAGE"]
    posts, total = current_app.post_model.get_all_paginated(page, per_page, search)
    _add_image_urls(posts)

    total_pages = max(1, -(-total // per_page))  # Ceiling division

    return render_template(
        "index.html",
        posts=posts,
        page=page,
        total_pages=total_pages,
        search=search,
        total=total,
    )


# ──────────────────────────────────────────────────────────────────
# View post
# ──────────────────────────────────────────────────────────────────

@posts_bp.route("/post/<post_id>")
def view_post(post_id: str):
    # Resolve post by slug or UUID
    post = current_app.post_model.get_by_slug(post_id)
    if not post:
        post = current_app.post_model.get_by_id_no_increment(post_id)

    if not post:
        abort(404)

    real_id = post["post_id"]
    viewed = session.get("viewed_posts", [])
    if real_id not in viewed:
        current_app.post_model.get_by_id(real_id)
        viewed.append(real_id)
        session["viewed_posts"] = viewed[-50:]  # Keep last 50 viewed posts

    post["image_url"] = get_presigned_url(post.get("image_key")) if post.get("image_key") else None
    post["content_html"] = _render_markdown(post.get("content", ""))

    # Fetch comments
    comments = current_app.comment_model.get_by_post(real_id, sort_by="newest")

    # Fetch interaction states if logged in
    has_liked = False
    has_bookmarked = False
    if "username" in session:
        has_liked = current_app.interaction_model.has_liked(session["username"], real_id)
        has_bookmarked = current_app.interaction_model.has_bookmarked(session["username"], real_id)

    # Fetch related posts by category
    related_posts = []
    if post.get("category_slug"):
        rel, _ = current_app.post_model.get_all_paginated(
            page=1, per_page=4, category=post["category_slug"], status="published"
        )
        related_posts = [p for p in rel if p["post_id"] != real_id][:3]

    # Fetch adjacent posts for internal linking
    prev_post, next_post = current_app.post_model.get_prev_next(real_id)

    return render_template(
        "view.html",
        post=post,
        comments=comments,
        has_liked=has_liked,
        has_bookmarked=has_bookmarked,
        related_posts=related_posts,
        prev_post=prev_post,
        next_post=next_post,
    )


@posts_bp.route("/preview", methods=["POST"])
@limiter.limit("30 per minute")
def preview_markdown():
    content = request.form.get("content", "")
    if len(content) > 50000:
        return jsonify({"error": "Content exceeds 50,000 character limit."}), 400
    rendered = _render_markdown(content)
    return jsonify({"html": rendered})


@posts_bp.route("/drafts")
@login_required
def user_drafts():
    username = session["username"]
    drafts = current_app.post_model.get_user_drafts(username)
    return render_template("drafts.html", drafts=drafts)


@posts_bp.route("/create", methods=["GET", "POST"])
@login_required
def create():
    categories = current_app.taxonomy_model.list_categories()
    if request.method == "POST":
        title = sanitize_text(request.form.get("title", ""))
        subtitle = sanitize_text(request.form.get("subtitle", ""))
        content = request.form.get("content", "").strip()
        category_slug = request.form.get("category_slug", "general").strip()
        tags_raw = request.form.get("tags", "").split(",")
        status = request.form.get("status", "published").strip()
        visibility = request.form.get("visibility", "public").strip()
        scheduled_at = request.form.get("scheduled_at", "").strip()
        seo_title = sanitize_text(request.form.get("seo_title", ""))
        seo_description = sanitize_text(request.form.get("seo_description", ""))

        if not title:
            flash("Title is required.", "danger")
            return render_template("create.html", title=title, content=content, categories=categories), 400
        if len(title) > 200:
            flash("Title must be 200 characters or less.", "danger")
            return render_template("create.html", title=title, content=content, categories=categories), 400
        if not content:
            flash("Content is required.", "danger")
            return render_template("create.html", title=title, content=content, categories=categories), 400
        if len(content) > 50000:
            flash("Content must be 50,000 characters or less.", "danger")
            return render_template("create.html", title=title, content=content, categories=categories), 400

        image_key, upload_error = _handle_image_upload()
        if upload_error:
            flash(upload_error, "danger")
            return render_template("create.html", title=title, content=content, categories=categories), 400

        # Save tag entries
        for t in tags_raw:
            if t.strip():
                current_app.taxonomy_model.create_tag(t.strip())

        post_id = current_app.post_model.create(
            title=title,
            subtitle=subtitle,
            content=content,
            author=session["username"],
            image_key=image_key,
            category_slug=category_slug,
            tags=tags_raw,
            status=status,
            visibility=visibility,
            scheduled_at=scheduled_at,
            seo_title=seo_title,
            seo_description=seo_description,
        )
        current_app.logger.info("Post created [id=%s] by '%s'", post_id, session["username"])
        flash("Post saved successfully!" if status == "draft" else "Post published!", "success")
        return redirect(url_for("posts.view_post", post_id=post_id))

    return render_template("create.html", categories=categories)


@posts_bp.route("/edit/<post_id>", methods=["GET", "POST"])
@author_required
def edit_post(post_id: str, post: dict):
    categories = current_app.taxonomy_model.list_categories()
    if request.method == "POST":
        title = sanitize_text(request.form.get("title", ""))
        subtitle = sanitize_text(request.form.get("subtitle", ""))
        content = request.form.get("content", "").strip()
        category_slug = request.form.get("category_slug", "general").strip()
        tags_raw = request.form.get("tags", "").split(",")
        status = request.form.get("status", "published").strip()
        visibility = request.form.get("visibility", "public").strip()

        if not title or not content:
            flash("Title and content are required.", "danger")
            return render_template("edit.html", post=post, categories=categories), 400

        if len(title) > 200:
            flash("Title must be 200 characters or less.", "danger")
            return render_template("edit.html", post=post, categories=categories), 400

        if len(content) > 50000:
            flash("Content must be 50,000 characters or less.", "danger")
            return render_template("edit.html", post=post, categories=categories), 400

        image_key = post.get("image_key")
        new_key, upload_error = _handle_image_upload()
        if upload_error:
            flash(upload_error, "danger")
            return render_template("edit.html", post=post, categories=categories), 400
        if new_key:
            if image_key:
                delete_image(image_key)
            image_key = new_key

        seo_title = sanitize_text(request.form.get("seo_title", ""))
        seo_description = sanitize_text(request.form.get("seo_description", ""))

        current_app.post_model.update(
            post_id=post_id,
            title=title,
            subtitle=subtitle,
            content=content,
            image_key=image_key,
            category_slug=category_slug,
            tags=tags_raw,
            status=status,
            visibility=visibility,
            seo_title=seo_title,
            seo_description=seo_description,
        )
        flash("Post updated successfully.", "success")
        return redirect(url_for("posts.view_post", post_id=post_id))

    post["image_url"] = get_presigned_url(post.get("image_key")) if post.get("image_key") else None
    return render_template("edit.html", post=post, categories=categories)


@posts_bp.route("/delete/<post_id>", methods=["POST"])
@author_required
def delete_post(post_id: str, post: dict):
    image_key = post.get("image_key")
    if image_key:
        delete_image(image_key)

    current_app.post_model.delete(post_id)
    flash("Post deleted.", "info")
    return redirect(url_for("posts.index"))

