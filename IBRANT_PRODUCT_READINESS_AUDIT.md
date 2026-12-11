# ibrant Product Readiness Audit

**Project:** ibrant (repository: `ibrahim-talib-ds/zorvi`)
**Local source:** `/home/ibrahim/Projects/zorvi`
**Live frontend:** https://ibrant.vercel.app
**Live API:** https://ibrant-api.onrender.com
**Audit date:** 2026-12-03
**Purpose:** Track work required before calling ibrant production-ready.

## Audit rules

- `[x]` = inspected or confirmed in source.
- `[!]` = concrete issue/risk found in source or recent project history.
- `[ ]` = must be tested or completed; not yet proven broken.
- Do not mark an item complete based only on a successful build. Test the actual user journey.
- Work locally first, run checks, then commit/push only after approval. Verify Vercel and Render after deployment.

## Current baseline from this inspection

- [x] Repository and main branch identified; origin is `ibrahim-talib-ds/zorvi`.
- [x] Frontend is Next.js 15.5.29 / React 19 / TypeScript; backend is FastAPI / SQLAlchemy / PostgreSQL / Alembic.
- [x] Live frontend returned HTTP 200 during this inspection.
- [x] Backend has course, marketplace, order, download, auth, user, notification, certificate, messaging, project-builder, exercise, and admin API areas.
- [x] Theme provider supports dark/light/system and applies a saved preference before first paint.
- [x] Removed the unused duplicate theme/sidebar providers and legacy root-layout components; the active Next.js app uses its single theme provider and navigation shell.
- [x] Backend CORS now uses the configured origin allowlist; automated tests verify the ibrant frontend is allowed and an untrusted origin is rejected. Local `.env` includes the production site and local Next.js development origins.
- [x] Local access-token lifetime is now 60 minutes with 30-day rotating refresh tokens. Production Render variables are separate and have not been changed.
- [x] New browser sessions use HttpOnly, SameSite=Lax access/refresh cookies; the access token is held in memory and refresh tokens are not persisted to localStorage. A legacy refresh-token migration path remains for existing sessions.
- [x] Frontend lint now completes with zero warnings and zero errors; every raw `<img>` element and `no-img-element` suppression has been removed in favor of Next.js Image.
- [x] Full backend pytest suite completed with exit code 0 after the current authentication and OAuth changes. Tests use SQLAlchemy `NullPool` only when `ENVIRONMENT=test`, leaving normal pooling enabled outside tests.
- [!] Deployment notes identify persistent-storage requirements for uploaded products/avatars and limitations in the AI build worker.
- [!] Prior course work identified incomplete GitHub-to-production course synchronization, a non-idempotent generic importer, disconnected module assessments, and unsupported lesson attachments/module subscriptions. Re-test the current specialized workflows and live catalogue before deciding each is resolved.
- [x] OAuth now uses state validation, verified provider email checks, a short-lived single-use exchange code, and a backend token-exchange endpoint; JWTs are not redirected through the browser URL.
- [x] Local API health and frontend login return HTTP 200. Live Render `/health` and `/openapi.json` also returned HTTP 200 and PostgreSQL reported connected. However, the deployed API still identifies as `ZORVI API` and does not expose `/auth/exchange`, so production is on the old authentication protocol and is not yet compatible with the new frontend.
- [x] Local student journey smoke test registered a student, restored an expired session before server rendering, auto-enrolled in an available course, and opened a protected lesson route without auth/enrollment errors. Admin RBAC API tests confirm student denial (403) and super-admin access (200). Full interactive browser E2E remains outstanding.
- [ ] No production data was changed; no files were deployed or pushed.

---

## Work completed during the current implementation pass

