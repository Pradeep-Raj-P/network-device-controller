# Network Device Controller

The React dashboard uses the controller API through the Vite `/api` proxy.
From this directory, run `npm ci` and `npm run dev`; the local proxy targets
`http://127.0.0.1:8000` by default. Set `VITE_API_PROXY_TARGET` to use another
controller URL. Docker Compose starts the dashboard at `http://localhost:5173`.

Run `npm test`, `npm run lint`, and `npm run build` for frontend checks.
