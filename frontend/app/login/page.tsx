import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  return (
    <main className="flex h-dvh items-center justify-center overflow-y-auto bg-[radial-gradient(circle_at_top,_oklch(0.94_0.03_230),_transparent_45%),_var(--background)] px-4 py-10">
      <LoginForm />
    </main>
  );
}
