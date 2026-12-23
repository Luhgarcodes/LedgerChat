import { BackendError, backendFetch } from "@/lib/backend";
import { clearSessionToken, getSessionToken } from "@/lib/session";
import type { Account, Beneficiary, Customer, Overview } from "@/lib/types";

export async function GET() {
  const token = await getSessionToken();
  if (!token) {
    return Response.json({ detail: "Not authenticated" }, { status: 401 });
  }

  try {
    const [customer, accounts, beneficiaries] = await Promise.all([
      backendFetch<Customer>("/auth/me", { token }),
      backendFetch<Account[]>("/accounts", { token }),
      backendFetch<Beneficiary[]>("/beneficiaries", { token }),
    ]);
    const overview: Overview = { customer, accounts, beneficiaries };
    return Response.json(overview);
  } catch (error) {
    if (error instanceof BackendError) {
      if (error.status === 401) {
        await clearSessionToken();
      }
      return Response.json({ detail: error.message }, { status: error.status });
    }
    return Response.json({ detail: "Unable to load account overview." }, { status: 500 });
  }
}
