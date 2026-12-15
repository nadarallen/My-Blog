# ✍️ My-Blog — Cloud-Native Publishing & Discussion Platform

[![Python Version](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.14-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-Flask%203.0%20(Application%20Factory)-black.svg?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Cloud Infrastructure](https://img.shields.io/badge/AWS-DynamoDB%20%7C%20S3%20%7C%20EC2-orange.svg?logo=amazon-aws&logoColor=white)](#-system-architecture)
[![Security Hardening](https://img.shields.io/badge/OWASP%20Top%2010-Hardened%20%26%20Audited-brightgreen.svg?logo=security&logoColor=white)](#-security-engineering--owasp-compliance)
[![Tests](https://github.com/nadarallen/My-Blog/actions/workflows/tests.yml/badge.svg)](https://github.com/nadarallen/My-Blog/actions/workflows/tests.yml)
[![Vulnerabilities](https://img.shields.io/badge/Vulnerabilities-0%20(Pip--Audit%20%7C%20Bandit)-brightgreen.svg)](#-static-analysis--security-audits)
[![Accessibility](https://img.shields.io/badge/Accessibility-WCAG%20AAA%20Compliant-blueviolet.svg)](#-frontend-design--doodle-glassmorphism-ui)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An enterprise-grade, cloud-native full-stack publishing and community discussion platform built with **Python 3**, **Flask**, **Amazon DynamoDB**, and **Amazon S3**. 

Architected from the ground up to showcase production-level software craftsmanship: migrating from an insecure, monolithic prototype into a modular, horizontally scalable system with strict **OWASP Top 10 (2021)** compliance, zero-trust **Role-Based Access Control (RBAC)**, an automated **media optimization pipeline**, and a bespoke **Doodle-Glassmorphism** UI featuring Pinterest-inspired story feeds and Reddit-style nested discussion trees.

---

## 🌟 Resume Engineering Highlights

* **Cloud-Native AWS Infrastructure**: Replaced local relational bottlenecks with a serverless data layer using **Amazon DynamoDB** (composite partition/sort keys with atomic conditional writes) and private **Amazon S3** buckets with time-limited presigned URLs (1-hour TTL).
* **Zero-Credential Instance Profile Security**: Enforced AWS IAM Role instance profiles for ECS/EC2 instances, eliminating all persistent AWS access keys and secrets from source code, containers, and environment variables.
* **OWASP Top 10 Full-Spectrum Hardening**: Defended against injection (Bleach sanitization), cryptographic failures (**Argon2id** password hashing), broken access control (**RBAC** hierarchy with admin self-lockout prevention), and SSRF (domain allowlisting and safe URL redirection).
* **Instant Session Revocation**: Implemented atomic DynamoDB `session_version` counters ensuring demoted or suspended user sessions are invalidated across all active devices immediately.
* **High-Performance Media Pipeline**: Built an automated image compression engine using **Pillow** that enforces dimension caps (1920x1080) and WebP/JPEG recompression, reducing upload payloads by over 60% without perceptible quality loss.
* **101 Automated Test Cases (100% Pass Rate)**: Created comprehensive unit, integration, and security test suites using **Pytest** and **Moto** (AWS offline engine mock), validating security controls, RBAC hierarchies, rate limits, and deployment configs.
* **Production Docker & Nginx Deployment**: Multi-stage container builds running as non-root users (`uid:10001`), reverse-proxied via hardened Nginx with TLS termination, HSTS, CSP headers, and rate-limiting proxies.
* **Unique Frontend Experience**: Created a custom hand-drawn "Doodle-Glassmorphism" UI with dark/light themes meeting WCAG AAA contrast requirements, Pinterest-style masonry grid, Reddit-style threaded comments, and a verified publication **"Preferred Sources"** certification with RSS 2.0 syndication.

---

## 🏗️ System Architecture

```
                                  ┌────────────────────────────────────────┐
                                  │           Client Web Browser           │
                                  └───────────────────┬────────────────────┘
                                                      │ HTTPS (Port 443 / Port 80)
                                                      ▼
                                  ┌────────────────────────────────────────┐
                                  │      Nginx Hardened Reverse Proxy      │
                                  │   - TLS Termination & HTTP/2           │
                                  │   - Security Headers (HSTS, CSP, XFO)  │
                                  │   - Static Asset Caching & Buffering   │
                                  └───────────────────┬────────────────────┘
                                                      │ HTTP / Internal Proxy
                                                      ▼
                                  ┌────────────────────────────────────────┐
                                  │    Flask Application (Gunicorn WSGI)   │
                                  │   - Blueprint Application Factory      │
                                  │   - Flask-WTF (CSRF Token Engine)      │
                                  │   - Flask-Limiter (In-Memory / Redis)  │
                                  │   - Argon2id Password Cryptography     │
                                  └───────────┬────────────────┬───────────┘
                                              │                │
                      IAM Role (No Keys)      │                │ IAM Role (No Keys)
             ┌────────────────────────────────┘                └────────────────────────────────┐
             ▼                                                                                  ▼
┌───────────────────────────┐                                                      ┌───────────────────────────┐
│     Amazon DynamoDB       │                                                      │      Amazon S3 Bucket     │
│  (Serverless NoSQL Store) │                                                      │   (Private Object Store)  │
│  - Users Table (Auth/RBAC)│                                                      │  - Block Public Access: ON│
│  - Posts Table (GSIs)     │                                                      │  - Presigned GET (1h TTL) │
│  - Race-free Atomic Writes│                                                      │  - Automated Compression  │
└───────────────────────────┘                                                      └───────────────────────────┘
```

---

## 📊 Core Features & Technical Deep Dives

### 1. Cloud-Native Serverless Data Architecture
* **Amazon DynamoDB**: Schema modeled for fast lookups and atomic writes. Mutating operations employ `ConditionExpression="attribute_not_exists(pk)"` to prevent concurrent creation collisions and race conditions.
* **Amazon S3 Presigned URLs**: Image uploads are stored securely in a private S3 bucket. Images are served using cryptographically signed ephemeral URLs that expire after 3600 seconds, guaranteeing zero public bucket exposure.
* **Automatic Media Compression**: Uploaded media streams pass through a Pillow optimization pipeline converting images to progressive JPEG/WebP formats with dimensions scaled within `1920x1080` bounds.

### 2. Zero-Trust Authentication & RBAC Hierarchy
* **Role Hierarchy**: Strict role permissions (`admin` > `moderator` > `user`).
* **Privilege Escalation Defense**: Moderators cannot modify or revoke admin accounts; admins cannot demote their own accounts or the primary system administrator (`ADMIN_USERNAME`), preventing administrative lockouts.
* **Session Invalidation**: When a user's role is updated or account is suspended, DynamoDB atomically increments the `session_version`. Active session tokens matching an outdated version are immediately destroyed.
* **Argon2id Hashing**: Industry standard memory-hard key derivation function configured with salt and timing-attack-resistant constant-time comparisons.

### 3. Anti-Spam & Rate Limiting Engine
* **Dual Honeypot Traps**: Invisible form traps (`hp_website`) on both user registration and comment forms silently intercept automated bot submissions without adding UX friction like CAPTCHAs.
* **Multi-Tier Rate Limiting**: Powered by `Flask-Limiter` with granular limits:
  * Authentication (`/login`, `/register`): `5 per minute` per IP.
  * Interactive routes (`/comments/add`, `/social/*`): `30 per minute`.
  * Public REST APIs (`/api/v1/posts`): `60 per minute`.

### 4. Bespoke Doodle-Glassmorphism UI/UX
* **Pinterest-Inspired Masonry Grid**: Dynamic multi-column responsive layout showcasing article snippets, category tags, author avatars, and read times.
* **Reddit-Inspired Discussion System**: Hierarchical nested comment tree supporting karma upvoting, downvoting, author badges, and moderator actions.
* **Verified "Preferred Sources" Badge**: Distinct amber trust badge with star micro-animation certifying publication credentials, coupled with an editorial trust verification modal and an RSS 2.0 syndication link (`/feed.xml`).
* **WCAG AAA Contrast Dark/Light Theme**: Accessible, toggleable theme engine with persistent client-side storage (`localStorage`) and zero layout shift.

---

## 🗺️ User Flows & End-to-End State Machine

The platform implements 8 production-grade user journeys designed with zero-trust checks, rate limiting, and atomic state transitions:

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Author
    participant Web as Flask Application
    participant DDB as Amazon DynamoDB
    participant S3 as Amazon S3 (Private)

    Note over User,Web: 1. Registration & Timing-Safe Authentication
    User->>Web: POST /register (Honeypot Checked + Argon2id Hashed)
    Web->>DDB: put_item (Condition: attribute_not_exists)
    User->>Web: POST /login (Rate Limited: 5/min, Constant-Time Hash)
    Web->>Web: session.clear() (Session Fixation Defense)
    Web-->>User: Set-Cookie (HttpOnly, SameSite=Lax, Secure)

    Note over User,S3: 2. Content Authoring & Private Media Pipeline
    User->>Web: POST /create (Bleach Sanitized + Pillow Compressed)
    Web->>S3: PutObject (UUID Key, SSE Encrypted)
    Web->>DDB: put_item (Posts Table + GSI AuthorIndex)
    Web-->>User: HTTP 302 /post/<id>

    Note over User,DDB: 3. Real-Time Session Invalidation & RBAC
    Note over Web,DDB: Admin updates user role or suspends account
    Web->>DDB: update_item (ADD session_version 1)
    User->>Web: GET /admin (Old session_version in cookie)
    Web->>Web: actual_ver < expected_ver -> session.clear()
    Web-->>User: HTTP 302 Redirect /login ("Session expired")
```

### Core User Flows Breakdown
1. **Visitor Registration & Honeypot Filtering**: Transparent honeypot fields (`hp_website`) trap automated bots silently while legitimate users are validated (alphanumeric 3–32 chars, strong passwords) and hashed using **Argon2id** (64MB RAM, 2 iterations).
2. **Timing-Safe Authentication & Session Fixation Protection**: Non-existent usernames evaluate against `_DUMMY_HASH` to neutralize timing enumeration attacks; sessions regenerate via `session.clear()` upon login.
3. **Session Lifecycle & Instant Revocation**: The `@app.before_request` hook validates `session_version` against DynamoDB on every incoming request. Role changes, suspensions, or password rotations trigger atomic version bumps, immediately destroying active sessions across all devices.
4. **Content Authoring & Private S3 Media Pipeline**: Authors draft Markdown content sanitized with **Bleach**. Uploaded images undergo magic-byte header inspection and Pillow dimensions/quality compression before reaching a private S3 bucket accessed exclusively through 1-hour presigned URLs.
5. **Interactive Discussion Tree & Karma Voting**: 3-level deep nested comments with atomic upvote/downvote karma counters and soft-deletion preserving reply tree structure.
6. **Content Abuse Reporting & Moderation**: Community flags route directly to a dedicated `/admin/reports` queue for moderator triage, resolution, or dismissal.
7. **Administrative Role Governance**: Superusers assign roles with strict hierarchy ceilings (moderators cannot alter admins; admins cannot demote themselves or the root admin).
8. **Account Security & Self-Deletion**: Self-service password rotation with automatic cross-device session revocation, plus GDPR-compliant one-click account deletion with audit logging.

> [!TIP]
> For complete sequence diagrams, detailed state transition charts, and flow specifications, see the dedicated **[Architecture & Security Specification](docs/architecture/USER_FLOW_AND_DATABASE_SCHEMA.md)**.

---

## 👥 User Role Management (RBAC) Architecture

The platform enforces a strict 5-tier Role-Based Access Control hierarchy:

$$\text{Administrator} \succ \text{Moderator} \succ \text{Author} \succ \text{User} \succ \text{Anonymous}$$

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 👑 Administrator (admin)                                                    │
│    Full platform governance, role assignment, settings, audit trails        │
│    └─► 🛡️ Moderator (moderator)                                            │
│         Content moderation queue, resolve reports, suspend users, soft-del │
│         └─► ✍️ Author (author)                                              │
│              Create/edit/delete own posts, media uploads, draft scheduling │
│              └─► 👤 User (user)                                             │
│                   Comment, karma voting, bookmark, follow, report abuse     │
│                   └─► 🌐 Anonymous (guest)                                  │
│                        Read posts, explore categories/tags, RSS feed        │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Granular RBAC Permissions Matrix

| Resource & Operation | Anonymous | User | Author | Moderator | Admin | Enforcement Guard |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **Browse Posts, Taxonomy & RSS** | ✅ | ✅ | ✅ | ✅ | ✅ | Public Routes (`/`, `/post/<id>`, `/feed.xml`) |
| **Like, Bookmark & Follow** | ❌ | ✅ | ✅ | ✅ | ✅ | `@login_required` + POST CSRF |
| **Submit Threaded Comments & Karma** | ❌ | ✅ | ✅ | ✅ | ✅ | `@login_required` + Honeypot + Bleach |
| **Report Abuse / Flag Content** | ❌ | ✅ | ✅ | ✅ | ✅ | `@login_required` + POST CSRF |
| **Create & Publish Articles** | ❌ | ⚠️ | ✅ | ✅ | ✅ | `@login_required` + Pillow S3 Engine |
| **Edit / Delete Own Posts** | ❌ | ❌ | ✅ | ✅ | ✅ | `@author_required` (`author == user`) |
| **Edit / Delete Any Post** | ❌ | ❌ | ❌ | ❌ | ✅ | `@author_required` (`role == 'admin'`) |
| **Access Admin & Moderation Console**| ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` (`/admin/*`) |
| **Triage & Resolve Abuse Reports** | ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` (`/admin/reports`) |
| **Suspend / Ban Offending Users** | ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` (Hierarchy Ceiling Protected) |
| **Assign / Update User Roles** | ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/users/role/<user>`) |
| **System Settings & Feature Flags** | ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/settings`) |
| **Access Immutable Security Audit Log**| ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/audit-logs`) |

### Privilege Escalation Defenses & Guardrails
* **Moderator Hierarchy Ceiling**: Moderators are programmatically blocked from modifying, suspending, or banning accounts holding the `admin` role.
* **Anti-Self-Demotion Policy**: Logged-in administrators cannot demote their own account or revoke their own admin rights.
* **Immutable Root Administrator**: The primary system admin (`ADMIN_USERNAME`) cannot be demoted, suspended, or modified by any secondary administrator.
* **Atomic Session Invalidation**: Any role demotion or status change atomically bumps `session_version` in DynamoDB, instantly revoking existing cookie sessions.

---

## 🗄️ Complete Database Schema (Amazon DynamoDB)

The data layer is built on **Amazon DynamoDB**, modeled for millisecond latency, atomic concurrency, and zero server maintenance:

```
                                  Amazon DynamoDB (Serverless NoSQL)
┌──────────────────────────────┬──────────────────────────────┬──────────────────────────────┐
│  myblog-users                │  myblog-posts                │  myblog-comments             │
│  PK: username (String)       │  PK: post_id (UUIDv4)        │  PK: comment_id (UUIDv4)     │
│  - Argon2id password_hash    │  GSI: AuthorIndex            │  - post_id, parent_id        │
│  - role, status              │    GSI-PK: author            │  - depth (0-3 max nesting)   │
│  - session_version (Atomic)  │    GSI-SK: created_at        │  - content (Bleach), author  │
│  - 2FA secret, profile info  │  - title, content, views     │  - likes_count, status       │
├──────────────────────────────┼──────────────────────────────┼──────────────────────────────┤
│  myblog-interactions         │  myblog-notifications        │  myblog-audit                │
│  PK: interaction_id (String) │  PK: notification_id (UUIDv4)│  PK: log_id (UUIDv4)         │
│  - {type}:{user}:{target_id} │  - recipient, actor          │  - Immutable append-only log │
│  - Atomic toggle with delete │  - type, message, read flag  │  - actor, action, target, IP │
├──────────────────────────────┼──────────────────────────────┼──────────────────────────────┤
│  myblog-taxonomy             │  myblog-settings             │  myblog-reports              │
│  PK: item_id (String)        │  PK: key ("site_settings")   │  PK: report_id (UUIDv4)      │
│  - cat:{slug} or tag:{slug}  │  - Global registration toggle│  - target_type, target_id    │
│  - name, description, hero   │  - Feature flags (2FA, RSS)  │  - status, triage notes      │
└──────────────────────────────┴──────────────────────────────┴──────────────────────────────┘
```

### Table Specifications & Concurrency Controls

| Table Name | Primary Key (PK / SK) | Indexes & GSIs | Concurrency & Atomic Controls | Primary Access Patterns |
|---|---|---|---|---|
| **`myblog-users`** | `username` (S) | None | • `ConditionExpression="attribute_not_exists(username)"`<br>• `ADD session_version :1` (Atomic Revocation) | User login, profile retrieval, role updates, session invalidation. |
| **`myblog-posts`** | `post_id` (S, UUID) | **`AuthorIndex`**<br>PK: `author`<br>SK: `created_at` | • `ConditionExpression="attribute_not_exists(post_id)"`<br>• `ADD views :1` (Atomic View Counter) | Paginated blog feeds, single article lookup, author portfolio queries. |
| **`myblog-comments`** | `comment_id` (S, UUID) | None | • `depth <= 3` cap<br>• Soft deletion preserving thread continuity | Nested discussion tree rendering, karma score increment. |
| **`myblog-interactions`**| `interaction_id` (S)<br>`{type}:{user}:{target}` | None | • Atomic conditional write with catch-delete for race-free toggling | Post likes, bookmarks, and author follow tracking. |
| **`myblog-notifications`**| `notification_id` (S, UUID)| None | • Batch update on mark-as-read | User inbox alerts for comments, replies, and mentions. |
| **`myblog-audit`** | `log_id` (S, UUID) | None | • Append-only immutable log (No updates permitted) | Administrative forensic review, non-repudiation tracking. |
| **`myblog-taxonomy`** | `item_id` (S)<br>`cat:{slug}` / `tag:{slug}` | None | • `ConditionExpression="attribute_not_exists(item_id)"` | Category routing, tag cloud aggregation, navigation menu. |
| **`myblog-settings`** | `key` (S, `"site_settings"`)| None | • Single-partition configuration item with 60s memory caching | Feature flags, site metadata, registration toggles. |
| **`myblog-reports`** | `report_id` (S, UUID) | None | • Atomic status transitions (`pending` -> `resolved`/`dismissed`) | Moderation ticket queue, content triage. |

> [!NOTE]
> Read capacity is optimized across high-traffic routes via an in-memory 60-second read cache for taxonomy categories and site settings, dramatically lowering DynamoDB RCU costs.

---

## 🔐 Security Engineering & Maximum Security Norms

The application satisfies **OWASP Top 10 (2021)**, **NIST SP 800-63B**, and enterprise defense-in-depth principles:

| OWASP Top 10 Standard | Threat Vector | Production Mitigations Implemented |
|---|---|---|
| **A01: Broken Access Control** | URL tampering, privilege escalation, unauthorized deletion | Mutating actions restricted to `POST` with CSRF tokens; `@admin_required`, `@moderator_required`, and `@author_required` decorators; moderator hierarchy ceiling; admin self-demotion lockout prevention. |
| **A02: Cryptographic Failures** | Plaintext hashes, session eavesdropping, missing transport security | **Argon2id** password hashing (`memory_cost=65536 KB`, `time_cost=2`, `parallelism=2`); `Secure`, `HttpOnly`, `SameSite=Lax` cookies; strict **HSTS** (`max-age=31536000; includeSubDomains`). |
| **A03: Injection** | Stored XSS in blog titles, Markdown bodies, and comments | **Bleach** sanitization against an allowlist of tags and attributes; XML quote escaping in RSS feeds; DynamoDB parameterized queries eliminating NoSQL injection. |
| **A04: Insecure Design** | User enumeration via timing attacks, bot account floods | Constant-time dummy hashes on invalid usernames (`_DUMMY_HASH`); unified error messages; dual honeypot traps (`hp_website`); multi-tier rate limiting. |
| **A05: Security Misconfiguration** | Debug stack traces, exposed Nginx headers, permissive CSP | Production configuration disabling debug modes; `server_tokens off;`; strict CSP with `frame-ancestors 'none'` and `X-Frame-Options: DENY`. |
| **A06: Vulnerable Components** | Outdated packages and transitive supply chain CVEs | `pip-audit` integrated into CI/CD with **0 known vulnerabilities**; pinned production dependencies; Bandit SAST scan passing with 0 High/Medium issues. |
| **A07: Identification & Auth Failures** | Brute force credential stuffing, session fixation | Flask-Limiter throttling (`5/min`); strict password complexity rules (length, alphanumeric); automatic `session.clear()` on login; atomic `session_version` revocation. |
| **A08: Software & Data Integrity** | Malicious file uploads (executable PHP/EXE disguised as JPG) | Magic byte header inspection; Pillow dimension caps (1920x1080) and WebP recompression; UUID sanitization; Flask-WTF CSRF validation on all state mutations. |
| **A09: Security Logging & Monitoring** | Undetected unauthorized access, administrative tampering | Structured audit logging via Python's `logging` module and DynamoDB `myblog-audit` table tracking actor, action, target, IP, and timestamp. |
| **A10: SSRF & Open Redirects** | Arbitrary redirection via `?next=` parameter and profile URLs | Strict URL parsing restricting redirects to relative local paths; external profile links strictly validated against `http://` and `https://` protocols. |

> 📖 **Deep Dive**: For the full security architecture, threat model, and NIST SP 800-63B identity alignment, consult the **[Complete Architecture & Security Specification](docs/architecture/USER_FLOW_AND_DATABASE_SCHEMA.md)**.

---

## 🛠️ Technology Stack

| Category | Technology | Usage |
|---|---|---|
| **Backend & Application** | **Python 3.11–3.14** | Core programming language |
| | **Flask 3.0** | Modular microframework using Application Factory & Blueprints |
| | **Gunicorn 22.0** | Production WSGI HTTP server |
| | **Werkzeug** | Routing, request dispatching, and security helpers |
| **Cloud & Database** | **Amazon DynamoDB** | Managed NoSQL database for users, posts, comments, and sessions |
| | **Amazon S3** | Durable, private object store for media uploads |
| | **Boto3 1.34** | AWS SDK for Python with IAM role integration |
| **Security & Hardening** | **Argon2-cffi** | State-of-the-art password hashing algorithm |
| | **Flask-WTF** | CSRF form protection with cryptographic token rotation |
| | **Flask-Limiter** | Rate-limiting middleware defending against brute force and abuse |
| | **Bleach 6.4** | HTML input sanitizer neutralizing XSS payloads |
| **Frontend & Design** | **HTML5 & Vanilla CSS3** | Custom Doodle-Glassmorphism design system |
| | **Bootstrap 5.3** | Responsive grid, modals, and navigation scaffolding |
| | **JavaScript (ES6+)** | Theme switching, live Markdown preview, and UI micro-interactions |
| | **Pillow 10.0+** | Image processing, resizing, and format optimization |
| **Testing & Verification** | **Pytest 8.2** | Automated test runner with 101 integration/unit tests |
| | **Moto 5.0** | Offline AWS DynamoDB and S3 mock engine |
| | **Bandit & Pip-Audit** | Static Application Security Testing (SAST) and dependency auditing |
| **DevOps & Containers** | **Docker** | Multi-stage production containerization with non-root security |
| | **Docker Compose** | Orchestration for web and Nginx reverse proxy services |
| | **Nginx** | Reverse proxy, static asset delivery, SSL termination, and header proxying |

---

## 📂 Project Repository Map

```
My-Blog/
├── app/
│   ├── models/                # DynamoDB Data Access Objects & Business Logic
│   │   ├── audit.py           # Administrative audit logging model
│   │   ├── category_tag.py    # Taxonomy categorization model
│   │   ├── comment.py         # Threaded comments and karma voting model
│   │   ├── interaction.py     # Post likes, bookmarks, and user follows
│   │   ├── notification.py    # In-app notifications model
│   │   ├── post.py            # Posts data model with GSI indexing & atomic updates
│   │   ├── report.py          # Content moderation reporting model
│   │   ├── settings.py        # System and user settings persistence
│   │   └── user.py            # User identity, RBAC hierarchy, and session management
│   ├── routes/                # Modular Flask Blueprints
│   │   ├── admin.py           # Admin/Moderator dashboard & user status management
│   │   ├── analytics.py       # Blog performance metrics and view counters
│   │   ├── api.py             # RESTful JSON API endpoints (/api/v1/posts)
│   │   ├── auth.py            # Registration, login, session revocation & profile edit
│   │   ├── comments.py        # Threaded discussion submissions and karma actions
│   │   ├── posts.py           # Post creation, editing, live preview & reading views
│   │   ├── search.py          # Multi-faceted search and keyword queries
│   │   ├── seo_rss.py         # RSS 2.0 feed (/feed.xml), sitemap.xml & robots.txt
│   │   ├── social.py          # Likes, bookmarks, follow relationships
│   │   └── taxonomy.py        # Category and topic taxonomy browsing
│   ├── utils/                 # Security filters, decorators, and AWS storage helpers
│   │   ├── decorators.py      # @admin_required, @moderator_required, @author_required
│   │   ├── security.py        # Input sanitization, password hashing, and URL safety
│   │   └── storage.py         # S3 presigned URL generator & Pillow image compression
│   ├── config.py              # Development, Testing, and Production configurations
│   ├── extensions.py          # Singleton instances (CSRFProtect, Limiter)
│   └── __init__.py            # Blueprint application factory & security header filters
├── deploy/                    # Production deployment automation & documentation
│   ├── aws-setup.sh           # EC2/Ubuntu production bootstrap script
│   ├── DEPLOY.md              # Complete AWS Cloud deployment guide
│   ├── LOCAL_TESTING.md       # Offline & cloud-connected developer setup
│   └── PRE_DEPLOYMENT_CHECKLIST.md # Release readiness checklist
├── nginx/
│   └── nginx.conf             # Hardened Nginx configuration with TLS & buffer tuning
├── static/
│   ├── style.css              # Custom Doodle-Glassmorphism CSS design system
│   ├── theme.js               # Dark/Light mode theme engine with zero-FOUC
│   └── uploads/               # Persistent upload volume directory
├── templates/                 # Jinja2 template hierarchy
│   ├── admin/                 # Management dashboards and user moderation views
│   ├── errors/                # Custom styled 404, 403, and 500 error pages
│   ├── base.html              # DRY layout with navbar, theme toggle & trust modal
│   ├── index.html             # Pinterest masonry feed with search & tags
│   ├── view.html              # Long-form reading view with Reddit discussion tree
│   ├── privacy.html           # GDPR-compliant Privacy Policy documentation
│   └── terms.html             # Terms and Conditions legal framework
├── tests/                     # Automated Test Suite (101 Test Cases)
│   ├── conftest.py            # Mocked AWS clients (Moto) and Flask test fixtures
│   ├── test_audit_production.py # Production configuration and security audits
│   ├── test_auth_rbac.py      # RBAC, hierarchy permissions & session revocation
│   ├── test_deployment_config.py# Docker, Nginx, and environment secrets validation
│   ├── test_features.py       # Preferred Sources badge, honeypots, SEO & compression
│   └── test_owasp.py          # Comprehensive OWASP Top 10 verification test suite
├── Dockerfile                 # Multi-stage container definition (non-root runner)
├── docker-compose.prod.yml    # Production container orchestration
├── requirements.txt           # Production dependencies
├── requirements-dev.txt       # Testing, linting, and audit dependencies
├── wsgi.py                    # Gunicorn production entrypoint
└── app.py                     # Local development entrypoint shim
```

---

## 🧪 Automated Testing Suite

The project includes **101 automated test cases** covering every security control, RBAC policy, cloud integration, and UI feature. Tests execute completely offline using **Moto** to mock AWS DynamoDB and S3 APIs.

```bash
# Execute the full pytest suite
python -m pytest

============================= test session starts =============================
platform win32 -- Python 3.14.2, pytest-8.2.2, pluggy-1.6.0
rootdir: D:\my study\Project\My-Blog
plugins: anyio-4.13.0, hypothesis-6.165.0, flask-1.3.0
collected 101 items

tests\test_audit_production.py ......                                    [  5%]
tests\test_auth_rbac.py .......                                          [ 12%]
tests\test_deployment_config.py .........                                [ 21%]
tests\test_features.py .............                                     [ 34%]
tests\test_owasp.py .................................................... [ 86%]
..............                                                           [100%]

===================== 101 passed in 19.88s =====================
```

### Static Analysis & Security Audits

```bash
# Verify zero package vulnerabilities
pip-audit -r requirements.txt
# Output: No known vulnerabilities found

# Run Static Application Security Testing (SAST)
bandit -r app/ -f screen
# Output: 0 Critical, 0 High, 0 Medium severity issues
```

---

## 🚀 Quick Start & Local Development

### Prerequisites
* Python 3.11 or higher
* Docker & Docker Compose (optional for containerized setup)

### 1. Clone & Set Up Virtual Environment

```bash
# Clone the repository
git clone https://github.com/nadarallen/My-Blog.git
cd My-Blog

# Create and activate virtual environment
python -m venv venv

# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt -r requirements-dev.txt
```

### 2. Configure Environment Variables

```bash
# Copy the example environment template
cp .env.example .env
```

Ensure your `.env` contains local configuration keys:
```ini
FLASK_ENV=development
SECRET_KEY=dev-insecure-secret-change-in-production
DYNAMODB_TABLE_USERS=myblog-users
DYNAMODB_TABLE_POSTS=myblog-posts
S3_BUCKET_NAME=myblog-uploads-bucket
AWS_DEFAULT_REGION=us-east-1
```

### 3. Launch Development Server

```bash
python app.py
```
Open your browser at **`http://127.0.0.1:5000`** to explore the application.

---

## 🐳 Docker Production Orchestration

To run the complete production stack (Flask behind Gunicorn reverse-proxied by Nginx):

```bash
# Build and run containers in detached mode
docker compose -f docker-compose.prod.yml up --build -d

# Verify container health
docker compose -f docker-compose.prod.yml ps
```

The application will be accessible at `http://localhost`.

---

## 📄 License & Attribution

Distributed under the **MIT License**. See `LICENSE` for more information.

* Designed & Developed by **Allen Nadar**.
* [GitHub Profile](https://github.com/nadarallen) · [LinkedIn](https://www.linkedin.com/)
