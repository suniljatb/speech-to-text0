import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthForm from "../components/AuthForm";
import api from "../lib/api";
import { useAuth } from "../store/auth";

export default function LoginPage() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const updateField = (name) => (e) => setForm((current) => ({ ...current, [name]: e.target.value }));

  const onSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await api.post("/auth/login", form);
      login(data);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const fields = [
    {
      name: "email",
      label: "Email",
      type: "email",
      placeholder: "you@example.com",
      value: form.email,
      onChange: updateField("email")
    },
    {
      name: "password",
      label: "Password",
      type: "password",
      placeholder: "Enter password",
      value: form.password,
      onChange: updateField("password")
    }
  ];

  return (
    <div className="min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto grid min-h-[calc(100vh-3rem)] max-w-6xl items-center gap-10 lg:grid-cols-[1.05fr,0.95fr]">
        <section className="order-2 space-y-6 lg:order-1">
          <p className="text-sm uppercase tracking-[0.35em] text-cyan-300">Secure Speech AI</p>
          <h2 className="max-w-xl text-4xl font-semibold tracking-tight text-white sm:text-5xl">
            Login once with email and password.
          </h2>
          <p className="max-w-xl text-base leading-7 text-slate-300">
            Email verification now happens only while creating a new account, so daily login stays fast and simple.
          </p>
          <div className="grid gap-4 sm:grid-cols-3">
            {[
              "Normal email + password login",
              "OTP only during registration",
              "Uploads and transcripts in one workspace"
            ].map((item) => (
              <div key={item} className="rounded-3xl border border-white/10 bg-white/5 p-4 text-sm text-slate-200">
                {item}
              </div>
            ))}
          </div>
        </section>

        <section className="order-1 lg:order-2">
          <AuthForm
            title="Welcome back"
            subtitle="Enter your email and password to continue."
            fields={fields}
            onSubmit={onSubmit}
            submitLabel={loading ? "Please wait..." : "Login"}
            error={error}
            disabled={loading}
          />
          <p className="mt-4 text-center text-sm text-slate-300">
            New here?{" "}
            <Link className="font-medium text-cyan-300 transition hover:text-cyan-200" to="/register">
              Create an account
            </Link>
          </p>
        </section>
      </div>
    </div>
  );
}
