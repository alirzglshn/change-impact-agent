import { readFileSync, readdirSync } from "node:fs";
import { createServer, request } from "node:http";
import { extname } from "node:path";

const location = new URL("./dist/", import.meta.url);
const assets = new Map();
const contentTypes = {
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
};
for (const file of readdirSync(new URL("assets/", location))) {
  const type = contentTypes[extname(file)];
  if (type) {
    const path = "/assets/" + file;
    assets.set(path, {
      type,
      data: readFileSync(new URL("." + path, location)),
    });
  }
}
const index = readFileSync(new URL("index.html", location));
const forwarded = [
  "accept",
  "content-length",
  "content-type",
  "cookie",
  "host",
  "idempotency-key",
  "last-event-id",
  "origin",
  "sec-fetch-site",
];
const returned = [
  "allow",
  "cache-control",
  "content-length",
  "content-type",
  "location",
  "set-cookie",
  "x-request-id",
];

function selected(headers, names) {
  return Object.fromEntries(
    names
      .filter((name) => headers[name] !== undefined)
      .map((name) => [name, headers[name]]),
  );
}

function reject(res, status, code, message) {
  res.writeHead(status, { "Content-Type": "application/json" });
  res.end(JSON.stringify({ error: { code, message } }));
}

function proxy(req, res) {
  if (
    req.headers["transfer-encoding"] ||
    Number(req.headers["content-length"]) > 16 * 1024
  ) {
    reject(res, 413, "request_too_large", "The request exceeds 16 KiB.");
    return;
  }
  const upstream = request(
    {
      hostname: "api",
      port: 8000,
      path: req.url,
      method: req.method,
      headers: selected(req.headers, forwarded),
      timeout: 60000,
    },
    (reply) => {
      res.writeHead(reply.statusCode, selected(reply.headers, returned));
      reply.on("error", () => res.destroy());
      reply.pipe(res);
    },
  );
  upstream.on("timeout", () => upstream.destroy());
  upstream.on("error", () => {
    if (res.headersSent) res.destroy();
    else reject(res, 502, "api_unavailable", "The API is unavailable.");
  });
  res.on("close", () => {
    if (!res.writableFinished) upstream.destroy();
  });
  req.on("error", () => upstream.destroy());
  req.pipe(upstream);
}

createServer((req, res) => {
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader("Referrer-Policy", "no-referrer");
  res.setHeader(
    "Content-Security-Policy",
    "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
  );
  if (!req.url?.startsWith("/") || req.url.startsWith("//")) {
    reject(res, 400, "invalid_target", "Invalid request target.");
    return;
  }
  const path = req.url.split("?", 1)[0];
  if (path.startsWith("/api/v1/")) {
    proxy(req, res);
    return;
  }
  if (req.method !== "GET" && req.method !== "HEAD") {
    reject(res, 405, "method_not_allowed", "Only GET and HEAD are supported.");
    return;
  }
  if (path === "/health") {
    res.writeHead(200, { "Content-Type": "text/plain" });
    res.end(req.method === "HEAD" ? undefined : "ok");
    return;
  }
  const asset = assets.get(path);
  if (!asset && path.startsWith("/assets/")) {
    reject(res, 404, "not_found", "Static asset not found.");
    return;
  }
  res.writeHead(200, {
    "Content-Type": asset?.type ?? "text/html; charset=utf-8",
    "Cache-Control": asset ? "public, max-age=31536000, immutable" : "no-cache",
  });
  res.end(req.method === "HEAD" ? undefined : (asset?.data ?? index));
}).listen(3000, "0.0.0.0");
