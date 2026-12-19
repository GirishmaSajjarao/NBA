# FastAPI reference
The local API and production React assets share http://127.0.0.1:8020. See /docs for request schemas. Use a cookie-preserving client. Registration at POST /auth/register accepts name and password. POST /auth/login creates the HTTP-only session. GET /me returns the authenticated principal. POST /auth/logout revokes the session.

GET /samples and GET /versions list available synthetic names and owned revisions. POST /import accepts multipart workspace plus a file or sample. Include sheet as a zero-based index for workbooks. POST /document accepts workspace, version, file, size and overlap. POST /batch scores a file using the activated pipeline.

Send workspace and version in JSON to /overview and /project. Use /train with approved set to true and a validated objective. Poll POST /job/{id}. Request cooperative cancellation by adding ?cancel=true. An accepted candidate remains inactive. To activate it use POST /run with the candidate revision, op activate and approved true.

POST /run performs allowlisted operations. Mutations return a new version. Update the client selection before the next call. Supported operations include agents, index, search, decide, policy, review, ask, explain via shap, simulate, compare and monitor. A rollback copies the chosen snapshot. /report returns an execution ZIP or a selected latest QA export. GET /audit and restricted test execution require administrative privileges.

Earlier read-only /ask, /investigate and /predict routes remain protected companion interfaces. They do not write revisions. Prefer /run and /batch for durable results. An unknown revision returns 404 and missing authentication returns 401. Check error details for invalid configuration.

## 3.1 endpoints
Authenticated POST /guided/start creates a fresh synthetic workspace. POST /guided/step takes workspace, version, expected stage and explicit approval where applicable. POST /dossier?index=0 reads the selected decision. POST /provider/health sends a short probe only when configured. POST /plan takes workspace, version and goal with question, record index and consent. The result is a saved revision with the run trace. Review it through /project.
