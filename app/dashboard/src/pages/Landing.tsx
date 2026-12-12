import { Fragment } from "react";
import { buttonClass } from "../components/ui/Button";
import { Brand } from "../components/ui/BrandMark";
import { InterviewOrb, useInterviewScript } from "../components/landing/InterviewOrb";
import { ExtensionAction } from "../components/ExtensionAction";

const NAV = [
  ["Install", "#install"],
  ["How it works", "#how"],
  ["Debrief", "#debrief"],
  ["Open source", "#open-source"],
] as const;

const REPO_URL = "https://github.com/devams23/product_leeview";
const DOCKER_RUN = "docker run -p 127.0.0.1:8000:8000 -v leeview-data:/data ghcr.io/devams23/leeview";

/** A YouTube embed URL for the demo, set at build time. The section is left out while it is empty. */
const DEMO_VIDEO_URL: string = import.meta.env.VITE_DEMO_VIDEO_URL ?? "";

const SETUP_STEPS: { title: string; body: string; code?: string }[] = [
  {
    title: "Start LeeView",
    body: "With Docker running, paste this into a terminal. Your interviews stay in the leeview-data volume.",
    code: DOCKER_RUN,
  },
  {
    title: "Add your keys",
    body: "Open localhost:8000, then Settings. Add a Deepgram key for voice and a model key: OpenAI, OpenRouter, NVIDIA NIM, or any OpenAI-compatible server.",
  },
  {
    title: "Load the extension",
    body: "Download and unzip it, open chrome://extensions, turn on Developer mode, then click Load unpacked and pick the folder.",
  },
];

const FEATURES = [
  { title: "Runs on your computer", body: "One Docker command starts the server and the dashboard. There is no account to create." },
  { title: "Your keys, your models", body: "Bring a Deepgram key and the model you like. Keys are encrypted and never leave your machine except to call that provider." },
  { title: "Your history stays local", body: "Transcripts, code and scores are saved in a SQLite file on your disk." },
  { title: "Free and open source", body: "MIT licensed. Read the code, change the interviewer, send a pull request." },
];

const STEPS = [
  {
    title: "Open a problem",
    body: "Go to any LeetCode problem and press Start interview in the LeeView panel beside it.",
    visual: <ProblemVisual />,
  },
  {
    title: "Explain your approach",
    body: "Allow your microphone the first time, then reason out loud. The interviewer listens and pushes back.",
    visual: <VoiceVisual />,
  },
  {
    title: "Code as you normally do",
    body: "Write in the LeetCode editor. The interviewer sees your code and asks about it.",
    visual: <CodeVisual />,
  },
  {
    title: "Get scored",
    body: "Finish, and every part of the interview is scored while it's fresh.",
    visual: <ScoreVisual />,
  },
];

const EXAMPLE_SCORES = [
  { label: "Approach", score: 8 },
  { label: "Communication", score: 6 },
  { label: "Correctness", score: 9 },
  { label: "Code quality", score: 7 },
  { label: "Time", score: 7 },
];
const EXAMPLE_WEAKEST = Math.min(...EXAMPLE_SCORES.map(({ score }) => score));
const EXAMPLE_NEXT = ["3Sum", "Group Anagrams"];

const VOICE_BARS = [10, 22, 34, 18, 44, 28, 52, 30, 16, 38, 24, 46, 20, 12, 30, 40, 22, 14];

function ProblemVisual() {
  return (
    <div className="w-full max-w-[210px] rounded-card border border-line-2 bg-ink-2 p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[14px] font-medium text-text-1">Two Sum</span>
        <span className="rounded-chip bg-ok/15 px-2 py-0.5 text-[11px] text-ok">Easy</span>
      </div>
      <span className="mt-3 block h-1.5 w-full rounded-full bg-ink-3" />
      <span className="mt-2 block h-1.5 w-2/3 rounded-full bg-ink-3" />
    </div>
  );
}

function VoiceVisual() {
  return (
    <div className="flex h-14 items-center gap-1" aria-hidden="true">
      {VOICE_BARS.map((height, i) => (
        <span
          key={i}
          className={`w-1 rounded-full ${i < 9 ? "bg-ai" : "bg-signal"}`}
          style={{ height }}
        />
      ))}
    </div>
  );
}

function CodeVisual() {
  return (
    <pre className="w-full max-w-[210px] overflow-hidden rounded-card border border-line-2 bg-ink-2 py-3 font-mono text-[12px] leading-6 text-text-3">
      <code>
        <span className="block px-4">for i, n in nums:</span>
        <span className="block bg-signal-soft px-4 text-signal">  if target - n in seen:</span>
        <span className="block px-4">    return [seen[...], i]</span>
      </code>
    </pre>
  );
}

