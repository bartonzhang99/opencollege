// Stands in for Resend's API. GET /last?to=<email> returns the newest email sent to that address.
import { createServer } from "node:http";

const lastEmail = new Map();

createServer((request, response) => {
  const url = new URL(request.url ?? "/", "http://localhost");
  const answer = (status, body) => {
    response.writeHead(status, { "content-type": "application/json" });
    response.end(JSON.stringify(body));
  };
  if (request.method !== "POST") {
    const email = lastEmail.get(url.searchParams.get("to"));
    answer(url.pathname === "/last" && !email ? 404 : 200, email ?? {});
    return;
  }
  let text = "";
  request.on("data", (chunk) => (text += chunk));
  request.on("end", () => {
    const email = JSON.parse(text);
    lastEmail.set(email.to[0], email);
    answer(200, { id: "email-1" });
  });
}).listen(8025);
