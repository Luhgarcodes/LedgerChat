export type Customer = {
  id: string;
  full_name: string;
  email: string;
  kyc_status: string;
};

export type Account = {
  account_number: string;
  account_type: string;
  currency: string;
  balance: string | number;
  status: string;
};

export type Transaction = {
  reference: string;
  transaction_type: string;
  amount: string | number;
  balance_after: string | number;
  currency: string;
  description: string | null;
  counterparty_account_number: string | null;
  status: string;
  created_at: string;
};

export type Beneficiary = {
  id: string;
  name: string;
  account_number: string;
  bank_name: string | null;
  ifsc_code: string | null;
  nickname: string | null;
  created_at: string;
};

export type TransferResult = {
  reference: string;
  from_account_number: string;
  to_account_number: string;
  amount: string | number;
  currency: string;
  status: string;
  balance_after: string | number;
  created_at: string;
};

export type Overview = {
  customer: Customer;
  accounts: Account[];
  beneficiaries: Beneficiary[];
};

export type PendingTransfer = {
  type: "transfer";
  from_account_number: string;
  to_account_number: string;
  amount: string;
  description?: string;
  to_label: string;
  from_label: string;
  idempotency_key: string;
  expires_at?: string | null;
};

export type PendingDeleteBeneficiary = {
  type: "delete_beneficiary";
  id: string;
  name: string;
};

export type PendingAction = PendingTransfer | PendingDeleteBeneficiary;

export type ChatWidget =
  | { type: "profile"; customer: Customer }
  | { type: "accounts"; accounts: Account[] }
  | { type: "transactions"; account_number: string; transactions: Transaction[] }
  | { type: "beneficiaries"; beneficiaries: Beneficiary[] }
  | { type: "transfer"; transfer: TransferResult }
  | { type: "confirm"; pending: PendingAction };

export type ChatActivity = {
  id: string;
  kind: "status" | "route" | "tool";
  label: string;
  ok?: boolean;
};

export type ChatStreamEvent =
  | { type: "status"; node?: string; label?: string }
  | { type: "route"; routes?: string[] }
  | {
      type: "tool_start";
      agent?: string;
      tool?: string;
      args?: Record<string, unknown>;
    }
  | { type: "tool_end"; agent?: string; tool?: string; ok?: boolean }
  | { type: "token"; text?: string }
  | { type: "final"; reply?: string; pending?: PendingAction | null }
  | { type: "error"; detail?: string };

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  widgets?: ChatWidget[];
  suggestions?: string[];
  activity?: ChatActivity[];
  streaming?: boolean;
};