function ScoreVisual() {
  return (
    <div className="flex items-baseline gap-1">
      <span className="font-display text-[72px] leading-none tabular-nums text-signal">7</span>
      <span className="text-[16px] text-text-3">/10</span>
    </div>
  );
}

function WaveGlyph() {
  return (
    <span className="flex h-3.5 items-center gap-[2px]" aria-hidden="true">
      {[0, 1, 2, 3].map((i) => (
        <span key={i} className="lv-wave-bar h-full w-[2px] rounded-full bg-signal" style={{ animationDelay: `${i * -0.22}s` }} />
      ))}
    </span>
  );
}

function ExampleDebrief() {
  return (
    <div className="rounded-shell border border-line-2 bg-ink-1 p-6 sm:p-8">
      <div className="flex items-start justify-between gap-6">
        <div>
          <p className="text-[13px] text-text-3">Example debrief for Two Sum</p>
          <p className="mt-3 max-w-[20ch] font-display text-[26px] leading-[1.12] tracking-[-0.02em] text-text-1 sm:text-[30px]">
            Strong approach, then you went quiet.
          </p>
        </div>
        <span className="flex shrink-0 items-baseline gap-1">
          <span className="font-display text-[56px] leading-none tabular-nums text-text-1">7</span>
          <span className="text-[13px] text-text-3">/10</span>
        </span>
      </div>

      <dl className="mt-8 flex flex-wrap gap-x-7 gap-y-5 sm:justify-between">
        {EXAMPLE_SCORES.map(({ label, score }) => (
          <div key={label} className="flex flex-col-reverse gap-1">
            <dt className={`text-[13px] ${score === EXAMPLE_WEAKEST ? "text-text-1" : "text-text-3"}`}>{label}</dt>
            <dd
              className={`font-display text-[28px] leading-none tabular-nums ${
                score === EXAMPLE_WEAKEST ? "text-signal" : "text-text-2"
              }`}
            >
              {score}
            </dd>
          </div>
        ))}
      </dl>

      <div className="mt-8 rounded-card bg-ink-2 p-5">
        <p className="text-[13px] font-medium text-signal">Work on your communication</p>
        <p className="mt-2 text-[16px] leading-relaxed text-text-1">
          You stopped talking once you started coding. Say what you're about to write before you write it.
        </p>
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2 text-[13px] text-text-3">
        <span className="mr-1">Practice next</span>
        {EXAMPLE_NEXT.map((problem) => (
          <span key={problem} className="rounded-chip border border-line-2 px-2.5 py-1 text-text-2">
            {problem}
          </span>
        ))}
      </div>
    </div>
  );
}

function StartAction({ className = "" }: { className?: string }) {
  return (
    <div className={`flex flex-col gap-3 ${className}`}>
      <a
        href="#install"
        className="group inline-flex h-[52px] items-center gap-4 rounded-card bg-signal pl-6 pr-1.5 text-[15px] font-medium text-signal-ink transition-colors hover:bg-signal-hover"
      >
        Set up LeeView
        <span className="grid h-10 w-10 place-items-center rounded-btn bg-ink-0 text-signal transition-transform duration-200 group-hover:translate-x-0.5">
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            <path d="M6 3l5 5-5 5" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
      </a>
      <p className="text-[13px] text-text-3">Free and open source. Runs on your computer with your own API keys.</p>
    </div>
  );
}

