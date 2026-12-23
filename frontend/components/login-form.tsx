"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { LandmarkIcon } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const DEMO_USERS = [
  { email: "aarav.sharma@example.com", name: "Aarav Sharma" },
  { email: "priya.nair@example.com", name: "Priya Nair" },
  { email: "rohan.mehta@example.com", name: "Rohan Mehta" },
];

export function LoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState(DEMO_USERS[0].email);
  const [password, setPassword] = useState("Password@123");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError(null);
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const payload = (await response.json()) as { detail?: string };
      if (!response.ok) {
        setError(payload.detail || "Unable to sign in.");
        return;
      }
      router.replace("/chat");
      router.refresh();
    } catch {
      setError("Unable to reach the banking app.");
    } finally {
      setPending(false);
    }
  }

  return (
    <Card className="w-full max-w-md shadow-lg">
      <CardHeader>
        <div className="mb-2 flex size-10 items-center justify-center rounded-xl bg-primary text-primary-foreground">
          <LandmarkIcon className="size-5" />
        </div>
        <CardTitle className="text-xl">Banking AI Assistant</CardTitle>
        <CardDescription>
          Sign in with a demo customer to chat with accounts, transfers, and
          beneficiaries.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form className="grid gap-4" onSubmit={onSubmit}>
          <div className="grid gap-2">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </div>
          {error ? (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          ) : null}
          <Button type="submit" size="lg" disabled={pending} className="w-full">
            {pending ? "Signing in..." : "Sign in"}
          </Button>
        </form>
        <div className="mt-5 grid gap-2">
          <p className="text-xs font-medium text-muted-foreground">
            Demo customers · password Password@123
          </p>
          <div className="flex flex-wrap gap-2">
            {DEMO_USERS.map((user) => (
              <Button
                key={user.email}
                type="button"
                variant="outline"
                size="sm"
                onClick={() => {
                  setEmail(user.email);
                  setPassword("Password@123");
                }}
              >
                {user.name}
              </Button>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