- [x] Isolated async SQLAlchemy tests from event-loop connection reuse using `NullPool` only in the test environment; the full backend suite passes after the current auth/OAuth changes.
- [x] Replaced wildcard CORS with the configured allowlist and added positive/negative preflight tests.
- [x] Removed a login debug print that included the submitted password.
- [x] Improved login form state handling, email normalization, autocomplete, accessible labels, accessible password visibility, and loading/error feedback.
- [x] Removed unused duplicate theme/sidebar providers and legacy root-layout components so the active Next.js app uses one theme provider and one sidebar system.
- [x] Fixed registration to use the same normalized email for account creation and auto-login; added browser-side password length and accessibility constraints.
- [x] Enforced login email validation and password bounds; added registration-role, password-session invalidation, OAuth exchange replay, student/admin RBAC, account-deletion revocation, and security-header tests.
- [x] Latest frontend TypeScript check and ESLint run passed after the authentication, cookie, and image updates. A fresh production build is still required.
- [x] Reduced frontend lint warnings from 65 to zero by removing unused code, fixing hook dependencies, converting all raw image elements to `next/image`, and removing image lint suppressions.
- [x] Aligned the local frontend API URL with the configured backend port (8010), and updated the backend startup script to use `BACKEND_HOST_PORT` unless the host provides `PORT`. Shell syntax and port resolution were verified.
- [x] Created `RELEASE_ROLLBACK_RUNBOOK.md` with coordinated Render/Vercel deployment, release gates, smoke checks, rollback triggers, and recovery steps. No commit, push, or production deployment has been performed.

## A. Product identity and public website

1. [ ] Confirm ibrant is the only public brand name; remove stale ZORVI naming from user-facing pages, metadata, emails, API messages, docs, and generated assets.
2. [ ] Standardize the lowercase `ibrant` wordmark and approved logo variants.
3. [ ] Confirm logo/favicon/social preview assets are crisp, transparent where required, and consistent.
4. [ ] Confirm the footer tagline is exactly “Learn. Create. Launch.”
5. [ ] Review homepage message, value proposition, calls to action, and page hierarchy.
6. [ ] Confirm all public navigation destinations work and no links lead to placeholders or 404 pages.
7. [ ] Review About, How it Works, Technologies, Guides, Documentation, Help, Contact, Terms, Privacy, Refund, and License pages for accurate current product behavior.
8. [ ] Verify page titles, descriptions, canonical URLs, Open Graph, Twitter cards, robots, sitemap, and favicon.
9. [ ] Check all public pages for spelling, grammar, inconsistent labels, dead buttons, and placeholder copy.
10. [ ] Confirm all claims about pricing, courses, AI generation, marketplace downloads, and support match what is actually available.

## B. Design system, dark theme, and responsive UI

11. [ ] Make the dark ibrant theme the consistent primary visual experience; preserve the agreed navy/violet brand palette.
12. [ ] Consolidate the two theme context implementations into one authoritative provider.
13. [ ] Decide whether light/system themes remain supported; if yes, test every route, component, modal, editor, and chart in each mode.
14. [ ] Ensure there is only one visible theme control at each responsive breakpoint and it behaves consistently.
15. [ ] Remove hard-coded colors that bypass design tokens; establish shared colors, typography, spacing, radius, shadows, and elevation tokens.
16. [ ] Check text contrast, muted text, disabled states, focus states, and status badges.
17. [ ] Standardize cards, buttons, inputs, selects, tables, tabs, dialogs, dropdowns, tooltips, and empty states.
18. [ ] Fix inconsistent page widths, top spacing, content alignment, sticky headers, and footer placement.
19. [ ] Check desktop layouts at common laptop and large-monitor widths.
20. [ ] Check tablet layouts, including navigation collapse and two-column layouts.
21. [ ] Check mobile layouts, including menus, forms, tables, course reader, checkout, and admin pages.
22. [ ] Eliminate horizontal overflow, clipped content, overlapping controls, and inaccessible popovers.
23. [ ] Add consistent loading skeletons, progress indicators, empty states, success messages, and actionable error states.
24. [ ] Verify keyboard navigation, visible focus, semantic headings, form labels, alt text, and screen-reader names.
25. [x] Replaced raw image usage with Next.js Image, configured explicit remote hosts, and removed lint suppressions. Image-host coverage and production image loading still require post-deploy browser checks.

## C. Navigation and account experience

26. [ ] Verify public navigation for signed-out, student, creator/instructor, and administrator roles.
27. [ ] Verify the correct dashboard destination and role-specific navigation for each role.
28. [ ] Verify active navigation state, mobile menu open/close, Escape handling, and route-change menu closing.
29. [ ] Ensure restricted admin routes cannot be accessed by changing the URL or calling the API directly.
30. [ ] Ensure account pages redirect safely when signed out and return users to the intended destination after login.
31. [x] Local logout clears HttpOnly cookies via the same-origin BFF route, clears in-memory access/profile state, and revokes the refresh session. Cross-browser interactive checks remain.
32. [ ] Verify browser back/forward navigation and page refresh on nested routes.

