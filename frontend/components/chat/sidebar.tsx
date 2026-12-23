"use client";

import { LandmarkIcon, LogOutIcon } from "lucide-react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { formatAccountType, formatMoney, initials } from "@/lib/format";
import type { Overview } from "@/lib/types";

export function ChatSidebar({
  overview,
  loading,
  onPrompt,
  onLogout,
}: {
  overview: Overview | null;
  loading: boolean;
  onPrompt: (message: string) => void;
  onLogout: () => void;
}) {
  return (
    <div className="flex h-full min-h-0 flex-col bg-sidebar text-sidebar-foreground">
      <div className="flex items-center gap-2 px-4 py-4">
        <div className="flex size-9 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
          <LandmarkIcon className="size-4" />
        </div>
        <div>
          <p className="text-sm font-semibold">Banking AI</p>
          <p className="text-xs text-muted-foreground">Customer assistant</p>
        </div>
      </div>
      <Separator />
      <div className="min-h-0 flex-1 overflow-y-auto px-4 py-4">
        {loading || !overview ? (
          <div className="grid gap-3">
            <Skeleton className="h-12 w-full" />
            <Skeleton className="h-20 w-full" />
            <Skeleton className="h-20 w-full" />
          </div>
        ) : (
          <div className="grid gap-5">
            <div className="flex items-center gap-3">
              <Avatar>
                <AvatarFallback>{initials(overview.customer.full_name)}</AvatarFallback>
              </Avatar>
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">
                  {overview.customer.full_name}
                </p>
                <p className="truncate text-xs text-muted-foreground">
                  {overview.customer.email}
                </p>
              </div>
            </div>
            <div className="grid gap-2">
              <p className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
                Accounts
              </p>
              {overview.accounts.map((account) => (
                <button
                  key={account.account_number}
                  type="button"
                  onClick={() =>
                    onPrompt(`Show balance for ${account.account_number}`)
                  }
                  className="rounded-lg border bg-background p-3 text-left transition-colors hover:bg-muted"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-medium">
                      {formatAccountType(account.account_type)}
                    </p>
                    <Badge variant="outline">{account.status}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    {account.account_number}
                  </p>
                  <p className="mt-2 text-sm font-semibold">
                    {formatMoney(account.balance, account.currency)}
                  </p>
                </button>
              ))}
            </div>
            <div className="grid gap-2">
              <p className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
                Beneficiaries
              </p>
              {overview.beneficiaries.length ? (
                overview.beneficiaries.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() =>
                      onPrompt(
                        `Transfer 500 to ${item.nickname || item.account_number}`,
                      )
                    }
                    className="rounded-lg px-2 py-2 text-left text-sm hover:bg-muted"
                  >
                    <p className="font-medium">{item.nickname || item.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {item.account_number}
                    </p>
                  </button>
                ))
              ) : (
                <p className="text-sm text-muted-foreground">None saved yet.</p>
              )}
            </div>
          </div>
        )}
      </div>
      <Separator />
      <div className="p-4">
        <Button variant="outline" className="w-full" onClick={onLogout}>
          <LogOutIcon />
          Sign out
        </Button>
      </div>
    </div>
  );
}
