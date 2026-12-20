import "@testing-library/jest-dom/vitest";
import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("redirects an unauthenticated visitor to sign in and reports invalid credentials", async () => {
  const fetch = vi.fn().mockImplementation(async (request: string) => {
    const message = request.endsWith("/login")
      ? "Username or password is incorrect."
      : "Sign in to continue.";
    return new Response(JSON.stringify({ error: { message } }), {
      status: 401,
    });
  });
  vi.stubGlobal("fetch", fetch);

  render(
    <MemoryRouter initialEntries={["/jobs"]}>
      <App />
    </MemoryRouter>,
  );
  expect(await screen.findByRole("heading", { name: "Sign in" })).toBeVisible();
  expect(screen.queryByRole("heading", { name: "Jobs" })).toBeNull();
  fireEvent.change(screen.getByLabelText("Username"), {
    target: { value: "alice" },
  });
  fireEvent.change(screen.getByLabelText("Password"), {
    target: { value: "wrong-password" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Username or password is incorrect.",
  );
  await waitFor(() =>
    expect(screen.getByRole("button", { name: "Sign in" })).toBeEnabled(),
  );
});

it("renders the signed-in user's empty job history", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockImplementation(async (request: string) => {
      const result = request.endsWith("/me")
        ? { id: "1", username: "alice", role: "member" }
        : [];
      return new Response(JSON.stringify(result));
    }),
  );
  render(
    <MemoryRouter initialEntries={["/jobs"]}>
      <App />
    </MemoryRouter>,
  );
  expect(await screen.findByText("No jobs yet.")).toBeVisible();
  expect(
    screen.getByRole("button", { name: "Run checksum job" }),
  ).toBeEnabled();
});