## D. Authentication, accounts, and security

33. [ ] Test registration with valid data, invalid data, duplicate email, weak password, and server/network failure.
34. [ ] Test login, wrong password, inactive account, unverified account, and locked/disabled account behavior.
35. [ ] Verify email verification and password reset flows end to end.
36. [x] Set the local backend access-token default to 60 minutes; production Render variables still need to be updated during coordinated deployment.
37. [x] New sessions store access/refresh tokens in HttpOnly cookies; access is held in memory. Legacy token migration remains, and a full browser XSS/session review remains.
38. [x] Tested local refresh rotation, replay rejection, password-change revocation, account-deletion revocation, logout, and server-side session renewal. Multi-tab race testing remains.
39. [ ] Verify password hashing parameters and password policy; never return password hashes or secrets in API responses.
40. [ ] Verify role-based access control on every admin, creator, student, order, download, and course endpoint.
41. [ ] Verify CORS uses the configured trusted production origins instead of a wildcard.
42. [ ] Add/verify rate limits for login, registration, password reset, AI endpoints, and other abuse-prone routes.
43. [x] Same-origin BFF session/refresh/logout routes require a matching Origin host and protocol; missing or cross-origin Origin is rejected. Browser-level CSRF testing remains.
44. [ ] Verify input validation, output encoding, SQL injection resistance, XSS protections, and file-upload validation.
45. [ ] Verify secrets are only in host environment variables; rotate any credential ever committed or exposed.
46. [ ] Verify security headers, HTTPS-only cookies, HSTS, CSP, and safe error responses.
47. [ ] Verify account profile updates, avatar upload, password change, account deletion/deactivation, and session invalidation.
48. [ ] Verify privacy controls and data export/deletion requirements appropriate to the platform.

## E. Student / learner journey

49. [ ] Test a brand-new student from landing page through registration, verification, login, and first dashboard visit.
50. [ ] Test returning student login, session restoration, refresh, logout, and re-login.
51. [ ] Ensure the student dashboard shows correct enrolled courses, progress, recent activity, and useful next actions.
52. [ ] Ensure students can browse the course catalogue without accidental access to paid/restricted lessons.
53. [ ] Verify course detail page information: outcomes, prerequisites, level, duration, instructor, syllabus, price, and access rules.
54. [ ] Verify enrollment and access rules for free, paid, preview, and unpublished courses.
55. [ ] Verify lesson navigation, previous/next lesson, module expansion, bookmarks, and resume position.
56. [ ] Verify Markdown rendering, headings, lists, tables, images, links, code blocks, and embedded media.
57. [ ] Verify code examples and supported language runners work safely and consistently.
58. [ ] Verify lesson activities, quizzes, multiple choice, true/false, short answers, hints, explanations, and scoring.
59. [ ] Verify exercise submissions are saved, linked to the correct user/lesson, and visible to authorized reviewers.
60. [ ] Verify progress updates only under the intended completion rules and remains correct across devices.
61. [ ] Verify course completion, certificates, certificate validation, and downloadable/shareable certificate output.
62. [ ] Verify saved courses/bookmarks, course history, and account course list.
63. [ ] Verify students receive clear feedback when access is denied, a lesson is unavailable, or a network request fails.

## F. Course authoring, content, and delivery

64. [ ] Make GitHub course content the documented source of truth and define the canonical folder/manifest format.
65. [ ] Validate every course manifest before import: unique IDs/slugs, module order, lesson order, required fields, and references.
66. [ ] Make all course import scripts idempotent: repeated runs must update safely without duplicate courses, modules, lessons, or assessments.
67. [ ] Add a dry-run/diff mode and a recoverable backup before every production import.
68. [ ] Verify each GitHub Actions workflow uses the intended API URL, correct secret, and least-privilege permissions.
69. [ ] Verify workflow failures are visible and never silently leave a half-imported course.
70. [ ] Verify the workflow publishes only after content counts and lesson contents have been checked.
71. [ ] Reconcile GitHub files with the live PostgreSQL catalogue; confirm every expected module and lesson exists exactly once.
72. [ ] Fix the previously reported missing/old Modules 3–5 issue if it still exists in the live Web Development course.
73. [ ] Connect module-level assessments to the correct modules and student progress model.
74. [ ] Decide and implement lesson attachments/resources and module/course subscription access if these remain required.
75. [ ] Verify free previews, paid access, draft/published/archived states, prerequisites, and course visibility.
76. [ ] Verify lesson editor preview matches the actual student reader, including tables and code formatting.
77. [ ] Verify course editing, reorder, duplicate, delete/archive, publish/unpublish, and rollback behavior.
78. [ ] Verify lesson resource uploads, file type/size limits, access permissions, and persistent storage.
79. [ ] Ensure course content is beginner-friendly, accurate, complete, consistently structured, and has no empty/placeholder lessons.
80. [ ] Add course catalogue quality checks for duplicates, broken covers, invalid durations, empty modules, and missing lesson content.

