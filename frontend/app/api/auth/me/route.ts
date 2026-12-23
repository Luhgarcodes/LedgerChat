import { BackendError, backendFetch } from "@/lib/backend";
import { clearSessionToken, getSessionToken } from "@/lib/session";
import type { Customer } from "@/lib/types";

export async function GET() {
  const token = await getSessionToken();
  if (!token) {
    return Response.json({ detail: "Not authenticated" }, { status: 401 });
  }

  try {
    const customer = await backendFetch<Customer>("/auth/me", { token });
    return Response.json(customer);
  } catch (error) {
    if (error instanceof BackendError) {
      if (error.status === 401) {
        await clearSessionToken();
      }
      return Response.json({ detail: error.message }, { status: error.status });
    }
    return Response.json({ detail: "Unable to load profile." }, { status: 500 });
  }
}
