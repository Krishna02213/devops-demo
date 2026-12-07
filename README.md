# My Workspace

A simple website to save a name, optional email/details, and an optional PDF (up
to 5 MB). Saved entries appear on the page with a PDF download link.

## Run locally

```bash
cd /Users/Ayush/Desktop/DEVOPS_P1
python3 server.py
```

Open http://localhost:8080. Use Ctrl+C to stop. No packages need installing.
Open the site through the server, not by double-clicking index.html.
If port 8080 is busy, run `PORT=8082 python3 server.py` and open
http://localhost:8082.

## Files

- `index.html`, `styles.css`, `app.js`: website.
- `server.py`: Python server and database API.
- `data/app.sqlite3`: saved entries and actual PDF bytes, created automatically.

SQLite persists data across server restarts. Keep the `data` directory to keep
your entries; it is excluded from Git. Files are saved locally, with no AWS or S3
connection. This is a local learning demo with no login; it binds to localhost.
Docker, Helm, CI/CD and S3 will be added in later steps. A shared database and
file-storage design will be needed before scaling to multiple Kubernetes pods.
