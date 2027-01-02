# BADBOY TV download backend

This is a separate Python service for downloading **direct video files that the media host permits the user to download**. It does not extract hidden media URLs from embed pages, inspect third-party players, bypass DRM, or defeat provider restrictions.

## Deploy

Deploy this folder as a Python web service on a host that supports Flask/Gunicorn. Set these environment variables in the hosting dashboard:

- `DOWNLOAD_API_KEY`: a long random secret. Never put this secret in `index.html` or any public browser code.
- `ALLOWED_MEDIA_HOSTS`: comma-separated hostnames that you own or are explicitly authorized to use, for example `media.example.com`.
- `ALLOWED_ORIGINS`: `https://badboytv.vercel.app` (add any other exact trusted site origins if needed).

Install with `pip install -r requirements.txt` and run the Procfile command. Check `/health` after deployment.

## API

`POST /api/download`

Requires `Authorization: Bearer <DOWNLOAD_API_KEY>` and JSON:

```json
{
  "media_url": "https://media.example.com/video.mp4",
  "title": "My Video"
}
```

The backend accepts only HTTPS direct video files (.mp4, .m4v, .mov, .webm), checks the configured host allowlist and public DNS addresses, limits redirects, and streams the response as an attachment. Maximum declared file size: 4 GB.

## Important integration note

The API key must remain server-side. A static website must not embed it in browser JavaScript. BADBOY TV needs a trusted server-side integration (or authenticated user session) before the website can call this service safely. The current static Vercel site has not been connected to this backend, and no production download endpoint is configured yet.

Embed-page URLs are not direct media files. They will be rejected rather than scraped or converted into hidden stream URLs.
