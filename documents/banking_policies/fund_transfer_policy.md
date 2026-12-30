---
doc_id: DB-POL-005
title: Fund Transfer Policy
category: payments
applies_to: all
version: "2.3"
effective_date: 2026-07-01
source: Demo Bank (fictional sample document)
---

# Fund Transfer Policy

## 1. Who can transfer funds

Customers must have a KYC status of verified to transfer funds. Customers whose KYC is pending or rejected can view their accounts but cannot send money.

## 2. Allowed destinations

Transfers can be made to:

- Another account owned by the same customer
- A saved beneficiary who holds a Demo Bank account

Transfers to accounts at other banks are not supported in the app or chat at present. The source and destination must be different accounts, both active, and in the same currency.

## 3. Transfer limits

The maximum amount for a single transfer is ₹10,00,000. The amount must be greater than zero and cannot exceed the available balance. This is a per-transfer limit; it is not a daily limit.

## 4. Transfer charges

Transfers between Demo Bank accounts are free and are completed immediately, at any time of day, including weekends and holidays.

## 5. Confirming a transfer in chat

The assistant shows a preview with the amount, source account, and destination before any money moves. The customer must reply "confirm" to send the transfer or "cancel" to stop it. A preview expires after five minutes, after which a new transfer must be started.

## 6. Transfer references

Each completed transfer has a reference beginning with TRF. The entry on the sender's account ends in -D (debit) and the entry on the recipient's account ends in -C (credit). Customers should quote this reference when contacting the bank.

## 7. Why a transfer may be declined

- KYC is not verified
- The balance is insufficient
- The amount is above the ₹10,00,000 limit
- The destination is not an own account or saved beneficiary
- The source or destination account is frozen or closed
- The accounts are in different currencies

## 8. Transfers sent to the wrong account

A completed transfer cannot be cancelled. If money was sent to the wrong person, the customer should contact the bank as soon as possible with the transfer reference. The bank will ask the recipient for consent to return the funds, and cannot reverse the transfer without that consent or a legal order.
