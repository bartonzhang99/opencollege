# Deploy the $0 POC

This is a free proof-of-concept path: Render Free for the FastAPI service, Vercel Hobby for the Next.js app. SQLite works with no database account. Neon Free and an OpenAI key are optional.

## 1. Deploy the API on Render Free

1. Push this repository to GitHub.
2. In Render, choose **New > Blueprint** and select the repo. Render reads [`render.yaml`](./render.yaml).
3. Confirm the service plan is **Free**, runtime is Docker, the health check path is `/health`, and the Docker context is the repository root so the image can copy `data/`.
4. Set environment variables:
   - `CORS_ORIGINS`: comma-separated browser origins, for example `http://localhost:3000,https://your-app.vercel.app`
   - `DATABASE_URL`: leave unset for SQLite, or paste a Neon URL later
   - `OPENAI_API_KEY`: leave unset to keep the grounded counselor
   - `JWT_SECRET`: generated automatically by the Blueprint (`generateValue: true`). Keep this value stable so signed-in sessions survive restarts.
   - `GOOGLE_CLIENT_ID`: leave unset to disable Google Sign-In, or paste the Google Cloud OAuth Web client ID.
   - `RESEND_API_KEY` and `EMAIL_FROM`: leave unset to turn off email, or see step 4. Without them, accounts work, but nobody can confirm an email or reset a password.
   - `EMAIL_LOG_WITHOUT_KEY`: never set this on a server. It prints reset codes to the log.
5. Deploy. Copy the service URL, for example `https://opencollege-api.onrender.com`.
6. Check `https://opencollege-api.onrender.com/health`. It should return `{"status":"ok",...}` quickly.

Render injects `PORT`. The container binds `0.0.0.0` and falls back to SQLite when `DATABASE_URL` is unset. Free instances sleep after idle time, so the first request after a pause can take longer.

## 2. Deploy the web app on Vercel Hobby

1. In Vercel, import the same repo.
2. Set **Root Directory** to `apps/web`.
3. Keep **Include source files outside of the Root Directory** enabled so the `packages/*` workspace libraries are available.
4. Framework preset: Next.js. The install and build commands come from [`apps/web/vercel.json`](./apps/web/vercel.json).
5. Add environment variable `NEXT_PUBLIC_API_URL` = the Render URL from step 1, with no trailing slash.
6. Optional: add `NEXT_PUBLIC_GOOGLE_CLIENT_ID` with the same Google OAuth Web client ID as Render `GOOGLE_CLIENT_ID`. In Google Cloud Console, add authorized JavaScript origins for `http://localhost:3000` and the Vercel URL. Leave this unset to hide Continue with Google.
7. Deploy. Copy the Vercel URL.
8. Update Render `CORS_ORIGINS` so it includes the real Vercel origin, then redeploy or restart the API.

Local templates: [`apps/api/.env.example`](./apps/api/.env.example) and [`apps/web/.env.example`](./apps/web/.env.example).

## 3. Optional Neon Free and OpenAI

1. Create a Neon Free project and copy the connection string.
2. On Render, set `DATABASE_URL` to that string. `postgres://` and `postgresql://` URLs are accepted; the API switches them to asyncpg and enables SSL for Neon.
3. Optionally set `OPENAI_API_KEY` to enable the live counselor. Without a key, answers stay grounded in the knowledge base.

SQLite on Render Free is ephemeral: a restart reseeds the catalog. Use Neon when you want the database to survive deploys.

## 4. Email with Resend

Email confirmation and password reset send a 8-digit code.

1. Create a [Resend](https://resend.com) account, and add a domain that you own. A `vercel.app` address can't send email.
2. Add the DNS records that Resend shows, and wait until the domain is verified.
3. Create an API key that may only send email. On Render, set it as `RESEND_API_KEY`.
4. Set `EMAIL_FROM` to an address on that domain, for example `OpenCollege <hello@example.com>`.
5. Create test accounts with QQ and 163 addresses, and check that the codes arrive. These providers filter foreign senders strictly.
6. Check that visitors can't fake their address, which the email limit relies on. Run `curl -i -H "CF-Connecting-IP: 1.2.3.4" https://opencollege-api.onrender.com/health` with your own URL. Cloudflare, which sits in front of Render, should refuse it with an error page. If you get `{"status":"ok"}` instead, clear `CLIENT_IP_HEADER` on Render. All visitors then share one limit, so raise it.
