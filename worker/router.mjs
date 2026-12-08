export default {
  async fetch(request, env) {
    const {pathname} = new URL(request.url);
    if (pathname === "/api/feedback/readiness") {
      return Response.json({ready:Boolean(env.GITHUB_ISSUES_TOKEN && request.headers.get("oai-authenticated-user-id"))},
        {headers:{"Cache-Control":"private, no-store"}});
    }
    if (pathname === "/api/feedback") return feedback(request, env, titles);
    if (request.method !== "HEAD" && request.method !== "GET") return new Response(null, {status:405});
    const asset = assets[pathname === "/" ? "/index.html" : pathname];
    if (!Array.isArray(asset)) return new Response("Not found", {status:404});
    const [type, compressed, encoded] = asset;
    const headers = {"Content-Type":type, "X-Content-Type-Options":"nosniff"};
    if (pathname.startsWith("/review/")) {
      headers["Content-Security-Policy"] = "frame-ancestors 'self' https://darbotlm.github.io";
      headers["Referrer-Policy"] = "no-referrer";
    }
    if (request.method === "HEAD") return new Response(null, {headers});
    const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
    const body = compressed ? new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip")) : bytes;
    return new Response(body, {headers});
  }
};
