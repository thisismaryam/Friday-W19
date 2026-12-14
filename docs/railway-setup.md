# Railway setup, click by click

Names in Railway's screens may differ a little.

1. **Neon** (neon.com): make two databases, one for staging and one for production. Copy both connection strings.
2. **Railway** (railway.com): sign in with GitHub, then open railway.com/verify.
3. New project, **Empty project**. Add two **Empty services**: `friday-staging` and `friday-production`.
4. In each service, **Variables**:

   | Name | staging | production |
   |---|---|---|
   | FRIDAY_ENV | staging | production |
   | DATABASE_URL | staging's Neon string | production's Neon string |
   | MODEL_BASE_URL, MODEL_API_KEY, FRIDAY_MODEL | your model | your model |
   | FRIDAY_INVITE | an invite code you make up | a different one |
   | FRIDAY_VERIFIER_KEY | your Converge test key | your Converge test key |
   | PORT | 8000 | 8000 |

5. In each service, Settings, Networking, **Generate Domain** (port 8000).
6. Project settings, **Tokens**: make a token for the project's environment.
7. **GitHub**, repo Settings, Environments: make `staging` and `production`. In each:
   secret `RAILWAY_TOKEN`, variables `RAILWAY_SERVICE_ID` (that service's ID) and `APP_URL` (its https address,
   no slash at the end).
8. Repo Settings, Secrets and variables, Actions: secret `MODEL_API_KEY`, variables `MODEL_BASE_URL`, `FRIDAY_MODEL`.
9. Push to `main`. The first run builds the image. ghcr.io makes it private, so Railway cannot pull it yet:
   your GitHub profile, Packages, friday-w19, Package settings, change visibility to **Public**. Then run the
   workflow again.
10. Copy the two digest lines from the run's summary into `docs/deploys.md`.
11. Back on Converge, change the live link to production's Railway address.
