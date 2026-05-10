export default function Home() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-amber-950 via-stone-900 to-black text-stone-100">
      <div className="mx-auto max-w-4xl px-6 py-16">
        {/* Header */}
        <header className="mb-12 text-center">
          <div className="mb-4 text-6xl">🌵🎬</div>
          <h1 className="bg-gradient-to-r from-amber-300 via-orange-400 to-red-500 bg-clip-text text-5xl font-extrabold tracking-tight text-transparent">
            DESERT BOX
          </h1>
          <p className="mt-3 text-stone-400">
            <a
              href="https://t.me/desertwebstore_bot"
              className="text-amber-300 underline-offset-4 hover:underline"
            >
              @desertwebstore_bot
            </a>{" "}
            — Telegram Movie Streaming &amp; Search Engine
          </p>
        </header>

        {/* Quick start */}
        <section className="mb-10 rounded-2xl border border-amber-900/40 bg-stone-900/60 p-6 backdrop-blur">
          <h2 className="mb-4 text-2xl font-bold text-amber-300">
            🚀 Quick Start
          </h2>
          <ol className="list-decimal space-y-2 pl-6 text-stone-300">
            <li>
              Install dependencies:{" "}
              <code className="rounded bg-black/60 px-2 py-0.5 text-amber-200">
                pip install -r requirements.txt
              </code>
            </li>
            <li>
              Drop your{" "}
              <code className="rounded bg-black/60 px-2 py-0.5 text-amber-200">
                serviceAccountKey.json
              </code>{" "}
              next to <code className="text-amber-200">main.py</code>.
            </li>
            <li>
              Run the bot:{" "}
              <code className="rounded bg-black/60 px-2 py-0.5 text-amber-200">
                python main.py
              </code>
            </li>
          </ol>
        </section>

        {/* Feature grid */}
        <section className="mb-10 grid gap-4 sm:grid-cols-2">
          {[
            {
              icon: "🔎",
              title: "OMDb Search",
              body: "Send any movie title and get poster, IMDb rating and plot in one tap.",
            },
            {
              icon: "🚀",
              title: "Play Online",
              body: "Inline button opens our hash-routed embed engine using the IMDb ID.",
            },
            {
              icon: "📥",
              title: "9xbuddy Downloads",
              body: "Dynamically resolves an MP4 download via the active streaming server.",
            },
            {
              icon: "📡",
              title: "Instant Control",
              body: "Admins can swap the streaming source for everyone with /setserver.",
            },
            {
              icon: "📨",
              title: "Broadcast",
              body: "Every user is auto-saved to Firebase so /broadcast reaches them all.",
            },
            {
              icon: "🔐",
              title: "Password Login",
              body: "/login SOUMYA16210 promotes a chat to admin, persisted in Firebase.",
            },
          ].map((f) => (
            <div
              key={f.title}
              className="rounded-xl border border-amber-900/30 bg-stone-900/50 p-5 transition hover:border-amber-500/60"
            >
              <div className="mb-2 text-3xl">{f.icon}</div>
              <h3 className="mb-1 font-semibold text-amber-200">{f.title}</h3>
              <p className="text-sm text-stone-400">{f.body}</p>
            </div>
          ))}
        </section>

        {/* Commands */}
        <section className="mb-10 rounded-2xl border border-amber-900/40 bg-stone-900/60 p-6">
          <h2 className="mb-4 text-2xl font-bold text-amber-300">
            ⚙️ Admin Commands
          </h2>
          <ul className="space-y-3 text-stone-300">
            <li>
              <code className="text-amber-200">/login &lt;password&gt;</code> —
              become an admin (stored in <code>admins/</code>).
            </li>
            <li>
              <code className="text-amber-200">/setserver &lt;url&gt;</code> —
              update <code>config/active_server</code> instantly.
            </li>
            <li>
              <code className="text-amber-200">/broadcast &lt;message&gt;</code>{" "}
              — send a message to every saved user.
            </li>
          </ul>
        </section>

        <footer className="text-center text-xs text-stone-500">
          Built with Python · pyTelegramBotAPI · Firebase Realtime Database ·
          OMDb
        </footer>
      </div>
    </main>
  );
}
