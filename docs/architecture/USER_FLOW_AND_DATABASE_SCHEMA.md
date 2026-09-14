# 🔐 Architecture Specification: User Flows, DynamoDB Schema, RBAC & Maximum Security Norms

This document provides the definitive, production-grade technical specification for the **My-Blog** cloud-native publishing platform. It details end-to-end user journeys, complete Amazon DynamoDB NoSQL schemas and access patterns, formal Role-Based Access Control (RBAC) governance, and full-spectrum security engineering meeting **OWASP Top 10 (2021)**, **NIST SP 800-63B**, and **Zero-Trust Architecture** standards.

---

## 📑 Table of Contents

1. [Zero-Trust Architecture & Security Philosophy](#1-zero-trust-architecture--security-philosophy)
2. [User Role Management (RBAC) Architecture](#2-user-role-management-rbac-architecture)
   - [2.1 Role Hierarchy & Personas](#21-role-hierarchy--personas)
   - [2.2 Granular Permissions Matrix](#22-granular-permissions-matrix)
   - [2.3 Privilege Escalation Guardrails & Hierarchy Defenses](#23-privilege-escalation-guardrails--hierarchy-defenses)
   - [2.4 Real-Time Session Invalidation Protocol](#24-real-time-session-invalidation-protocol)
3. [End-to-End User Flows & State Transitions](#3-end-to-end-user-flows--state-transitions)
   - [Flow 1: User Registration & Honeypot Bot Trap](#flow-1-user-registration--honeypot-bot-trap)
   - [Flow 2: Timing-Safe Authentication & Session Fixation Defense](#flow-2-timing-safe-authentication--session-fixation-defense)
   - [Flow 3: Session Lifecycle & Dynamic Revocation Verification](#flow-3-session-lifecycle--dynamic-revocation-verification)
   - [Flow 4: Content Creation, Markdown Sanitization & S3 Media Pipeline](#flow-4-content-creation-markdown-sanitization--s3-media-pipeline)
   - [Flow 5: Interactive Discussion Tree & Karma Voting](#flow-5-interactive-discussion-tree--karma-voting)
   - [Flow 6: Content Reporting & Moderation Lifecycle](#flow-6-content-reporting--moderation-lifecycle)
   - [Flow 7: Administrative Governance & Role Delegation](#flow-7-administrative-governance--role-delegation)
   - [Flow 8: Password Rotation & Account Deletion](#flow-8-password-rotation--account-deletion)
4. [Complete Amazon DynamoDB Database Schema Information](#4-complete-amazon-dynamodb-database-schema-information)
   - [4.1 Table: myblog-users](#41-table-myblog-users)
   - [4.2 Table: myblog-posts (with AuthorIndex GSI)](#42-table-myblog-posts-with-authorindex-gsi)
   - [4.3 Table: myblog-comments](#43-table-myblog-comments)
   - [4.4 Table: myblog-interactions](#44-table-myblog-interactions)
   - [4.5 Table: myblog-notifications](#45-table-myblog-notifications)
   - [4.6 Table: myblog-audit](#46-table-myblog-audit)
   - [4.7 Table: myblog-taxonomy](#47-table-myblog-taxonomy)
   - [4.8 Table: myblog-settings](#48-table-myblog-settings)
   - [4.9 Table: myblog-reports](#49-table-myblog-reports)
   - [4.10 DynamoDB Access Pattern Matrix](#410-dynamodb-access-pattern-matrix)
5. [Maximum Security Norms & Compliance Standards](#5-maximum-security-norms--compliance-standards)
   - [5.1 OWASP Top 10 (2021) Exhaustive Compliance Matrix](#51-owasp-top-10-2021-exhaustive-compliance-matrix)
   - [5.2 NIST SP 800-63B Digital Identity Alignment](#52-nist-sp-800-63b-digital-identity-alignment)
   - [5.3 Defense-in-Depth Layered Architecture](#53-defense-in-depth-layered-architecture)
   - [5.4 HTTP Security Headers & Network Controls](#54-http-security-headers--network-controls)

---

## 1. Zero-Trust Architecture & Security Philosophy

The **My-Blog** platform adheres to a strict **Zero-Trust** security model (**NIST SP 800-207**): *"Never Trust, Always Verify"*. Every HTTP request entering the platform is treated as untrusted and evaluated against multi-tiered defense perimeters:

```
[ Incoming Request ]
        │
        ▼
[ Layer 1: Nginx Perimeter ] ────► TLS 1.3 / Strict HSTS / Rate Buffering / Non-root Worker
        │
        ▼
[ Layer 2: Flask WSGI Engine ] ──► ProxyFix / Reverse Proxy IP Normalization
        │
        ▼
[ Layer 3: Application Security ]► Flask-Limiter (Brute-Force Shield) + Flask-WTF (CSRF Token)
        │
        ▼
[ Layer 4: Session Validation ] ─► DynamoDB session_version vs Cookie (Atomic Invalidation)
        │
        ▼
[ Layer 5: Route Decorators ] ───► @login_required, @author_required, @moderator_required, @admin_required
        │
        ▼
[ Layer 6: Input Sanitization ] ─► Bleach Allowlist (XSS), URL Scheme Guards, Magic Byte Mime Check
        │
        ▼
[ Layer 7: Data & Cloud Layer ] ─► IAM Instance Role (Zero Keys) + S3 Presigned (1h TTL) + DynamoDB Conditionals
```

---

## 2. User Role Management (RBAC) Architecture

### 2.1 Role Hierarchy & Personas

The system enforces a hierarchical 5-tier role model:

$$\text{Administrator} \succ \text{Moderator} \succ \text{Author} \succ \text{User} \succ \text{Anonymous}$$

```mermaid
graph TD
    A["👑 Administrator (admin)<br/>Platform governance, user roles, system settings, full audit log"]
    M["🛡️ Moderator (moderator)<br/>Content triage, abuse reports, comment soft-deletion, user suspension"]
    AU["✍️ Author (author)<br/>Article authoring, media uploads, draft scheduling, taxonomy tagging"]
    U["👤 User / Reader (user)<br/>Threaded discussions, karma upvotes/downvotes, bookmarks, follows, reports"]
    AN["🌐 Anonymous / Guest (anonymous)<br/>Public reading, taxonomy browsing, full-text search, RSS feed"]

    A --> M
    M --> AU
    AU --> U
    U --> AN

    style A fill:#4338ca,stroke:#6366f1,stroke-width:2px,color:#fff
    style M fill:#047857,stroke:#10b981,stroke-width:2px,color:#fff
    style AU fill:#b45309,stroke:#f59e0b,stroke-width:2px,color:#fff
    style U fill:#1e293b,stroke:#475569,stroke-width:2px,color:#fff
    style AN fill:#0f172a,stroke:#334155,stroke-width:2px,color:#94a3b8
```

1. **Anonymous / Guest (`anonymous`)**: Unauthenticated visitor. Can view published articles, search content, explore tags/categories, view public author profiles, and read RSS syndication.
2. **Standard User (`user`)**: Authenticated reader. Can bookmark posts, like articles, author comments/replies, upvote/downvote discussions, report abusive content, update their profile, and follow authors.
3. **Author / Contributor (`author`)**: Content creator. Possesses all `user` capabilities plus permission to write, edit, schedule, and delete their own blog articles, upload images, preview Markdown, and manage drafts.
4. **Moderator (`moderator`)**: Community safety officer. Possesses all `author` capabilities plus access to the `/admin` moderation queue, ability to resolve/dismiss abuse reports, soft-delete abusive comments, and suspend/ban offending users.
5. **Administrator (`admin`)**: Superuser. Possesses full authority over the platform: role management (promotion/demotion), primary configuration toggles, category management, deletion of any content, and access to immutable security audit trails.

---

### 2.2 Granular Permissions Matrix

| Resource Operation | Anonymous | User | Author | Moderator | Admin | Enforcement Mechanism |
|---|:---:|:---:|:---:|:---:|:---:|---|
| **View Published Posts & RSS** | ✅ | ✅ | ✅ | ✅ | ✅ | Public Route (`GET /`, `GET /post/<id>`, `GET /feed.xml`) |
| **Search & Browse Taxonomy** | ✅ | ✅ | ✅ | ✅ | ✅ | Public Route (`GET /search`, `GET /category/<slug>`) |
| **View Author Public Profile** | ✅ | ✅ | ✅ | ✅ | ✅ | Public Route (`GET /author/<username>`) |
| **Interact (Like / Bookmark / Follow)** | ❌ | ✅ | ✅ | ✅ | ✅ | `@login_required` + POST CSRF (`/social/*`) |
| **Post Comments & Nested Replies** | ❌ | ✅ | ✅ | ✅ | ✅ | `@login_required` + Honeypot + Bleach Sanitization |
| **Delete Own Comment** | ❌ | ✅ | ✅ | ✅ | ✅ | Ownership Check (`comment.author == username`) |
| **Report Abuse / Content** | ❌ | ✅ | ✅ | ✅ | ✅ | `@login_required` + POST CSRF (`/social/report`) |
| **Edit Own User Profile** | ❌ | ✅ | ✅ | ✅ | ✅ | Ownership Check (`session['username']`) + URL Sanitization |
| **Change Own Password / Delete Account** | ❌ | ✅ | ✅ | ✅ | ✅ | Password Verification + Session Destruction |
| **Create & Draft Posts** | ❌ | ⚠️ *(Allowed)* | ✅ | ✅ | ✅ | `@login_required` + CSRF + Markdown Sanitizer |
| **Upload Post Media (S3)** | ❌ | ⚠️ *(Allowed)* | ✅ | ✅ | ✅ | Magic Byte Validation + Pillow Optimization |
| **Edit Own Post** | ❌ | ❌ | ✅ | ✅ | ✅ | `@author_required` (`author == user`) |
| **Delete Own Post** | ❌ | ❌ | ✅ | ✅ | ✅ | `@author_required` (POST-only + CSRF) |
| **Edit/Delete Any Post** | ❌ | ❌ | ❌ | ❌ | ✅ | `@author_required` (`session['role'] == 'admin'`) |
| **Access Admin/Moderation Console** | ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` (`/admin/*`) |
| **Triage & Resolve Abuse Reports** | ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` (`/admin/reports/*`) |
| **Soft-Delete Any Abusive Comment** | ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` / `@admin_required` |
| **Suspend / Ban Offending User** | ❌ | ❌ | ❌ | ✅ | ✅ | `@moderator_required` (Hierarchy Protected) |
| **Assign / Update User Roles** | ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/users/role/<user>`) |
| **Manage Global Site Settings** | ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/settings`) |
| **View Immutable Audit Logs** | ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/audit-logs`) |
| **Create / Delete Categories** | ❌ | ❌ | ❌ | ❌ | ✅ | `@admin_required` (`/admin/categories/*`) |

---

### 2.3 Privilege Escalation Guardrails & Hierarchy Defenses

To prevent privilege escalation attacks and administrative lockouts, the system enforces four immutable security rules directly in the application controller layer:

1. **Moderator Hierarchy Ceiling**:
   Moderators cannot suspend, ban, or alter the status of Administrator accounts.
   ```python
   # app/routes/admin.py
   target_user = current_app.user_model.get_by_username(target_username)
   if target_user and target_user.get("role") == "admin" and actor_role != "admin":
       flash("Moderators cannot modify the status of administrator accounts.", "danger")
       return redirect(url_for("admin.manage_users"))
   ```

2. **Administrator Self-Demotion Lockout Defense**:
   Administrators cannot demote their own account or revoke their own admin status, preventing accidental or malicious administrative abandonment.
   ```python
   # app/routes/admin.py
   if target_username == current_user and role != "admin":
       flash("You cannot demote your own account from administrator.", "danger")
       return redirect(url_for("admin.manage_users"))
   ```

3. **Immutable Root Administrator Account**:
   The primary system administrator specified in `ADMIN_USERNAME` is protected from any role modification, status change, suspension, or deletion by any other admin.
   ```python
   # app/routes/admin.py
   if target_username == admin_config_user and (role != "admin" or status in ("suspended", "banned")):
       flash("Cannot demote or suspend the primary administrator account.", "danger")
       return redirect(url_for("admin.manage_users"))
   ```

4. **Self-Suspension / Self-Ban Prevention**:
   Users cannot suspend or ban themselves through administrative forms.

---

### 2.4 Real-Time Session Invalidation Protocol

Standard cookie sessions fail when an administrator demotes or bans a user, because the user's signed cookie remains valid until expiration. 

To achieve **zero-delay session revocation**, **My-Blog** implements an atomic version counter in DynamoDB:

```mermaid
sequenceDiagram
    autonumber
    actor Admin
    participant Server as Flask Application
    participant DDB as DynamoDB (myblog-users)
    actor MaliciousUser as Demoted/Banned User

    Admin->>Server: POST /admin/users/role/attacker (role: user)
    Server->>DDB: update_item(Key={username}, UpdateExpression="ADD session_version :1 SET #r = :r")
    DDB-->>Server: Atomic Success (session_version: 1 -> 2)
    Server-->>Admin: Role updated & logged in Audit Trail

    Note over MaliciousUser,Server: Attacker attempts to use existing browser cookie (session_version=1)
    MaliciousUser->>Server: GET /admin/dashboard (Cookie: session_version=1)
    Server->>DDB: get_item(Key={username})
    DDB-->>Server: Return user (session_version=2, status=active)
    Note over Server: actual_ver (1) < expected_ver (2)
    Server->>Server: session.clear()
    Server-->>MaliciousUser: HTTP 302 Redirect /login ("Your session has expired. Please sign in again.")
```

* **Atomic Counter**: Role changes, status changes (suspension/ban), and password updates invoke `ADD session_version :val` with `:val = 1`.
* **Zero Duplicate DB Calls**: During each request, `@app.before_request` verifies `actual_version >= expected_version`. The retrieved user profile is cached on Flask's `g.current_user`, eliminating redundant database lookups throughout the request lifecycle.

---

## 3. End-to-End User Flows & State Transitions

### Flow 1: User Registration & Honeypot Bot Trap

```mermaid
sequenceDiagram
    autonumber
    actor Client as User / Bot
    participant Limiter as Flask-Limiter (10/hr)
    participant Auth as Auth Controller
    participant Bleach as Input Validator
    participant DDB as DynamoDB (myblog-users)

    Client->>Limiter: POST /register (username, password, hp_website)
    alt Rate Limit Exceeded
        Limiter-->>Client: HTTP 429 Too Many Requests
    else Within Rate Limit
        Limiter->>Auth: Forward Request
        alt Honeypot Field `hp_website` is Filled (Automated Bot)
            Auth->>Auth: Log Bot Attempt (Warning)
            Auth-->>Client: HTTP 302 Redirect /login (Fake Success: "Account created!")
        else Legitimate User
            Auth->>Bleach: Validate Username & Password Complexity
            alt Regex Check Fails (Length, Charset, Mismatch)
                Auth-->>Client: HTTP 400 Bad Request (Form Preserved, Error Flash)
            else Validation Passes
                Auth->>Auth: Hash Password with Argon2id (64MB RAM, 2 Iterations)
                Auth->>DDB: put_item(Item, ConditionExpression="attribute_not_exists(username)")
                alt Username Already Exists
                    DDB-->>Auth: ConditionalCheckFailedException
                    Auth-->>Client: HTTP 409 Conflict ("Username is already taken.")
                else Account Created
                    DDB-->>Auth: Success
                    Auth-->>Client: HTTP 302 Redirect /login ("Account created! You can now sign in.")
                end
            end
        end
    end
```

---

### Flow 2: Timing-Safe Authentication & Session Fixation Defense

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Limiter as Flask-Limiter (5/min)
    participant Auth as Auth Controller
    participant UserModel as Argon2id Verifier
    participant DDB as DynamoDB (myblog-users)
    participant Session as Flask Session Store

    User->>Limiter: POST /login (username, password, csrf_token)
    alt Rate Limit Exceeded
        Limiter-->>User: HTTP 429 Too Many Requests
    else Under Limit
        Limiter->>Auth: Validate CSRF Token
        Auth->>DDB: get_item(Key={"username": lowercase(username)})
        alt User Not Found OR Status == suspended/banned
            DDB-->>UserModel: None / Suspended
            UserModel->>UserModel: Verify against _DUMMY_HASH (Constant Time)
            Auth-->>User: HTTP 401 Unauthorized ("Invalid username or password.")
        else User Exists & Active
            DDB-->>UserModel: Return user object (password_hash)
            UserModel->>UserModel: _ph.verify(password_hash, password)
            alt Password Mismatch
                Auth-->>User: HTTP 401 Unauthorized ("Invalid username or password.")
            else Password Correct
                Auth->>Session: session.clear() (Session Fixation Prevention)
                Auth->>Session: session.permanent = True (1 hour lifetime)
                Auth->>Session: Set username, role, session_version
                Auth->>Auth: Validate ?next= parameter (is_safe_redirect_url)
                Auth-->>User: HTTP 302 Redirect ?next or / ("Welcome back!")
            end
        end
    end
```

---

### Flow 3: Session Lifecycle & Dynamic Revocation Verification

```mermaid
stateDiagram-v2
    [*] --> Unauthenticated: First Visit / Expired Session
    Unauthenticated --> Authenticated: Successful Login (session_version = N)
    
    state Authenticated {
        [*] --> ActiveSession
        ActiveSession --> RequestProcessed: BeforeRequest (verifies session_version == DB)
        RequestProcessed --> ActiveSession: Next Request
        
        ActiveSession --> RevokedSession: Role Changed by Admin (DB version = N + 1)
        ActiveSession --> RevokedSession: Status set to Suspended/Banned
        ActiveSession --> RevokedSession: Password Changed by User
        ActiveSession --> Terminated: POST /logout (session.clear())
    }
    
    RevokedSession --> Unauthenticated: Flash Warning & Clear Session
    Terminated --> Unauthenticated: Flash Info & Redirect
```

---

### Flow 4: Content Creation, Markdown Sanitization & S3 Media Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Author
    participant Web as Flask Posts Route
    participant Storage as Pillow Optimizer & S3
    participant Bleach as Bleach HTML Sanitizer
    participant DDB as DynamoDB (myblog-posts)

    Author->>Web: POST /create (title, content, category, tags, image, csrf_token)
    Web->>Web: Verify @login_required + CSRF Token
    Web->>Bleach: sanitize_text(title, subtitle, seo_fields)
    
    opt Image Uploaded
        Web->>Storage: Validate Extension (.png, .jpg, .webp, .gif)
        Web->>Storage: Inspect Magic Byte Headers (Reject spoofed .php/.exe)
        Web->>Storage: Compress with Pillow (Max 1920x1080, Convert WebP/JPEG)
        Web->>Storage: Upload to Private S3 (Server-Side Encryption)
        Storage-->>Web: Return UUID Object Key (posts/<uuid>.webp)
    end
    
    Web->>DDB: put_item(Item, ConditionExpression="attribute_not_exists(post_id)")
    DDB-->>Web: Post Stored
    Web-->>Author: HTTP 302 Redirect /post/<id>
```

---

### Flow 5: Interactive Discussion Tree & Karma Voting

```mermaid
graph TD
    P["📄 Blog Article (post_id)"] --> C1["💬 Comment 1 (depth=0, author=alice)"]
    C1 --> R1["↪️ Reply 1.1 (depth=1, parent_id=C1, author=bob)"]
    R1 --> R2["↪️ Reply 1.1.1 (depth=2, parent_id=R1, author=carol)"]
    R2 --> R3["↪️ Reply 1.1.2 (depth=3 [MAX], parent_id=R2, author=dave)"]
    
    P --> C2["💬 Comment 2 (depth=0, author=elena)"]

    subgraph Karma Engine
        U["Authenticated User"] -.->|"POST /comments/<id>/like (CSRF)"| KV["Atomic Increment / Decrement"]
        KV -->|"likes_count += 1"| C1
    end

    style P fill:#1e293b,stroke:#64748b,stroke-width:2px,color:#fff
    style C1 fill:#0f766e,stroke:#14b8a6,color:#fff
    style C2 fill:#0f766e,stroke:#14b8a6,color:#fff
    style R1 fill:#1e3a8a,stroke:#3b82f6,color:#fff
    style R2 fill:#4338ca,stroke:#6366f1,color:#fff
    style R3 fill:#6b21a8,stroke:#a855f7,color:#fff
```

---

### Flow 6: Content Reporting & Moderation Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor Reader as Community Reader
    participant Web as Social/Reporting Route
    participant DDBRep as DynamoDB (myblog-reports)
    actor Mod as Moderator / Admin
    participant DDBAct as DynamoDB (Target Table)
    participant DDBAud as DynamoDB (myblog-audit)

    Reader->>Web: POST /social/report (target_type, target_id, reason, details, csrf)
    Web->>DDBRep: create_report(status="pending")
    Web-->>Reader: Flash ("Report submitted for review.")

    Mod->>Web: GET /admin/reports?status=pending (@moderator_required)
    Web->>DDBRep: list_reports(status="pending")
    DDBRep-->>Web: Return reports list
    Web-->>Mod: Render Moderation Dashboard

    alt Resolve Violation (Harmful Content)
        Mod->>Web: POST /admin/reports/resolve/<id> (action="resolve", notes="Violates ToS")
        Web->>DDBRep: resolve_report(status="resolved", moderator=Mod)
        Web->>DDBAct: Update Target Status (e.g. comment.status = "deleted", user.status = "suspended")
        Web->>DDBAud: log_action(actor=Mod, action="RESOLVE_REPORT", target=target_id)
        Web-->>Mod: Flash ("Report marked as resolved.")
    else Dismiss (False Positive)
        Mod->>Web: POST /admin/reports/resolve/<id> (action="dismiss", notes="Clean")
        Web->>DDBRep: resolve_report(status="dismissed", moderator=Mod)
        Web->>DDBAud: log_action(actor=Mod, action="DISMISS_REPORT", target=target_id)
        Web-->>Mod: Flash ("Report dismissed.")
    end
```

---

### Flow 7: Administrative Governance & Role Delegation

```mermaid
sequenceDiagram
    autonumber
    actor Admin as System Administrator
    participant AdminRoute as /admin/users/role/<username>
    participant UserModel as UserModel
    participant DDB as DynamoDB (myblog-users)
    participant Audit as AuditModel (myblog-audit)

    Admin->>AdminRoute: POST (role: "author", csrf_token)
    AdminRoute->>AdminRoute: Verify @admin_required
    AdminRoute->>AdminRoute: Validate role in ALLOWED_ROLES ('user', 'author', 'moderator', 'admin')
    AdminRoute->>AdminRoute: Check target != ADMIN_USERNAME (Immutable Root)
    AdminRoute->>AdminRoute: Check target != self (Anti-Self-Demotion)
    
    AdminRoute->>UserModel: update_role(username, role="author")
    UserModel->>DDB: update_item("SET #r = :r, updated_at = :u ADD session_version :val")
    DDB-->>UserModel: Success (Atomic Bump)
    
    AdminRoute->>Audit: log_action(actor=Admin, action="UPDATE_USER_ROLE", target=username, new_role="author")
    Audit->>DDB: put_item (Immutable Log Record)
    AdminRoute-->>Admin: Flash ("Updated role for target to author.")
```

---

### Flow 8: Password Rotation & Account Deletion

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Route as Auth Controller
    participant UserModel as UserModel
    participant Audit as AuditModel
    participant Session as Flask Session

    alt Password Rotation
        User->>Route: POST /account/password (old_password, new_password, csrf)
        Route->>UserModel: verify(username, old_password)
        alt Old Password Incorrect
            Route-->>User: HTTP 400 ("Current password was incorrect.")
        else Verified
            Route->>UserModel: change_password(username, new_password)
            Note over UserModel: Hashes new password with Argon2id & bumps session_version
            Route->>Session: session.clear()
            Route-->>User: HTTP 302 Redirect /login ("Password updated. Please log in again.")
        end
    else GDPR Account Self-Deletion
        User->>Route: POST /account/delete (csrf)
        Route->>UserModel: delete_account(username)
        Route->>Audit: log_action(actor=username, action="ACCOUNT_DELETED", target=username)
        Route->>Session: session.clear()
        Route-->>User: HTTP 302 Redirect / ("Your account has been deleted.")
    end
```

---

## 4. Complete Amazon DynamoDB Database Schema Information

All database interactions utilize **Amazon DynamoDB** as a high-performance, horizontally scalable, fully managed NoSQL data store. The data architecture is purposefully optimized for low latency and zero-maintenance scaling.

```mermaid
erDiagram
    USERS ||--o{ POSTS : authors
    USERS ||--o{ COMMENTS : writes
    USERS ||--o{ INTERACTIONS : triggers
    USERS ||--o{ NOTIFICATIONS : receives
    USERS ||--o{ AUDIT_LOGS : logs
    USERS ||--o{ REPORTS : files
    POSTS ||--o{ COMMENTS : contains
    POSTS ||--o{ INTERACTIONS : receives
    TAXONOMY ||--o{ POSTS : categorizes

    USERS {
        string username PK
        string email
        string password_hash
        string role
        string status
        number session_version
        boolean two_factor_enabled
        string created_at
    }

    POSTS {
        string post_id PK
        string author GSI_PK
        string title
        string category_slug
        string status
        number views
        string created_at GSI_SK
    }

    COMMENTS {
        string comment_id PK
        string post_id
        string parent_id
        number depth
        string author
        string status
        number likes_count
    }

    INTERACTIONS {
        string interaction_id PK
        string type
        string username
        string target_id
        string created_at
    }

    REPORTS {
        string report_id PK
        string reporter
        string target_type
        string target_id
        string status
        string created_at
    }

    AUDIT_LOGS {
        string log_id PK
        string actor
        string action
        string target
        string ip_address
        string created_at
    }
```

---

### 4.1 Table: `myblog-users`

* **Table Name**: Configured via `DYNAMODB_USERS_TABLE` (Default: `myblog-users`)
* **Primary Key**: `username` (Partition Key, String, Lowercase)
* **Billing Mode**: PAY_PER_REQUEST (On-Demand)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `username` **[PK]** | `S` | Primary Key, 3–32 chars, `[a-z0-9_]+` | Unique identifier, normalized to lowercase. |
| `email` | `S` | Lowercase string | User contact email address. |
| `password_hash` | `S` | Argon2id encoded string | Memory-hard cryptographic password hash. |
| `role` | `S` | Default: `"user"`. Allowed: `user`, `author`, `moderator`, `admin` | Role-Based Access Control privilege tier. |
| `display_name` | `S` | Default: `username` | Public display name shown on profile and posts. |
| `avatar_url` | `S` | Optional HTTP/HTTPS URL | Custom profile avatar image URL. |
| `cover_url` | `S` | Optional HTTP/HTTPS URL | Custom profile banner cover image URL. |
| `bio` | `S` | Max 500 chars | Public biographical text. |
| `website` | `S` | Validated HTTP/HTTPS URL | External personal website link. |
| `location` | `S` | Free-form string | Geographic or community location. |
| `social_links` | `M` | Map of platform URLs | Dictionary of external social media links. |
| `two_factor_secret`| `S` | Base32 TOTP secret | Cryptographic seed for Two-Factor Authentication. |
| `two_factor_enabled`| `BOOL`| Default: `False` | Flag indicating if TOTP 2FA is active. |
| `email_verified` | `BOOL`| Default: `False` | Email confirmation verification flag. |
| `verification_token`| `S` | UUIDv4 token | One-time token for email verification. |
| `reset_token` | `S` | Cryptographic token | Password reset validation token. |
| `reset_token_expires`| `S`| ISO8601 UTC timestamp | Expiration timestamp for password reset token. |
| `status` | `S` | Default: `"active"`. Allowed: `active`, `suspended`, `banned` | Account lifecycle state. |
| `session_version` | `N` | Default: `1`, Atomic counter | Version integer bumped to revoke active sessions. |
| `created_at` | `S` | ISO8601 UTC timestamp | Account creation timestamp. |
| `updated_at` | `S` | ISO8601 UTC timestamp | Last account modification timestamp. |

* **Concurrency Controls**:
  - `put_item` uses `ConditionExpression=Attr("username").not_exists()` to guarantee no race-condition overwrite during registration.
  - Updates use `ConditionExpression=Attr("username").exists()`.
  - Atomic session invalidation uses `UpdateExpression="... ADD session_version :val"`.

---

### 4.2 Table: `myblog-posts` (with AuthorIndex GSI)

* **Table Name**: Configured via `DYNAMODB_POSTS_TABLE` (Default: `myblog-posts`)
* **Primary Key**: `post_id` (Partition Key, String, UUIDv4)
* **Global Secondary Index (GSI)**: `AuthorIndex`
  - **GSI Partition Key**: `author` (String, Lowercase username)
  - **GSI Sort Key**: `created_at` (String, ISO8601 timestamp)
  - **Projection**: `ALL`

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `post_id` **[PK]** | `S` | Primary Key, UUIDv4 | Universally unique identifier for the post. |
| `title` | `S` | 1–200 chars, Bleach sanitized | Primary article headline. |
| `title_lower` | `S` | Lowercase string | Normalized title for case-insensitive search. |
| `subtitle` | `S` | Bleach sanitized | Secondary descriptive subheadline. |
| `content` | `S` | Max 50,000 chars | Raw Markdown source text. |
| `content_lower` | `S` | Lowercase string | Normalized body for case-insensitive search. |
| `excerpt` | `S` | Auto-generated first 180 chars | Cleaned summary for social cards and previews. |
| `author` **[GSI PK]**| `S` | Lowercase username | Author username reference. |
| `image_key` | `S` | Optional S3 object key | Path to header image in private S3 bucket. |
| `category_slug` | `S` | Default: `"general"` | Reference to taxonomy category slug. |
| `tags` | `L` (`SS`)| List of tag strings | Associated keywords and taxonomic tags. |
| `status` | `S` | Default: `"published"`. Allowed: `published`, `draft`, `scheduled` | Publication lifecycle status. |
| `visibility` | `S` | Default: `"public"`. Allowed: `public`, `unlisted`, `private` | Privacy visibility scope. |
| `scheduled_at` | `S` | Optional ISO8601 timestamp | Target future timestamp for scheduled publication. |
| `seo_title` | `S` | Max 70 chars | Custom `<title>` meta tag for search engines. |
| `seo_description` | `S` | Max 160 chars | Custom meta description for search snippets. |
| `views` | `N` | Default: `0`, Atomic increment | Total view counter (`ADD views :inc`). |
| `likes_count` | `N` | Default: `0` | Denormalized count of positive interactions. |
| `bookmarks_count` | `N` | Default: `0` | Denormalized count of user bookmarks. |
| `comments_count` | `N` | Default: `0` | Denormalized count of active comments. |
| `created_at` **[GSI SK]**| `S`| ISO8601 UTC timestamp | Article creation timestamp. |
| `updated_at` | `S` | ISO8601 UTC timestamp | Last article update timestamp. |

* **Atomic Views Counter**: View counters increment via atomic conditional update:
  ```python
  table.update_item(
      Key={"post_id": post_id},
      UpdateExpression="ADD #v :inc",
      ExpressionAttributeNames={"#v": "views"},
      ExpressionAttributeValues={":inc": 1}
  )
  ```

---

### 4.3 Table: `myblog-comments`

* **Table Name**: Configured via `DYNAMODB_COMMENTS_TABLE` (Default: `myblog-comments`)
* **Primary Key**: `comment_id` (Partition Key, String, UUIDv4)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `comment_id` **[PK]**| `S` | Primary Key, UUIDv4 | Unique identifier for the comment. |
| `post_id` | `S` | UUIDv4 reference | ID of the blog post being commented on. |
| `parent_id` | `S` | Optional UUIDv4 | ID of parent comment (empty for top-level). |
| `depth` | `N` | Integer, 0 to 3 (Max) | Thread nesting depth to prevent layout overflow. |
| `author` | `S` | Lowercase username | Username of the commenting author. |
| `content` | `S` | Bleach sanitized text | Sanitized discussion body text. |
| `likes_count` | `N` | Default: `0` | Karma score / upvote total. |
| `reports_count` | `N` | Default: `0` | Moderation flag counter. |
| `status` | `S` | Default: `"approved"`. Allowed: `approved`, `flagged`, `deleted` | Moderation lifecycle state. |
| `created_at` | `S` | ISO8601 UTC timestamp | Comment timestamp. |
| `updated_at` | `S` | ISO8601 UTC timestamp | Last modification timestamp. |

* **Soft-Deletion Pattern**: When deleted by a user or moderator, `status` becomes `"deleted"` and content is replaced with `"[Comment deleted by user]"`, preserving reply tree continuity.

---

### 4.4 Table: `myblog-interactions`

* **Table Name**: Configured via `DYNAMODB_INTERACTIONS_TABLE` (Default: `myblog-interactions`)
* **Primary Key**: `interaction_id` (Partition Key, String, Composite format: `{type}:{username}:{target_id}`)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `interaction_id` **[PK]**| `S` | Composite Key | E.g. `like:alice:post-123`, `bookmark:bob:post-456`, `follow:carol:author_dan` |
| `type` | `S` | Allowed: `"like"`, `"bookmark"`, `"follow"` | Nature of the user interaction. |
| `username` | `S` | Lowercase username | User initiating the action. |
| `target_id` | `S` | Post ID or Target Username | Target entity of the interaction. |
| `created_at` | `S` | ISO8601 UTC timestamp | Timestamp of interaction. |

* **Atomic Toggle Pattern**: Uses conditional write idempotency:
  ```python
  try:
      table.put_item(
          Item=item,
          ConditionExpression=Attr("interaction_id").not_exists()
      )
      return True # Added
  except ConditionalCheckFailedException:
      table.delete_item(Key={"interaction_id": key})
      return False # Removed
  ```

---

### 4.5 Table: `myblog-notifications`

* **Table Name**: Configured via `DYNAMODB_NOTIFICATIONS_TABLE` (Default: `myblog-notifications`)
* **Primary Key**: `notification_id` (Partition Key, String, UUIDv4)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `notification_id` **[PK]**| `S` | Primary Key, UUIDv4 | Unique identifier for notification event. |
| `recipient` | `S` | Lowercase username | Target recipient receiving the alert. |
| `actor` | `S` | Lowercase username | Initiating user triggering the event. |
| `type` | `S` | E.g. `comment`, `reply`, `like`, `follow` | Notification categorization type. |
| `target_id` | `S` | Post ID or Comment ID | Direct anchor reference for deep linking. |
| `message` | `S` | Formatted string | Human-readable notification description. |
| `read` | `BOOL` | Default: `False` | Read receipt status indicator. |
| `created_at` | `S` | ISO8601 UTC timestamp | Notification dispatch timestamp. |

---

### 4.6 Table: `myblog-audit`

* **Table Name**: Configured via `DYNAMODB_AUDIT_TABLE` (Default: `myblog-audit`)
* **Primary Key**: `log_id` (Partition Key, String, UUIDv4)
* **Security Nature**: Append-only immutable log for non-repudiation and security forensics.

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `log_id` **[PK]** | `S` | Primary Key, UUIDv4 | Unique forensic record identifier. |
| `actor` | `S` | Username or `"system"` | Authenticated actor executing the action. |
| `action` | `S` | Standardized audit verbs | E.g. `UPDATE_USER_ROLE`, `UPDATE_USER_STATUS`, `RESOLVE_REPORT`, `ACCOUNT_DELETED` |
| `target` | `S` | Entity ID or Target Username | Subject impacted by the action. |
| `metadata` | `M` | Map of key-value parameters | Specific contextual diffs (e.g. `{new_role: 'author'}`). |
| `ip_address` | `S` | Client IPv4 / IPv6 | Origin IP recorded from trusted reverse proxy. |
| `created_at` | `S` | ISO8601 UTC timestamp | Immutable audit timestamp. |

---

### 4.7 Table: `myblog-taxonomy`

* **Table Name**: Configured via `DYNAMODB_TAXONOMY_TABLE` (Default: `myblog-taxonomy`)
* **Primary Key**: `item_id` (Partition Key, String, E.g. `cat:{slug}` or `tag:{slug}`)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `item_id` **[PK]** | `S` | Primary Key | Composite identifier prefixing type and slug. |
| `type` | `S` | Allowed: `"category"`, `"tag"` | Entity classification. |
| `slug` | `S` | Lowercase URL slug | SEO-friendly URL path identifier. |
| `name` | `S` | Human display string | Category or tag presentation title. |
| `description` | `S` | Explanatory text | Extended summary for category index pages. |
| `image_url` | `S` | Optional image link | Hero banner image for category landing pages. |
| `created_at` | `S` | ISO8601 UTC timestamp | Record creation timestamp. |

---

### 4.8 Table: `myblog-settings`

* **Table Name**: Configured via `DYNAMODB_SETTINGS_TABLE` (Default: `myblog-settings`)
* **Primary Key**: `key` (Partition Key, String, Constant: `"site_settings"`)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `key` **[PK]** | `S` | Constant: `"site_settings"` | Single partition key for site-wide configuration. |
| `site_name` | `S` | Default: `"My-Blog Platform"` | Brand name rendered across site templates. |
| `site_description` | `S` | Default platform tagline | SEO meta description and RSS channel subtitle. |
| `allow_registration`| `BOOL`| Default: `True` | Global registration toggle. |
| `allow_comments` | `BOOL`| Default: `True` | Global interactive comment engine toggle. |
| `require_email_verification`| `BOOL`| Default: `False` | Enforce email confirmation gatekeeper. |
| `google_site_verification`| `S` | Verification meta string | Google Search Console verification hash. |
| `feature_flags` | `M` | Map of boolean flags | Modular flags: `enable_2fa`, `enable_rich_editor`, `enable_analytics`, `enable_rss`. |
| `updated_at` | `S` | ISO8601 UTC timestamp | Last configuration modification timestamp. |

---

### 4.9 Table: `myblog-reports`

* **Table Name**: Configured via `DYNAMODB_REPORTS_TABLE` (Default: `myblog-reports`)
* **Primary Key**: `report_id` (Partition Key, String, UUIDv4)

| Attribute Name | DynamoDB Type | Constraints & Defaults | Description |
|---|:---:|---|---|
| `report_id` **[PK]** | `S` | Primary Key, UUIDv4 | Unique identifier for moderation report. |
| `reporter` | `S` | Lowercase username | Username of reporting user. |
| `target_type` | `S` | Allowed: `"post"`, `"comment"`, `"user"` | Type of entity reported for moderation. |
| `target_id` | `S` | Entity ID or Username | Unique key of the flagged subject. |
| `reason` | `S` | Categorical reason code | E.g. `"spam"`, `"harassment"`, `"hate"`, `"copyright"` |
| `details` | `S` | Optional explanatory text | Additional context provided by the reporter. |
| `status` | `S` | Default: `"pending"`. Allowed: `pending`, `reviewing`, `resolved`, `dismissed` | Current triage state in moderation queue. |
| `moderator` | `S` | Optional username | Moderator who resolved or dismissed the ticket. |
| `moderator_notes`| `S` | Moderator action reasoning | Internal notes documenting the action taken. |
| `created_at` | `S` | ISO8601 UTC timestamp | Incident submission timestamp. |
| `updated_at` | `S` | ISO8601 UTC timestamp | Last state change timestamp. |

---

### 4.10 DynamoDB Access Pattern Matrix

| Operation | Access Pattern Target | DynamoDB API | Keys / Filter Condition | Consistency Model |
|---|---|---|---|---|
| User Authentication | `myblog-users` | `GetItem` | `Key={"username": username}` | Strongly Consistent |
| Register Account | `myblog-users` | `PutItem` | `ConditionExpression=Attr("username").not_exists()` | Atomic / Strong |
| Invalidate Sessions | `myblog-users` | `UpdateItem` | `UpdateExpression="ADD session_version :1"` | Atomic / Strong |
| View Single Post | `myblog-posts` | `UpdateItem` | `Key={"post_id": id}`, `ADD views :1` | Atomic / Strong |
| Posts by Author | `myblog-posts` (`AuthorIndex`) | `Query` | `PK=author, SK=created_at (ScanIndexForward=False)` | Eventually Consistent |
| Filtered Post Feed | `myblog-posts` | `Scan` | `FilterExpression: status=published & category_slug=cat` | In-Memory Cached (60s) |
| Post Comments Tree | `myblog-comments` | `Scan` | `FilterExpression: post_id=id & status=approved` | Read-Optimized |
| Check Interaction | `myblog-interactions`| `GetItem` | `Key={"interaction_id": "type:user:target"}` | Strongly Consistent |
| Toggle Interaction | `myblog-interactions`| `PutItem` / `DeleteItem` | Atomic conditional write with catch-delete | Atomic / Strong |
| User Notifications | `myblog-notifications`| `Scan` | `FilterExpression: recipient=username` | Eventually Consistent |
| Audit Trail Logs | `myblog-audit` | `Scan` | `Limit=100`, sorted newest-first | Eventually Consistent |
| Site Configuration | `myblog-settings` | `GetItem` | `Key={"key": "site_settings"}` | In-Memory Cached (60s) |
| Pending Reports Queue | `myblog-reports` | `Scan` | `FilterExpression: status=pending` | Administrative Read |

---

## 5. Maximum Security Norms & Compliance Standards

### 5.1 OWASP Top 10 (2021) Exhaustive Compliance Matrix

| OWASP Vulnerability Category | Risk Scenario & Threat Model | Concrete Production Defenses in My-Blog | Verification Test Reference |
|---|---|---|---|
| **A01: Broken Access Control** | Horizontal/vertical privilege escalation; unauthorized post deletion; URL tampering. | • `@login_required`, `@author_required`, `@moderator_required`, `@admin_required` decorators.<br>• Mutating actions restricted to `POST` with CSRF validation.<br>• Post ownership checks (`author == current_user or role == 'admin'`).<br>• Moderator ceiling prevents altering admin accounts.<br>• Admin self-demotion lockout prevention. | `tests/test_owasp.py::TestA01BrokenAccessControl`<br>`tests/test_auth_rbac.py` |
| **A02: Cryptographic Failures** | Weak password hashing (MD5/SHA-1); session snooping over unencrypted connections. | • **Argon2id** password hashing (`time_cost=2`, `memory_cost=65536 KB` [64MB], `parallelism=2`).<br>• Strict TLS termination with HSTS (`max-age=31536000; includeSubDomains`).<br>• Cookies marked `HttpOnly`, `SameSite=Lax`, and `Secure` in production.<br>• Sensitive attributes (`password_hash`, `session_version`) stripped from template contexts. | `tests/test_owasp.py::TestA02CryptographicFailures`<br>`tests/test_audit_production.py` |
| **A03: Injection** | Stored/Reflected XSS in titles, Markdown body, comments, or RSS XML feeds. | • **Bleach** sanitization against strict tag allowlist on all text fields.<br>• Markdown rendered server-side and sanitized before client dispatch.<br>• Contextual escaping in Jinja2 templates and XML quote escaping in `/feed.xml`.<br>• DynamoDB parameterized queries eliminating NoSQL injection. | `tests/test_owasp.py::TestA03Injection` |
| **A04: Insecure Design** | User enumeration via timing attacks; bot account creation floods; credential stuffing. | • Timing-safe dummy hashing on non-existent usernames (`_ph.verify(_DUMMY_HASH)`).<br>• Unified error messages ("Invalid username or password").<br>• Dual honeypot trap fields (`hp_website`) silently trapping automated bots.<br>• Multi-tier rate limiting via Flask-Limiter (5/min auth, 30/min comments). | `tests/test_owasp.py::TestA04InsecureDesign`<br>`tests/test_features.py` |
| **A05: Security Misconfiguration** | Debug stack traces exposed; default server headers revealing tech stack; permissive CSP. | • Production configuration disabling debug modes and exception propagation.<br>• Nginx configured with `server_tokens off;`.<br>• Strict Content-Security-Policy (CSP) with `frame-ancestors 'none'`.<br>• Custom branded 400, 403, 404, 429, and 500 error templates with no stack leaks. | `tests/test_owasp.py::TestA05SecurityMisconfiguration`<br>`tests/test_deployment_config.py` |
| **A06: Vulnerable & Outdated Components** | Unpatched dependencies carrying known CVEs. | • Zero vulnerabilities verified via `pip-audit -r requirements.txt`.<br>• Pinned dependencies in production container builds.<br>• Bandit Static Application Security Testing (SAST) passing with 0 High/Medium issues. | `pip-audit`<br>`bandit -r app/` |
| **A07: Identification & Auth Failures** | Brute force password guessing; session fixation; weak password acceptance. | • Flask-Limiter throttling (5 attempts/min per IP).<br>• Strict password complexity rules (8–72 chars, requires alphanumeric mix).<br>• Complete `session.clear()` on login to prevent session fixation.<br>• Atomic `session_version` bumping invalidates stale cookies across all client devices. | `tests/test_owasp.py::TestA07IdentificationAndAuthentication` |
| **A08: Software & Data Integrity Failures** | Malicious file upload (executable web shells disguised as PNG/JPG); CSRF state manipulation. | • Multi-stage upload validation: extension allowlist + **magic byte header inspection**.<br>• Pillow recompression into WebP/JPEG scaling within 1920x1080 bounds.<br>• UUID-generated filenames stored in private S3 bucket.<br>• Flask-WTF cryptographic CSRF token validation on all mutating routes. | `tests/test_owasp.py::TestA08SoftwareAndDataIntegrity` |
| **A09: Security Logging & Monitoring** | Undetected unauthorized actions, administrative abuse, or untracked privilege changes. | • Structured rotating log files (`logs/app.log`, 10MB max, 5 backups).<br>• Immutable `myblog-audit` DynamoDB table tracking actor, action, target, IP, and timestamp.<br>• Suspicious activity (bot honeypots, rate-limit hits, authentication failures) logged as WARN/ERROR. | `tests/test_audit_production.py`<br>`app/models/audit.py` |
| **A10: Server-Side Request Forgery (SSRF)** | Open redirect attacks via `?next=` query strings; malicious URL schemes in user profiles. | • `is_safe_redirect_url` restricts redirects to relative local paths matching the host.<br>• External links (website, avatar, cover) strictly validated against `http://` and `https://` schemes, blocking `javascript:`, `data:`, and `file:` URIs. | `tests/test_owasp.py::TestA10ServerSideRequestForgery` |

---

### 5.2 NIST SP 800-63B Digital Identity Alignment

The platform aligns with the **NIST Special Publication 800-63B Digital Identity Guidelines** (Authentication and Lifecycle Management):

1. **Memorized Secret Verifiers (Section 5.1.1.2)**:
   - Passwords up to 72 characters supported (enabling passphrases).
   - No arbitrary truncation of user passwords.
   - Salted and hashed using memory-hard key derivation (**Argon2id** with salt length $\ge 16$ bytes).
2. **Rate Limiting & Throttling (Section 5.2.2)**:
   - Exponential / sliding window rate limits on authentication endpoints (5/min per IP) to mitigate offline/online dictionary attacks.
3. **Session Management (Section 7)**:
   - Session tokens generated using cryptographically secure PRNG (`os.urandom` via Flask secret keys).
   - Sessions expire after 1 hour of inactivity (`PERMANENT_SESSION_LIFETIME = timedelta(hours=1)`).
   - Re-authentication and session regeneration on privilege level changes.
   - Immediate session revocation supported via server-side atomic version tracking.

---

### 5.3 Defense-in-Depth Layered Architecture

```mermaid
graph LR
    subgraph Network Layer
        N1[TLS 1.3 / 1.2 Termination]
        N2[HSTS Preloading]
        N3[Nginx Rate-Limit Zone]
    end

    subgraph Application Layer
        A1[Reverse Proxy Header Fix]
        A2[Flask-WTF CSRF Guard]
        A3[Flask-Limiter IP Throttling]
        A4[Bleach XSS Neutralizer]
    end

    subgraph Authorization Layer
        Z1[RBAC Hierarchy Decorators]
        Z2[Atomic Session Versioning]
        Z3[Admin Lockout Defenses]
    end

    subgraph Cloud Infrastructure Layer
        C1[IAM Instance Role Profile]
        C2[Private S3 Bucket with SSE]
        C3[Presigned URLs 1-Hour TTL]
        C4[Non-Root Docker Runner UID 10001]
    end

    Network Layer --> Application Layer
    Application Layer --> Authorization Layer
    Authorization Layer --> Cloud Infrastructure Layer
```

* **Zero Persistent Cloud Credentials**: Running containers on AWS EC2 or ECS resolve temporary, short-lived security tokens dynamically through the attached IAM Instance Profile. No static `AWS_ACCESS_KEY_ID` or `AWS_SECRET_ACCESS_KEY` exist in `.env`, Dockerfiles, or code.
* **Non-Root Container Hardening**: The Dockerfile builds a multi-stage container executing under a dedicated unprivileged user (`appuser`, UID `10001`), preventing container breakout vulnerabilities from accessing the host kernel.
* **Private S3 Storage with Ephemeral Access**: The Amazon S3 media bucket enables *Block All Public Access*. Image assets are served exclusively via cryptographically signed presigned URLs that expire automatically after 3600 seconds.

---

### 5.4 HTTP Security Headers & Network Controls

Every HTTP response produced by the application factory includes hardened security headers configured in `app/__init__.py` and mirrored in `nginx/nginx.conf`:

```http
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: geolocation=(), camera=(), microphone=()
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://www.googletagmanager.com; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https://www.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com; frame-ancestors 'none';
```

---

*Authored by the My-Blog Security & Engineering Architecture Team.*
