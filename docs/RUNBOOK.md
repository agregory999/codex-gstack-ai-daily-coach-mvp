# Operations Runbook

## Admin Endpoints (planned)

- POST /admin/lesson/generate
- POST /admin/lesson/validate
- POST /admin/lesson/publish
- POST /admin/lesson/rollback
- POST /admin/lesson/regenerate
- GET /lesson/current
- GET /lesson/current/payload
- GET /lesson/current/markdown

## Validation Guardrails

- Duplicate lesson-step detection blocks validation.
- URL syntax validation runs for deep-dive and provenance links.
- Optional remote link checks when `VALIDATE_REMOTE_LINKS=true`.

## OCI Security Baseline

- Service principal/API key scoped to lesson prefixes only
- Explicit deny outside managed namespace
- Rotation interval documented and enforced

### Least-Privilege Policy Shape (hackathon baseline)

Use a dedicated group/user for the admin API profile and scope to this bucket only.

```text
Allow group ai-daily-coach-admins to manage objects in compartment <compartment-name> where target.bucket.name='hackathon-ai-daily-lesson'
Allow group ai-daily-coach-admins to read buckets in compartment <compartment-name> where target.bucket.name='hackathon-ai-daily-lesson'
```

Operational constraint: only write object names under `published/` and `drafts/` prefixes from app code.

### API Key Rotation

1. Create new key pair for `ANDGRE-5678`-mapped OCI user.
2. Upload new public key in OCI IAM user API keys.
3. Update local `~/.oci/config` profile and private key path.
4. Validate with one `oci os object put` dry run.
5. Remove old API key from OCI IAM.

Recommended cadence: every 30 days during active hackathon iteration, then every 90 days.

## Hackathon PAR Flow

1. Admin API publishes objects to bucket path `published/` using OCI CLI profile auth.
2. Extension reads from PAR URL:
   - `published/manifest.json`
   - `published/<lesson-id>.json`
3. Extension random-history feature requires PAR object listing on:
   - `published/history/`
4. Publish path must continue writing immutable history records in:
   - `published/history/<timestamp>-<lesson-id>.json`
5. To enable OCI upload from API:
   - set `OCI_UPLOAD_ENABLED=true`
   - set `OCI_PROFILE`, `OCI_NAMESPACE`, `OCI_BUCKET`, `OCI_PUBLISHED_PREFIX`