## G. Marketplace, orders, payments, and downloads

81. [ ] Verify marketplace categories, search, filters, sorting, pagination, and empty states.
82. [ ] Verify product detail pages, galleries, descriptions, demos, technology tags, packages, and licensing terms.
83. [ ] Verify product creation/editing, image uploads, downloadable files, package management, and publication controls.
84. [ ] Confirm the checkout/payment provider and supported countries/currencies; do not represent an order as paid without verified payment confirmation.
85. [ ] Test successful payment, declined payment, cancelled checkout, duplicate callback, delayed callback, and retry behavior.
86. [ ] Verify order totals, discounts/tax if applicable, currency precision, order ownership, and immutable order history.
87. [ ] Verify order statuses transition legally and are auditable by administrators.
88. [ ] Verify paid users receive access only to the purchased product/package.
89. [ ] Verify download tokens are expiring, single-use where intended, unguessable, user/order-bound, and revoked appropriately.
90. [ ] Verify path traversal, unauthorized file access, direct storage URLs, and large-file behavior are blocked safely.
91. [ ] Ensure product files and avatars survive deployments using persistent storage and a tested backup/restore procedure.
92. [ ] Verify refund/cancellation handling, refund policy text, and entitlement revocation/retention rules.

## H. Build workspace, playground, and AI tools

93. [ ] Test the Build landing page, project creation, project listing, save/resume, rename, and delete/archive.
94. [ ] Verify the playground supports the advertised languages and that each editor/run/clear/reset flow works.
95. [ ] Verify Python/Pyodide worker startup, timeout cleanup, memory/resource limits, and repeated runs.
96. [ ] Verify generated code is never executed on the API server without an explicit sandboxed execution design.
97. [ ] Verify AI build requests validate inputs, enforce quotas, handle provider errors, and return understandable statuses.
98. [ ] Verify AI provider configuration is administrator-only and provider credentials never reach the browser or student response.
99. [ ] Verify provider selection, free-model restrictions, fallback, rate-limit handling, timeout, and cost/usage accounting.
100. [ ] Verify queued build tasks survive process restart, retry safely, expose progress, and cannot run twice concurrently.
101. [ ] Document that AI autopilot currently writes source files but does not install dependencies, run generated code, migrate databases, or deploy projects unless those capabilities are explicitly implemented.
102. [ ] Verify users can inspect, edit, download, and recover generated project files.
103. [ ] Verify AI course preparation is separate from ordinary student-facing course delivery and all admin actions are permission-protected.

## I. Notifications and messaging

104. [ ] Verify notification creation for registration/security events, course activity, orders/payments, downloads, messages, and admin broadcasts.
105. [ ] Verify notifications are delivered only to the intended user or intended broadcast audience.
106. [ ] Verify unread badge count, polling/refresh behavior, focus refresh, and no duplicate notifications.
107. [ ] Verify open, mark-read, mark-all-read, dismiss/delete, and notification history.
108. [ ] Verify notification links route to the correct destination for students and administrators.
109. [ ] Verify notification failures do not break navigation or block the rest of the app.
110. [ ] Decide whether email notifications are required; if so, implement verified delivery, templates, preferences, and unsubscribe controls.
111. [ ] Verify messaging inbox, compose, reply, read state, admin responses, access control, and abuse/spam handling.

## J. Administration and platform operations

