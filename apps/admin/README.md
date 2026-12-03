# CricPulse AI — Admin Console (`apps/admin`)

The role-protected RBAC Admin Console is unified directly into the Next.js workspace at `/admin` (`apps/web/src/app/admin/page.tsx`) backed by `require_admin` FastAPI middleware (`/api/v1/admin/*`) so you can deploy a single `$0` Vercel frontend without paying for two separate frontend hosting instances, while retaining strict `403 Forbidden` RBAC isolation against non-admin accounts.
