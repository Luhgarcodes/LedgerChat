import { randomUUID } from "crypto";

import { BackendError, backendFetch } from "@/lib/backend";
import { formatAccountType, formatMoney } from "@/lib/format";
import type {
  Account,
  Beneficiary,
  ChatResponse,
  Customer,
  PendingAction,
  Transaction,
  TransferResult,
} from "@/lib/types";

const HELP_SUGGESTIONS = [
  "Show my balances",
  "Recent transactions",
  "List beneficiaries",
  "Who am I?",
];

const CONFIRM_WORDS = /^(confirm|yes|y|proceed|ok|okay|do it)$/i;
const CANCEL_WORDS = /^(cancel|no|n|stop|abort)$/i;

type ChatContext = {
  token: string;
  message: string;
  pending?: PendingAction | null;
};

function normalize(text: string): string {
  return text.trim().replace(/\s+/g, " ");
}

function accountNumbers(text: string): string[] {
  return [...text.matchAll(/\b(\d{10,20})\b/g)].map((match) => match[1]);
}

function extractAmount(text: string): string | null {
  const cleaned = text.replace(/\b\d{10,20}\b/g, " ");
  const match = cleaned.match(
    /(?:₹|rs\.?|inr)?\s*([0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)/i,
  );
  if (!match) {
    return null;
  }
  const amount = match[1].replace(/,/g, "");
  if (!/^\d+(\.\d{1,2})?$/.test(amount) || Number(amount) <= 0) {
    return null;
  }
  return Number(amount).toFixed(2);
}

function findAccount(
  accounts: Account[],
  text: string,
  numbers: string[],
): Account | undefined {
  for (const number of numbers) {
    const owned = accounts.find((account) => account.account_number === number);
    if (owned) {
      return owned;
    }
  }
  const lower = text.toLowerCase();
  if (/\bsavings?\b/.test(lower)) {
    return accounts.find((account) => account.account_type === "savings");
  }
  if (/\bcurrent\b/.test(lower)) {
    return accounts.find((account) => account.account_type === "current");
  }
  if (/\b(fd|fixed deposit|fixed_deposit)\b/.test(lower)) {
    return accounts.find((account) => account.account_type === "fixed_deposit");
  }
  return undefined;
}

function findBeneficiary(
  beneficiaries: Beneficiary[],
  text: string,
): Beneficiary | undefined {
  const lower = text.toLowerCase();
  return beneficiaries.find((item) => {
    const nickname = item.nickname?.toLowerCase();
    return (
      lower.includes(item.name.toLowerCase()) ||
      lower.includes(item.account_number) ||
      (nickname ? lower.includes(nickname) : false)
    );
  });
}

function defaultSource(accounts: Account[]): Account | undefined {
  return (
    accounts.find(
      (account) =>
        account.account_type === "savings" && account.status === "active",
    ) ?? accounts.find((account) => account.status === "active")
  );
}

async function loadAccounts(token: string): Promise<Account[]> {
  return backendFetch<Account[]>("/accounts", { token });
}

async function loadBeneficiaries(token: string): Promise<Beneficiary[]> {
  return backendFetch<Beneficiary[]>("/beneficiaries", { token });
}

function helpResponse(): ChatResponse {
  return {
    reply:
      "I can check balances, show recent transactions, list or add beneficiaries, and transfer funds to your own accounts or saved payees. Transfers always ask for confirmation first.",
    suggestions: HELP_SUGGESTIONS,
  };
}

async function executePending(
  token: string,
  pending: PendingAction,
): Promise<ChatResponse> {
  if (pending.type === "transfer") {
    const transfer = await backendFetch<TransferResult>("/transfers", {
      token,
      method: "POST",
      body: {
        from_account_number: pending.from_account_number,
        to_account_number: pending.to_account_number,
        amount: pending.amount,
        description: pending.description,
      },
      headers: { "Idempotency-Key": pending.idempotency_key },
    });
    return {
      reply: `Transfer complete. ${formatMoney(transfer.amount, transfer.currency)} moved from ${transfer.from_account_number} to ${transfer.to_account_number}. Reference ${transfer.reference}. New balance is ${formatMoney(transfer.balance_after, transfer.currency)}.`,
      widgets: [{ type: "transfer", transfer }],
      pending: null,
      suggestions: ["Show my balances", "Recent transactions"],
    };
  }

  await backendFetch<void>(`/beneficiaries/${pending.id}`, {
    token,
    method: "DELETE",
  });
  return {
    reply: `${pending.name} was removed from your beneficiaries.`,
    pending: null,
    suggestions: ["List beneficiaries"],
  };
}

function parseAddBeneficiary(text: string): {
  name: string;
  account_number: string;
  ifsc_code?: string;
} | null {
  const numbers = accountNumbers(text);
  if (!numbers.length) {
    return null;
  }
  const account_number = numbers[0];
  const ifscMatch = text.toUpperCase().match(/\b([A-Z]{4}0[A-Z0-9]{6})\b/);
  let name = text
    .replace(/^(please\s+)?(add|save|create)\s+(a\s+)?(new\s+)?(beneficiary|payee)\s*/i, "")
    .replace(account_number, " ")
    .replace(/\baccount(\s+number)?\b/gi, " ")
    .replace(/\bifsc(\s+code)?\b/gi, " ")
    .replace(ifscMatch?.[1] ?? "", " ")
    .replace(/\b(named|called|as)\b/gi, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (!name) {
    name = `Payee ${account_number.slice(-4)}`;
  }
  return {
    name,
    account_number,
    ifsc_code: ifscMatch?.[1],
  };
}

export async function handleChat({
  token,
  message,
  pending,
}: ChatContext): Promise<ChatResponse> {
  const text = normalize(message);
  if (!text) {
    return { reply: "Type a banking question to get started.", suggestions: HELP_SUGGESTIONS };
  }

  try {
    if (pending && CONFIRM_WORDS.test(text)) {
      return await executePending(token, pending);
    }
    if (pending && CANCEL_WORDS.test(text)) {
      return {
        reply: "Cancelled. Nothing was changed.",
        pending: null,
        suggestions: HELP_SUGGESTIONS,
      };
    }

    const lower = text.toLowerCase();

    if (
      /^(hi|hello|hey|help|what can you do|menu)\b/.test(lower) ||
      lower === "?"
    ) {
      return helpResponse();
    }

    if (/\b(who am i|my profile|my details|kyc)\b/.test(lower)) {
      const customer = await backendFetch<Customer>("/auth/me", { token });
      return {
        reply: `You are ${customer.full_name} (${customer.email}). KYC status: ${customer.kyc_status}.`,
        widgets: [{ type: "profile", customer }],
        suggestions: ["Show my balances"],
      };
    }

    if (
      /\b(beneficiar(y|ies)|payees?)\b/.test(lower) &&
      /\b(add|save|create)\b/.test(lower)
    ) {
      const parsed = parseAddBeneficiary(text);
      if (!parsed) {
        return {
          reply:
            "To add a beneficiary, include their name and account number. Example: Add beneficiary Rohan Mehta account 1000000003 IFSC DEMO0000001.",
        };
      }
      const created = await backendFetch<Beneficiary>("/beneficiaries", {
        token,
        method: "POST",
        body: {
          name: parsed.name,
          account_number: parsed.account_number,
          bank_name: "Demo Bank",
          ifsc_code: parsed.ifsc_code ?? null,
        },
      });
      const beneficiaries = await loadBeneficiaries(token);
      return {
        reply: `${created.name} (${created.account_number}) is now a saved beneficiary.`,
        widgets: [{ type: "beneficiaries", beneficiaries }],
        suggestions: [`Transfer 100 to ${created.account_number}`],
      };
    }

    if (
      /\b(beneficiar(y|ies)|payees?)\b/.test(lower) &&
      /\b(remove|delete|drop)\b/.test(lower)
    ) {
      const beneficiaries = await loadBeneficiaries(token);
      const match = findBeneficiary(beneficiaries, text);
      if (!match) {
        return {
          reply:
            "Tell me which beneficiary to remove, using their name, nickname, or account number.",
          widgets: [{ type: "beneficiaries", beneficiaries }],
        };
      }
      const action: PendingAction = {
        type: "delete_beneficiary",
        id: match.id,
        name: match.nickname || match.name,
      };
      return {
        reply: `Remove ${action.name} (${match.account_number}) from your beneficiaries? Reply confirm or cancel.`,
        widgets: [{ type: "confirm", pending: action }],
        pending: action,
      };
    }

    if (/\b(beneficiar(y|ies)|payees?)\b/.test(lower)) {
      const beneficiaries = await loadBeneficiaries(token);
      if (!beneficiaries.length) {
        return {
          reply: "You have no saved beneficiaries yet.",
          suggestions: [
            "Add beneficiary Rohan Mehta account 1000000003 IFSC DEMO0000001",
          ],
        };
      }
      return {
        reply: `You have ${beneficiaries.length} saved beneficiar${beneficiaries.length === 1 ? "y" : "ies"}.`,
        widgets: [{ type: "beneficiaries", beneficiaries }],
        suggestions: ["Transfer 500 to Priya"],
      };
    }

    if (/\b(transfer|send|pay|move)\b/.test(lower)) {
      const [accounts, beneficiaries] = await Promise.all([
        loadAccounts(token),
        loadBeneficiaries(token),
      ]);
      const amount = extractAmount(text);
      const fromClause = text.split(/\bfrom\b/i)[1];
      const toClause = text.split(/\bto\b/i)[1];
      const fromNumbers = accountNumbers(fromClause ?? "");
      const toNumbers = accountNumbers(toClause ?? text);

      let source = fromClause
        ? findAccount(accounts, fromClause, fromNumbers)
        : undefined;
      source ??= defaultSource(accounts);

      const beneficiary = findBeneficiary(beneficiaries, toClause ?? text);
      const destinationAccount = toClause
        ? findAccount(accounts, toClause, toNumbers)
        : undefined;
      let destination =
        toNumbers.find((number) => number !== source?.account_number) ??
        destinationAccount?.account_number ??
        beneficiary?.account_number;

      if (!amount || !source || !destination) {
        return {
          reply:
            "To transfer, include an amount and destination. Example: Transfer 500 to 1000000002. I will use your savings account unless you name another source.",
          widgets: [{ type: "accounts", accounts }],
          suggestions: beneficiaries[0]
            ? [`Transfer 500 to ${beneficiaries[0].nickname || beneficiaries[0].name}`]
            : ["Show my balances"],
        };
      }

      if (source.account_number === destination) {
        return { reply: "Source and destination accounts must be different." };
      }

      const destAccount = accounts.find(
        (account) => account.account_number === destination,
      );
      const destBeneficiary = beneficiaries.find(
        (item) => item.account_number === destination,
      );
      const action: PendingAction = {
        type: "transfer",
        from_account_number: source.account_number,
        to_account_number: destination,
        amount,
        to_label:
          destAccount
            ? `${formatAccountType(destAccount.account_type)} ${destination}`
            : destBeneficiary
              ? `${destBeneficiary.nickname || destBeneficiary.name} (${destination})`
              : destination,
        from_label: `${formatAccountType(source.account_type)} ${source.account_number}`,
        idempotency_key: randomUUID(),
      };
      return {
        reply: `Please confirm: transfer ${formatMoney(amount, source.currency)} from ${action.from_label} to ${action.to_label}. Reply confirm or cancel.`,
        widgets: [{ type: "confirm", pending: action }],
        pending: action,
      };
    }

    if (/\b(transaction|transactions|statement|activity|history)\b/.test(lower)) {
      const accounts = await loadAccounts(token);
      const selected =
        findAccount(accounts, text, accountNumbers(text)) ??
        defaultSource(accounts) ??
        accounts[0];
      if (!selected) {
        return { reply: "You do not have any accounts to show transactions for." };
      }
      const transactions = await backendFetch<Transaction[]>(
        `/accounts/${selected.account_number}/transactions?limit=8`,
        { token },
      );
      return {
        reply: transactions.length
          ? `Here are the latest transactions for ${formatAccountType(selected.account_type)} ${selected.account_number}.`
          : `No transactions found for ${selected.account_number}.`,
        widgets: [
          {
            type: "transactions",
            account_number: selected.account_number,
            transactions,
          },
        ],
        suggestions: ["Show my balances"],
      };
    }

    if (
      /\b(balance|balances|accounts?|how much)\b/.test(lower) ||
      accountNumbers(text).length > 0
    ) {
      const accounts = await loadAccounts(token);
      const selected = findAccount(accounts, text, accountNumbers(text));
      if (selected && /\b(balance|how much|account)\b/.test(lower)) {
        return {
          reply: `${formatAccountType(selected.account_type)} ${selected.account_number} has ${formatMoney(selected.balance, selected.currency)} available. Status: ${selected.status}.`,
          widgets: [{ type: "accounts", accounts: [selected] }],
          suggestions: [`Transactions for ${selected.account_number}`],
        };
      }
      return {
        reply: `You have ${accounts.length} account${accounts.length === 1 ? "" : "s"}.`,
        widgets: [{ type: "accounts", accounts }],
        suggestions: ["Recent transactions", "List beneficiaries"],
      };
    }

    return {
      reply:
        "I can help with balances, transactions, beneficiaries, and transfers. Try one of the suggestions below.",
      suggestions: HELP_SUGGESTIONS,
    };
  } catch (error) {
    if (error instanceof BackendError) {
      if (error.status === 401) {
        throw error;
      }
      return { reply: error.message, pending: pending ?? null };
    }
    return {
      reply: "Something went wrong while talking to the banking API.",
      pending: pending ?? null,
    };
  }
}
