"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatAccountType, formatDate, formatMoney } from "@/lib/format";
import type { ChatWidget } from "@/lib/types";

export function ChatWidgets({
  widgets,
  onAction,
  confirmEnabled = false,
}: {
  widgets: ChatWidget[];
  onAction: (message: string) => void;
  confirmEnabled?: boolean;
}) {
  return (
    <div className="mt-3 grid gap-3">
      {widgets.map((widget, index) => {
        if (widget.type === "profile") {
          return (
            <Card key={index} size="sm">
              <CardHeader>
                <CardTitle>{widget.customer.full_name}</CardTitle>
                <CardDescription>{widget.customer.email}</CardDescription>
              </CardHeader>
              <CardContent>
                <Badge variant="secondary">KYC {widget.customer.kyc_status}</Badge>
              </CardContent>
            </Card>
          );
        }

        if (widget.type === "accounts") {
          return (
            <div key={index} className="grid gap-2 sm:grid-cols-2">
              {widget.accounts.map((account) => (
                <Card key={account.account_number} size="sm">
                  <CardHeader>
                    <CardTitle>{formatAccountType(account.account_type)}</CardTitle>
                    <CardDescription>{account.account_number}</CardDescription>
                  </CardHeader>
                  <CardContent className="flex items-end justify-between gap-3">
                    <p className="text-lg font-semibold">
                      {formatMoney(account.balance, account.currency)}
                    </p>
                    <Badge variant="outline">{account.status}</Badge>
                  </CardContent>
                </Card>
              ))}
            </div>
          );
        }

        if (widget.type === "transactions") {
          return (
            <Card key={index} size="sm">
              <CardHeader>
                <CardTitle>Transactions</CardTitle>
                <CardDescription>{widget.account_number}</CardDescription>
              </CardHeader>
              <CardContent className="grid gap-3">
                {widget.transactions.map((txn) => (
                  <div
                    key={txn.reference}
                    className="flex items-start justify-between gap-3 border-b pb-3 last:border-0 last:pb-0"
                  >
                    <div>
                      <p className="font-medium">
                        {txn.description || txn.reference}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {formatDate(txn.created_at)} · {txn.reference}
                      </p>
                    </div>
                    <p
                      className={
                        txn.transaction_type === "credit"
                          ? "font-medium text-emerald-700 dark:text-emerald-400"
                          : "font-medium"
                      }
                    >
                      {txn.transaction_type === "credit" ? "+" : "-"}
                      {formatMoney(txn.amount, txn.currency)}
                    </p>
                  </div>
                ))}
              </CardContent>
            </Card>
          );
        }

        if (widget.type === "beneficiaries") {
          return (
            <Card key={index} size="sm">
              <CardHeader>
                <CardTitle>Beneficiaries</CardTitle>
              </CardHeader>
              <CardContent className="grid gap-3">
                {widget.beneficiaries.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between gap-3"
                  >
                    <div>
                      <p className="font-medium">{item.nickname || item.name}</p>
                      <p className="text-xs text-muted-foreground">
                        {item.account_number}
                        {item.ifsc_code ? ` · ${item.ifsc_code}` : ""}
                      </p>
                    </div>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() =>
                        onAction(
                          `Transfer 500 to ${item.nickname || item.account_number}`,
                        )
                      }
                    >
                      Pay
                    </Button>
                  </div>
                ))}
              </CardContent>
            </Card>
          );
        }

        if (widget.type === "transfer") {
          return (
            <Card key={index} size="sm">
              <CardHeader>
                <CardTitle>Transfer receipt</CardTitle>
                <CardDescription>{widget.transfer.reference}</CardDescription>
              </CardHeader>
              <CardContent className="grid gap-1 text-sm">
                <p>
                  {formatMoney(widget.transfer.amount, widget.transfer.currency)}{" "}
                  from {widget.transfer.from_account_number} to{" "}
                  {widget.transfer.to_account_number}
                </p>
                <p className="text-muted-foreground">
                  Balance after:{" "}
                  {formatMoney(
                    widget.transfer.balance_after,
                    widget.transfer.currency,
                  )}
                </p>
              </CardContent>
            </Card>
          );
        }

        if (!confirmEnabled) {
          return null;
        }

        return (
          <div key={index} className="flex gap-2">
            <Button size="sm" onClick={() => onAction("confirm")}>
              Confirm
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => onAction("cancel")}
            >
              Cancel
            </Button>
          </div>
        );
      })}
    </div>
  );
}
