# ibrant Release and Rollback Runbook

**Services:** Vercel frontend (ibrant.vercel.app) and Render API (ibrant-api.onrender.com)
**Repository:** ibrahim-talib-ds/zorvi, branch main
**Current release state:** local working tree only; no commit, push, or production deployment has been performed.

## 1. Release gates

Do not deploy until all of the following are true:

- Backend full test suite passes with exit code 0.
- Frontend npx tsc --noEmit, npm run lint, and npm run build pass.
- Local backend and frontend smoke checks pass.
- Render and Vercel production environment values have been reviewed without printing secrets.
- A current PostgreSQL backup has completed and the restore point is recorded.
- Both service deployments point to the same approved source revision.

This release changes the authentication protocol on both services. Deploying only one side is not compatible.

## 2. Changes requiring coordinated deployment

The new authentication flow:
- Returns a short-lived, single-use OAuth exchange code instead of access and refresh tokens in the callback URL.
- Requires OAuth state cookies and verified provider email addresses.
- Uses 60-minute access tokens and 30-day rotating refresh tokens.
- Stores refresh and access tokens in HttpOnly, SameSite=Lax cookies on the frontend origin.
- Keeps the short-lived access token in browser memory only; the refresh token is not stored in localStorage.
- Adds Next.js session, refresh, and logout endpoints and refreshes the session before server-rendered pages need an expired access cookie.
- Revokes existing refresh sessions after password changes and account deletion.

Compatibility warning: the new frontend expects the backend /auth/exchange endpoint and new OAuth callback behavior. The new backend redirects with code, not token query parameters. Roll back frontend and backend together.

No new database column or Alembic migration is intended for these authentication changes; the short-lived OAuth code digest reuses the existing refresh-token table. Verify this against the migration state immediately before release.

## 3. Pre-deployment backup and release record

1. In Render, create or verify a managed PostgreSQL backup/snapshot. Record its timestamp and backup identifier. Do not run a production migration without this.
2. Record the current Render backend deployment ID and the currently running Git commit.
3. Record the current Vercel production deployment ID and its source commit.
4. Record the current Alembic revision using the backend's configured production database in a safe administrative session.
5. Confirm uploaded-file storage and Supabase storage are available. Database backups do not automatically prove uploaded files are backed up.
6. Confirm the production OAuth redirect URIs still point to the backend callback routes and that provider secrets exist only in Render environment variables.
7. Do not print or paste secret values into terminal logs, commits, issue comments, or this runbook.

## 4. Coordinated deployment order

1. Deploy the backend revision to Render.
2. Wait for Render health checks to pass. Verify /health, /openapi.json, login/refresh endpoints, CORS, and logs.
3. Deploy the matching frontend revision to Vercel.
4. Verify the frontend and API both serve the approved commit/revision.
5. Verify the production OAuth provider redirect/callback settings are compatible with the new flow before enabling OAuth sign-in.
6. Run the smoke test checklist below using dedicated test accounts. Do not use real customers' credentials or payment details.
7. Monitor Render and Vercel logs and error rates after the rollout.

Do not deploy the frontend before the backend supporting the exchange endpoint is live. Keep both deployments available for immediate rollback.

## 5. Post-deployment smoke checks

Public routes:
- Homepage, login, registration, course catalogue, and marketplace return successfully.
- Browser console has no hydration errors, failed image requests, or uncaught exceptions.
- API health returns HTTP 200 and database connectivity is reported healthy.

Student:
- Register a new student; verify the account receives only the student role.
- Log in and verify the browser receives HttpOnly access and refresh cookies.
- Verify localStorage does not contain access or refresh tokens.
- Refresh the page and open a nested account route directly.
- Enroll in a free course, open a lesson, submit an activity, and verify progress.
- Change the password; confirm the current browser remains signed in and an older refresh token from another session is rejected.
- Log out; confirm session cookies are cleared and the old refresh token cannot be reused.

Admin:
- Log in with an existing administrator account and verify the admin dashboard and normal admin actions.
- Log in as a student and try both an admin page URL and an admin API endpoint. Both must deny access.
- Verify no user can read or modify another user's account, orders, lessons, or downloads by changing IDs.

OAuth:
- Verify Google and GitHub sign-in only with verified provider email addresses.
- Check state mismatch and replayed/expired exchange codes are rejected.
- Confirm no access or refresh token appears in a callback URL, referrer, or server log.

Marketplace:
- Confirm category filtering, product detail, download entitlements, and order ownership.
- Do not run a live payment; use provider test mode only.

## 6. Rollback triggers

Start rollback if any of these occur:
- Login or refresh failure affecting multiple users.
- OAuth callback/exchange failure or leaked token query parameters.
- Students cannot enroll, access lessons, or persist progress.
- Administrators lose access or students can call admin operations.
- Sustained 5xx errors, database connectivity failures, or repeated process restarts.
- Broken product/download entitlement checks or unauthorized downloads.

## 7. Rollback procedure

1. Stop further deployment activity and record the time and symptoms.
2. Roll back the Vercel frontend to the last known-good deployment.
3. Roll back the Render backend to the matching last known-good deployment. The two services must use the same authentication protocol version.
4. Verify the previous frontend and backend health, login, refresh, student lesson access, admin role restrictions, and logout.
5. Do not delete or downgrade database objects unless the deployed revision introduced a migration that requires it and the recovery plan has been reviewed.
6. If data corruption occurred, stop writes and restore the database from the verified backup using the provider's recovery procedure. A restore can lose writes made after the backup; communicate this explicitly before proceeding.
7. Check the file-storage provider separately; restoring PostgreSQL does not restore object storage.
8. Capture logs, deployment IDs, source commit IDs, and a short incident report before attempting another release.

## 8. Operational caveats and unresolved release blockers

- Render's production environment variables are separate from the local .env. The local 60-minute/30-day settings do not change production until the Render variables are updated.
- OAuth provider secrets and redirect URI settings must be confirmed in Render and the provider consoles.
- Rate limiting, email verification/password reset, and full browser end-to-end test automation still require dedicated work and verification.
- Local avatar fallback storage is not equivalent to durable production object storage. Production uploads must use the configured persistent/cloud storage path and be backed up separately.
- This release has not been deployed. Do not mark production ready until the coordinated deployment and all smoke tests above have passed.