/** The public page that explains LeeView and how to run it. It has no sign-in: LeeView runs locally. */
export function Landing() {
  const { line, spoken, phase } = useInterviewScript();

  return (
    <div className="relative min-h-screen overflow-x-clip bg-ink-0">
      <header className="sticky top-0 z-30 border-b border-line bg-ink-0/80 backdrop-blur-md">
        <div className="mx-auto grid h-[68px] max-w-[1200px] grid-cols-[1fr_auto] items-center px-5 sm:grid-cols-[1fr_auto_1fr] sm:px-8">
          <a href="#top" aria-label="LeeView home" className="justify-self-start">
            <Brand size={28} />
          </a>
          <nav aria-label="Page" className="hidden rounded-full border border-line-2 bg-ink-1/80 p-1 sm:flex">
            {NAV.map(([label, href]) => (
              <a
                key={href}
                href={href}
                className="rounded-full px-4 py-1.5 text-[14px] text-text-2 transition-colors hover:bg-ink-3 hover:text-text-1"
              >
                {label}
              </a>
            ))}
          </nav>
          <div className="flex items-center gap-2 justify-self-end">
            <a href="#install" className={buttonClass("primary", "md")}>
              Get started
            </a>
          </div>
        </div>
      </header>

      <main id="top" className="relative">
        <section className="mx-auto flex max-w-[1000px] flex-col items-center px-5 pt-14 text-center sm:px-8 sm:pt-20">
          <div className="lv-rise relative z-10 flex flex-col items-center gap-5">
            <p className="flex items-center gap-3 rounded-full border border-line-2 bg-ink-1/80 px-4 py-1.5 text-[13px] text-text-2">
              <WaveGlyph />
              Voice mock interviews for LeetCode
            </p>
            <h1 className="font-display text-balance text-[46px] leading-none tracking-[-0.02em] text-text-1 sm:text-[72px] lg:text-[84px]">
              Practice the interview, not just the problem.
            </h1>
            <p className="max-w-[52ch] text-pretty text-[17px] leading-relaxed text-text-2 sm:text-[18px]">
              LeeView sits beside any LeetCode problem and questions you out loud, the way a real interviewer would.
            </p>
            <StartAction className="mt-2 items-center" />
          </div>

          <figure className="lv-orb-in relative mt-4 flex w-full flex-col items-center" aria-label="Example of an interview">
            {/* Light spreads from the orb across the page, in the colour of whoever is speaking. */}
            <div className={`lv-rays lv-rays--${phase === "thinking" ? "thinking" : line.speaker}`} aria-hidden="true" />
            <InterviewOrb speaker={line.speaker} phase={phase} spoken={spoken} />
            <figcaption className="relative -mt-3 min-h-[92px] w-full max-w-[46ch] text-left sm:min-h-[76px]">
              <div key={line.text}>
                <p
                  className={`text-[13px] font-medium transition-colors duration-500 ${
                    phase === "thinking" ? "text-text-3" : line.speaker === "you" ? "text-signal" : "text-ai"
                  }`}
                >
                  {phase === "thinking" ? "Interviewer is thinking" : line.speaker === "you" ? "You" : "Interviewer"}
                </p>
                <p className="mt-1 text-pretty text-[16px] leading-snug text-text-1">
                  {line.text.split(" ").map((word, i) => (
                    <Fragment key={i}>
                      <span className={`lv-word ${i < spoken ? "lv-word--said" : ""}`}>{word}</span>{" "}
                    </Fragment>
                  ))}
                </p>
              </div>
            </figcaption>
          </figure>
        </section>

        <section id="install" className="mx-auto mt-24 max-w-[1200px] scroll-mt-24 px-5 sm:mt-32 sm:px-8">
          <div className="grid gap-10 rounded-shell border border-line-2 bg-ink-1 p-6 sm:p-10 lg:grid-cols-[1fr_1.15fr] lg:gap-16">
            <div className="flex flex-col items-start">
              <h2 className="max-w-[14ch] font-display text-[32px] leading-[1.05] tracking-[-0.03em] text-text-1 sm:text-[44px]">
                Set up once, then just practice.
              </h2>
              <p className="mt-4 max-w-[40ch] text-[17px] leading-relaxed text-text-2">
                LeeView runs on your computer. The Chrome extension puts the interviewer right on the LeetCode page.
              </p>
              <div className="mt-auto pt-8">
                <ExtensionAction />
                <p className="mt-3 text-[13px] text-text-3">
                  For Chrome on desktop, with a microphone.{" "}
                  <a href={REPO_URL} className="text-text-2 underline underline-offset-4 hover:text-text-1">
                    Source and docs on GitHub
                  </a>
                </p>
              </div>
            </div>
            <ol className="flex flex-col">
              {SETUP_STEPS.map((step, i) => (
                <li key={step.title} className="flex gap-5 border-t border-line py-6 first:border-t-0 first:pt-0 last:pb-0">
                  <span aria-hidden="true" className="font-display text-[28px] leading-none tabular-nums text-text-3">
                    {i + 1}
                  </span>
                  <div className="min-w-0">
                    <p className="text-[17px] font-medium text-text-1">{step.title}</p>
                    <p className="mt-1.5 text-[14px] leading-relaxed text-text-2">{step.body}</p>
                    {step.code && (
                      <pre className="mt-3 overflow-x-auto rounded-btn border border-line-2 bg-ink-0 px-3 py-2.5 font-mono text-[12.5px] text-text-1">
                        <code>{step.code}</code>
                      </pre>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="how" className="mx-auto mt-24 max-w-[1200px] scroll-mt-24 px-5 sm:mt-32 sm:px-8">
          <h2 className="max-w-[20ch] font-display text-[32px] leading-[1.05] tracking-[-0.03em] text-text-1 sm:text-[44px]">
            Every interview, from problem to scorecard.
          </h2>
          <ol className="mt-10 grid overflow-hidden rounded-shell border border-line-2 bg-ink-1 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((step, i) => (
              <li
                key={step.title}
                className="flex flex-col border-line-2 p-6 not-last:border-b sm:odd:border-r sm:nth-[n+3]:border-b-0 lg:border-b-0 lg:not-last:border-b-0 lg:not-last:border-r"
              >
                <span className="text-[13px] tabular-nums text-text-3">{String(i + 1).padStart(2, "0")}</span>
                <div className="grid h-[176px] place-items-center">{step.visual}</div>
                <p className="text-[17px] font-medium text-text-1">{step.title}</p>
                <p className="mt-2 text-[14px] leading-relaxed text-text-2">{step.body}</p>
              </li>
            ))}
          </ol>
        </section>

        <section
          id="debrief"
          className="mx-auto mt-24 grid max-w-[1200px] scroll-mt-24 items-center gap-10 px-5 sm:mt-32 sm:px-8 lg:grid-cols-[1fr_1fr] lg:gap-20"
        >
          <div>
            <h2 className="max-w-[16ch] font-display text-[32px] leading-[1.05] tracking-[-0.03em] text-text-1 sm:text-[44px]">
              Solving it was only half the score.
            </h2>
            <p className="mt-5 max-w-[46ch] text-[17px] leading-relaxed text-text-2">
              Interviewers grade how you think, not just whether the tests pass. LeeView scores both, then tells you
              what to change before your next one.
            </p>
            <p className="mt-4 max-w-[46ch] text-[17px] leading-relaxed text-text-2">
              Every session keeps its transcript, so you can read back exactly what you said.
            </p>
          </div>
          <ExampleDebrief />
        </section>

        {DEMO_VIDEO_URL && (
          <section id="demo" className="mx-auto mt-24 max-w-[1000px] scroll-mt-24 px-5 sm:mt-32 sm:px-8">
            <div className="aspect-video overflow-hidden rounded-shell border border-line-2 bg-ink-1">
              <iframe
                src={DEMO_VIDEO_URL}
                title="LeeView demo"
                className="h-full w-full"
                allow="encrypted-media; picture-in-picture"
                allowFullScreen
              />
            </div>
          </section>
        )}

        <section id="open-source" className="mx-auto mt-24 max-w-[1200px] scroll-mt-24 px-5 sm:mt-32 sm:px-8">
          <h2 className="max-w-[20ch] font-display text-[32px] leading-[1.05] tracking-[-0.03em] text-text-1 sm:text-[44px]">
            Open source, and it stays on your machine.
          </h2>
          <ul className="mt-10 grid gap-px overflow-hidden rounded-shell border border-line-2 bg-line-2 sm:grid-cols-2">
            {FEATURES.map((feature) => (
              <li key={feature.title} className="bg-ink-1 p-6">
                <p className="text-[17px] font-medium text-text-1">{feature.title}</p>
                <p className="mt-2 text-[14px] leading-relaxed text-text-2">{feature.body}</p>
              </li>
            ))}
          </ul>
          <a href={REPO_URL} className={buttonClass("secondary", "md", "mt-6 w-fit")}>
            View on GitHub
          </a>
        </section>
      </main>

      <footer className="mt-28 border-t border-line sm:mt-40">
        <div className="mx-auto max-w-[1200px] px-5 sm:px-8">
          <div className="grid gap-10 pb-20 pt-20 sm:pb-28 sm:pt-28 lg:grid-cols-[1fr_auto] lg:items-end lg:gap-16">
            <h2 className="max-w-[13ch] text-balance font-display text-[52px] leading-none tracking-[-0.02em] text-text-1 sm:text-[84px] lg:text-[104px]">
              Say it out loud before it counts.
            </h2>
            <StartAction className="items-start lg:items-end lg:pb-3" />
          </div>
          <div className="flex flex-col gap-6 border-t border-line py-8 text-[13px] text-text-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-4">
              <Brand size={24} />
              <span className="hidden sm:inline">Voice mock interviews for LeetCode</span>
            </div>
            <nav aria-label="Footer" className="flex flex-wrap items-center gap-x-6 gap-y-2">
              {NAV.map(([label, href]) => (
                <a key={href} href={href} className="transition-colors hover:text-text-1">
                  {label}
                </a>
              ))}
              <a href={REPO_URL} className="transition-colors hover:text-text-1">
                GitHub
              </a>
              <span>MIT licence. Not affiliated with LeetCode.</span>
            </nav>
          </div>
        </div>
      </footer>
    </div>
  );
}
