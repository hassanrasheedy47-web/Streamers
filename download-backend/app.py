import ipaddress
import os
import socket
from urllib.parse import urlparse, urljoin

import requests
from flask import Flask, Response, jsonify, request, stream_with_context

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


def allowed_hosts():
    return {h.strip().lower() for h in os.getenv("ALLOWED_MEDIA_HOSTS", "").split(",") if h.strip()}


def validate_url(url):
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Only HTTPS media URLs are accepted.")

    host = parsed.hostname.lower().rstrip(".")
    hosts = allowed_hosts()
    if not hosts or not any(host == item or host.endswith("." + item) for item in hosts):
        raise ValueError("This media host is not approved by the site owner.")

    try:
        addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except socket.gaierror:
        raise ValueError("The media host could not be reached.")

    for item in addresses:
        ip = ipaddress.ip_address(item[4][0])
        if not ip.is_global:
            raise ValueError("Private or local network addresses are not allowed.")
    return parsed


def safe_filename(value):
    value = "".join(c for c in str(value or "BADBOY-TV") if c.isalnum() or c in " -_.")
    value = value.strip(" .")[:100] or "BADBOY-TV"
    return value


@app.get("/health")
def health():
    return jsonify({"ok": True, "service": "BADBOY TV authorized downloads"})


@app.post("/api/download")
def download():
    expected_key = os.getenv("DOWNLOAD_API_KEY", "")
    supplied_key = request.headers.get("Authorization", "")
    if not expected_key or supplied_key != "Bearer " + expected_key:
        return jsonify({"error": "Download service is not configured or authorized."}), 401

    body = request.get_json(silent=True) or {}
    url = str(body.get("media_url", "")).strip()
    title = safe_filename(body.get("title"))

    try:
        validate_url(url)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    session = requests.Session()
    current = url
    upstream = None
    try:
        for _ in range(4):
            validate_url(current)
            upstream = session.get(
                current,
                stream=True,
                allow_redirects=False,
                timeout=(10, 30),
                headers={"User-Agent": "BADBOY-TV-Authorized-Download/1.0"},
            )
            if upstream.is_redirect:
                location = upstream.headers.get("Location")
                upstream.close()
                if not location:
                    return jsonify({"error": "The media host returned an invalid redirect."}), 502
                current = urljoin(current, location)
                continue
            break
        else:
            return jsonify({"error": "Too many redirects from the media host."}), 502

        if upstream.status_code != 200:
            status = upstream.status_code
            upstream.close()
            return jsonify({"error": "The media host did not provide a downloadable file.", "upstream_status": status}), 502

        content_type = upstream.headers.get("Content-Type", "").split(";")[0].lower()
        path = urlparse(current).path.lower()
        valid_extension = path.endswith((".mp4", ".m4v", ".mov", ".webm"))
        valid_type = content_type.startswith("video/") or content_type == "application/octet-stream"
        if not (valid_extension and valid_type):
            upstream.close()
            return jsonify({"error": "Only direct video files supplied for download are supported. Embed pages and playlists are not extracted."}), 415

        length = upstream.headers.get("Content-Length")
        if length and int(length) > 4 * 1024 * 1024 * 1024:
            upstream.close()
            return jsonify({"error": "The file is larger than the 4 GB service limit."}), 413

        extension = os.path.splitext(path)[1] or ".mp4"

        @stream_with_context
        def generate():
            try:
                for chunk in upstream.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        yield chunk
            finally:
                upstream.close()
                session.close()

        response = Response(generate(), content_type=content_type or "application/octet-stream")
        response.headers["Content-Disposition"] = f'attachment; filename="{title}{extension}"'
        response.headers["Cache-Control"] = "no-store"
        if length:
            response.headers["Content-Length"] = length
        return response
    except requests.RequestException:
        if upstream is not None:
            upstream.close()
        session.close()
        return jsonify({"error": "Could not retrieve the authorized media file from its host."}), 502


@app.after_request
def cors(response):
    origin = request.headers.get("Origin", "")
    allowed = {x.strip() for x in os.getenv("ALLOWED_ORIGINS", "").split(",") if x.strip()}
    if origin in allowed:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response


@app.route("/api/download", methods=["OPTIONS"])
def download_options():
    return ("", 204)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