112. [ ] Verify the admin dashboard metrics are computed from real database records and have clear date ranges.
113. [ ] Verify user search, filters, role assignment, activation/deactivation, and safe account actions.
114. [ ] Verify course, module, lesson, assessment, submission, category, and instructor-application management.
115. [ ] Verify product, package, category, order, refund, and download administration.
116. [ ] Verify admin notifications and broadcasts, including preview and audience selection before sending.
117. [ ] Verify platform settings are persisted, validated, audited, and applied consistently.
118. [ ] Add audit logs for sensitive admin actions, role changes, content publication, payment/order changes, and provider configuration.
119. [ ] Verify dangerous admin actions require confirmation and have recovery/rollback where possible.
120. [ ] Verify admin pages are responsive and usable on smaller screens.

## K. Backend, database, and API quality

121. [ ] Review every API route for authentication, authorization, ownership checks, validation, and consistent response schemas.
122. [ ] Review all database foreign keys, unique constraints, indexes, cascade rules, soft deletion, and transaction boundaries.
123. [ ] Verify Alembic migration history has one head, applies cleanly to a fresh database, and upgrades the production schema safely.
124. [ ] Test migrations against a production-like database backup before deployment; never experiment against the only live database.
125. [ ] Add pagination and bounded query sizes to list endpoints; prevent N+1 queries and unbounded response payloads.
126. [ ] Verify database connection pooling, timeouts, retry behavior, and graceful handling of database outages.
127. [ ] Verify timestamps are stored consistently in UTC and displayed in the user's local timezone.
128. [ ] Verify file storage paths, MIME validation, size limits, cleanup jobs, and persistent volume mounts.
129. [ ] Verify API health checks include the dependencies needed for a real readiness signal, not just process liveness.
130. [ ] Verify structured logs, request IDs, useful error messages, and no secrets or personal data in logs.
131. [ ] Review the wildcard CORS configuration and use the configured allowlist for each environment.
132. [ ] Review the very long default access-token lifetime and browser token storage before public launch.

## L. Testing, deployment, monitoring, and release

133. [ ] Capture the full current pytest failure/error report and fix all failures; do not accept a partially green test run.
134. [ ] Add tests for all critical student, admin, course, marketplace, order, notification, and download journeys.
135. [ ] Add frontend component/integration tests for forms, navigation, role-based UI, theme, and error states.
136. [ ] Add end-to-end browser tests for registration → login → enroll → learn → submit → complete → certificate.
137. [ ] Add end-to-end tests for product browse → checkout/payment → order → authorized download.
138. [ ] Keep lint warnings at zero or document justified exceptions; current lint has 65 warnings and no lint errors.
139. [ ] Run TypeScript type checking and production Next.js build on every release.
140. [ ] Verify Vercel builds the intended branch and uses the correct public API base at build time.
141. [ ] Verify Render deploys the intended backend commit, runs migrations, and uses the correct production environment variables.
142. [ ] Add/verify deployment health checks and rollback instructions for both services.
143. [ ] Verify production API health, OpenAPI route registration, CORS, and frontend-to-backend requests after every deployment.
144. [ ] Verify persistent uploads, database backups, restore drills, retention, and disaster recovery.
145. [ ] Add uptime/error monitoring, deployment alerts, database capacity alerts, and AI provider failure visibility.
146. [ ] Measure page load, catalogue response, course reader responsiveness, image weight, and mobile performance.
147. [ ] Verify there are no browser console errors, failed network requests, hydration warnings, or broken assets on key routes.
148. [ ] Run a complete role-based production smoke test using safe test accounts and test products, never real customer payment details.
149. [ ] Review privacy policy, terms, refund policy, licensing, support contact, and data handling against the actual features.
150. [ ] Create a release checklist and sign-off record; mark ibrant production-ready only after all P0/P1 items pass in production.

---

## Recommended execution order

**Phase 1 — Release blockers:** authentication/token security, CORS, production API connectivity, migrations, storage durability, test failures, role/ownership checks, payment/download correctness.

**Phase 2 — Core user journeys:** registration/login, student dashboard, course catalogue/reader/progress/assessments, marketplace/checkout/orders, notifications, admin operations.

**Phase 3 — Product experience:** dark theme consistency, responsive UI, navigation, empty/loading/error states, accessibility, content quality, performance.

**Phase 4 — Advanced capabilities:** AI provider pool, build task reliability, playground sandboxing, email notifications, analytics, monitoring, backup/restore drills.

**Definition of done:** every critical journey is tested from the browser through the API to PostgreSQL; all automated checks pass; no unresolved critical security issue remains; Vercel and Render production deployments are verified; and the changes are committed to GitHub with a clear release record.
