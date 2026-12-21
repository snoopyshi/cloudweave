import "@testing-library/jest-dom";
import { vi } from "vitest";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/api/batches") && !url.match(/\/api\/batches\/\d+/)) {
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/api/albums") && !url.match(/\/api\/albums\/\d+/)) {
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(JSON.stringify({ detail: "unmocked" }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      });
    })
  );
});
