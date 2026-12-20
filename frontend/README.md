# Online Code Judge v2 — Frontend

Next.js (App Router) + TypeScript + Tailwind CSS frontend with a Monaco code editor.

## Pages
- `/` landing · `/login` · `/register` · `/admin/login`
- `/dashboard` student progress and recent submissions
- `/problems` searchable, filterable problem list
- `/problems/[id]` split-screen solver: statement, Monaco editor (Python/C++/Java starter code), Run public tests, Submit for hidden-test verdict, localStorage autosave
- `/teacher` create-problem form + student submissions
- `/admin` users, judge queue, platform settings

## Run locally
```bash
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8000
npm install
npm run dev                  # http://localhost:3000
```

## API integration
`src/lib/api.ts` calls `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`) and sends the JWT from
`localStorage` (`ocj_token`) as a Bearer token. Expected endpoints: `POST /auth/login`,
`POST /auth/register`, `GET /problems`, `GET /problems/:id`, `POST /problems/:id/run`,
`POST /problems/:id/submit`, `GET /submissions/me`, `GET /submissions`, `POST /problems`,
`GET /admin/users`, `GET /admin/queue`.

If the backend is unreachable the UI falls back to clearly labelled **demo mode** with sample data and
locally simulated verdicts, so the interface can be reviewed without the API running.

## Docker
```bash
docker build -t ocj-frontend --build-arg NEXT_PUBLIC_API_URL=http://localhost:8000 .
docker run -p 3000:3000 ocj-frontend
```
Multi-stage build, standalone output, runs as a non-root user.
