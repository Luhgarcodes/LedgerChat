import { BackendError, backendFetch } from "@/lib/backend";
import { setSessionToken } from "@/lib/session";
import type { Customer } from "@/lib/types";

export async function POST(request: Request) {
  let email = "";
  let password = "";
  try {
    const body = (await request.json()) as { email?: string; password?: string };
    email = body.email?.trim() ?? "";
    password = body.password ?? "";
  } catch {
    return Response.json({ detail: "Email and password are required." }, { status: 400 });
  }

  if (!email || !password) {
    return Response.json({ detail: "Email and password are required." }, { status: 400 });
  }

  try {
    const token = await backendFetch<{ access_token: string }>("/auth/login", {
      form: new URLSearchParams({ username: email, password }),
    });
    await setSessionToken(token.access_token);
    const customer = await backendFetch<Customer>("/auth/me", {
      token: token.access_token,
    });
    return Response.json({ customer });
  } catch (error) {
    if (error instanceof BackendError) {
      return Response.json({ detail: error.message }, { status: error.status });
    }
    return Response.json({ detail: "Login failed." }, { status: 500 });
  }
}
