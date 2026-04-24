export default function AuthForm({
  title,
  subtitle,
  fields,
  onSubmit,
  submitLabel,
  error,
  helper,
  disabled = false
}) {
  return (
    <div className="mx-auto w-full max-w-md rounded-[2rem] border border-white/10 bg-slate-950/70 p-6 shadow-[0_32px_80px_rgba(15,23,42,0.45)] backdrop-blur xl:p-8">
      <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">{title}</h1>
      <p className="mt-3 text-sm leading-6 text-slate-300">{subtitle}</p>
      <form className="mt-8 space-y-4" onSubmit={onSubmit}>
        {fields.map((field) => (
          <label key={field.name} className="block">
            <span className="mb-2 block text-sm font-medium text-slate-200">{field.label}</span>
            <input
              className="w-full rounded-2xl border border-white/10 bg-slate-900/80 px-4 py-3 text-white outline-none transition placeholder:text-slate-500 focus:border-cyan-400 focus:ring-2 focus:ring-cyan-400/20"
              placeholder={field.placeholder}
              type={field.type || "text"}
              value={field.value}
              onChange={field.onChange}
              disabled={disabled || field.disabled}
              inputMode={field.inputMode}
              maxLength={field.maxLength}
            />
          </label>
        ))}
        {helper && <p className="text-sm text-slate-400">{helper}</p>}
        {error && <p className="rounded-2xl border border-rose-400/20 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">{error}</p>}
        <button
          disabled={disabled}
          className="w-full rounded-2xl bg-cyan-400 px-4 py-3 font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitLabel}
        </button>
      </form>
    </div>
  );
}
