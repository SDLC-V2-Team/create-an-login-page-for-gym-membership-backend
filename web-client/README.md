# Gym Web Client

Single-page application (SPA) serving the gym membership **login form** and
redirecting authenticated members to the dashboard.

## Stack

- **React 18** + **TypeScript**
- **Vite** dev server / bundler
- **react-router-dom** for routing and route guards

## Configuration

Copy `.env.example` to `.env` and set the Authentication Service URL:

```bash
VITE_AUTH_API_URL=http://localhost:8000
```

## Local development

```bash
npm install
npm run dev      # http://localhost:5173
```

## Production build

```bash
npm run build    # outputs to dist/
npm run preview  # serve the production build locally
```

## Docker

```bash
docker build -t gym-web-client .
docker run -p 8080:80 gym-web-client
```
