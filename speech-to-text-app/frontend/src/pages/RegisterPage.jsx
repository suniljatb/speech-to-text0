import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthForm from "../components/AuthForm";
import api from "../lib/api";
import { useAuth } from "../store/auth";

const INITIAL_FORM = { name: "", email: "", password: "", password_confirmation: "", otp: "" };

export default function RegisterPage() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [step, setStep] = useState("details");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const updateField = (name) => (e) => setForm((current) => ({ ...current, [name]: e.target.value }));

  const requestOtp = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await api.post("/auth/register/request-otp", {
        name: form.name,
        email: form.email,
        password: form.password,
        password_confirmation: form.password_confirmation
      });
      setInfo(data.message || "OTP sent to your email.");
      setStep("otp");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to send OTP");
    } finally {
      setLoading(false);
    }
  };

  const verifyOtp = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const { data } = await api.post("/auth/register/verify", {
        email: form.email,
        otp: form.otp
      });
      login(data);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "OTP verification failed");
    } finally {
      setLoading(false);
    }
  };

  const detailFields = [
    { name: "name", label: "Full name", placeholder: "Sunil Kumar", value: form.name, onChange: updateField("name") },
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
      placeholder: "Create password",
      value: form.password,
      onChange: updateField("password")
    },
    {
      name: "password_confirmation",
      label: "Confirm password",
      type: "password",
      placeholder: "Re-enter password",
      value: form.password_confirmation,
      onChange: updateField("password_confirmation")
    }
  ];

  const otpFields = [
    {
      name: "otp",
      label: "Email OTP",
      type: "text",
      placeholder: "6-digit code",
      value: form.otp,
      onChange: updateField("otp"),
      inputMode: "numeric",
      maxLength: 6
    }
  ];

  return (
    <div className="min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <div className="mx-auto grid min-h-[calc(100vh-3rem)] max-w-6xl items-center gap-10 lg:grid-cols-[0.95fr,1.05fr]">
        <section className="order-2 lg:order-1">
          <AuthForm
            title={step === "details" ? "Create account" : "Verify your email"}
            subtitle={
              step === "details"
                ? "Confirm your password once, then verify your email with OTP to finish registration."
                : "Enter the OTP from your email. After this, future logins will only need email and password."
            }
            fields={step === "details" ? detailFields : otpFields}
            onSubmit={step === "details" ? requestOtp : verifyOtp}
            submitLabel={loading ? "Please wait..." : step === "details" ? "Send OTP" : "Verify & Register"}
            error={error}
            helper={step === "otp" ? info || `OTP was sent to ${form.email}` : ""}
            disabled={loading}
          />
          {step === "otp" && (
            <button
              onClick={() => {
                setStep("details");
                setError("");
              }}
              className="mt-4 w-full rounded-2xl border border-white/10 px-4 py-3 text-sm text-slate-200 transition hover:bg-white/5"
            >
              Edit registration details
            </button>
          )}
          <p className="mt-4 text-center text-sm text-slate-300">
            Already have an account?{" "}
            <Link className="font-medium text-cyan-300 transition hover:text-cyan-200" to="/login">
              Login
            </Link>
          </p>
        </section>

        <section className="order-1 space-y-6 lg:order-2">
          <p className="text-sm uppercase tracking-[0.35em] text-amber-300">Launch Faster</p>
          <h2 className="max-w-xl text-4xl font-semibold tracking-tight text-white sm:text-5xl">
            Verify only once during signup, then keep login simple.
          </h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-3xl border border-white/10 bg-white/5 p-5">
              <p className="text-sm font-medium text-white">One-time email verification</p>
              <p className="mt-2 text-sm leading-6 text-slate-300">
                Registration sends OTP to confirm the email address before the account is created.
              </p>
            </div>
            <div className="rounded-3xl border border-white/10 bg-white/5 p-5">
              <p className="text-sm font-medium text-white">Quick sign-in later</p>
              <p className="mt-2 text-sm leading-6 text-slate-300">
                After registration, login needs only email and password with no repeated OTP step.
              </p>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
