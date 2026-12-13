import type { ReactNode } from "react";
import { buttonClass } from "../components/ui/Button";
import { Brand } from "../components/ui/BrandMark";
import { ExtensionAction } from "../components/ExtensionAction";
import { CodeBlock } from "../components/landing/CodeBlock";
import { SiteHeader } from "../components/landing/SiteHeader";
import { DOCKER_RUN, DOCS_URL, REPO_URL, sectionLinks } from "../components/landing/links";

const UPDATE = "docker pull ghcr.io/devams23/leeview\ndocker rm -f leeview";

const CONTENTS = [
  ["before", "Before you start"],
  ["start", "Start LeeView"],
  ["keys", "Add your keys"],
  ["extension", "Add the Chrome extension"],
  ["interview", "Your first interview"],
  ["update", "Updating"],
  ["help", "If something is wrong"],
] as const;

const PROVIDERS: { name: string; href?: string; note: string }[] = [
  { name: "Deepgram", href: "https://console.deepgram.com", note: "Required. It hears you and gives the interviewer its voice. Create the key with the Member role or higher: a lower role can't make the voice tokens LeeView needs." },
  { name: "OpenRouter", href: "https://openrouter.ai/settings/keys", note: "Hundreds of hosted models with one key." },
  {
    name: "OpenAI-compatible",
    note: "OpenAI itself (base URL https://api.openai.com/v1), Groq, Together, or Ollama and LM Studio on your computer. Enter a base URL, a model id and a key.",
  },
];

/** The setup guide: every step from nothing to a first interview, with what to click. */
export function Docs() {
  return (
    <div className="relative min-h-screen overflow-x-clip bg-ink-0">
      <SiteHeader
        page="docs"
        wideAction={
          <a href={REPO_URL} className={buttonClass("secondary", "md")}>
            GitHub
          </a>
        }
      />

      <div className="mx-auto max-w-[1200px] px-5 sm:px-8 lg:grid lg:grid-cols-[220px_minmax(0,1fr)] lg:gap-16">
        <aside className="hidden lg:block">
          <nav aria-label="Steps" className="sticky top-[100px] pt-16">
            <p className="text-[13px] text-text-3">On this page</p>
            <ol className="mt-4 flex flex-col gap-1 border-l border-line">
              {CONTENTS.map(([id, label]) => (
                <li key={id}>
                  <a
                    href={`#${id}`}
                    className="-ml-px block border-l border-transparent py-1.5 pl-4 text-[14px] text-text-2 transition-colors hover:border-signal hover:text-text-1"
                  >
                    {label}
                  </a>
                </li>
              ))}
            </ol>
          </nav>
        </aside>

        <main className="min-w-0 max-w-[720px] pb-10 pt-12 sm:pt-16">
          <p className="text-[13px] font-medium text-signal">Setup guide</p>
          <h1 className="mt-3 font-display text-balance text-[40px] leading-[1.02] tracking-[-0.02em] text-text-1 sm:text-[56px]">
            From nothing to your first interview.
          </h1>
          <p className="mt-5 max-w-[56ch] text-pretty text-[17px] leading-relaxed text-text-2">
            LeeView runs on your own computer: a server in Docker, and a Chrome extension that puts the interviewer
            on LeetCode. You do this once.
          </p>

          <Section id="before" title="Before you start">
            <ul className="flex flex-col gap-3">
              <Need title="Docker Desktop">
                Install it from{" "}
                <A href="https://docs.docker.com/get-docker/">docker.com</A> and open it. LeeView runs inside it.
              </Need>
              <Need title="Chrome on a computer">Chrome, Edge, Brave or Arc on desktop. Phones can't run extensions.</Need>
              <Need title="A microphone">The interview is spoken. Headphones keep the interviewer out of your mic.</Need>
              <Need title="Two API keys">
                One from Deepgram for the voice, and one for the model that plays the interviewer. Step 2 has the links.
              </Need>
            </ul>
          </Section>

          <Step id="start" n={1} title="Start LeeView">
            <P>Open Docker Desktop and wait until it says it is running. Then open a terminal and paste this:</P>
            <p className="mt-4 text-[13px] text-text-3">
              Mac: Terminal. Windows: PowerShell. Linux: any terminal.
            </p>
            <CodeBlock code={DOCKER_RUN} className="mt-2" />
            <ul className="mt-5 flex flex-col gap-2 text-[14px] leading-relaxed text-text-2">
              <Bit>
                <Code>-p 127.0.0.1:8000:8000</Code> makes it reachable from this computer only. LeeView has no
                sign-in, so keep it that way.
              </Bit>
              <Bit>
                <Code>-v leeview-data:/data</Code> keeps your keys and interviews when the container is replaced.
              </Bit>
              <Bit>
                <Code>--restart unless-stopped</Code> starts it again whenever Docker starts.
              </Bit>
            </ul>
            <Check>
              Open <A href="http://localhost:8000">localhost:8000</A>. You should see the LeeView dashboard.
            </Check>
          </Step>

          <Step id="keys" n={2} title="Add your keys">
            <P>
              In the dashboard, open <B>Settings</B>. Add a Deepgram key, then at least one model key. Keys are
              encrypted and stay on your computer, except to call that provider.
            </P>
            <ul className="mt-5 overflow-hidden rounded-card border border-line-2">
              {PROVIDERS.map((p) => (
                <li key={p.name} className="flex flex-col gap-1 border-b border-line-2 bg-ink-1 p-4 last:border-b-0 sm:flex-row sm:gap-6">
                  <span className="w-40 shrink-0 text-[15px] font-medium text-text-1">
                    {p.href ? <A href={p.href}>{p.name}</A> : p.name}
                  </span>
                  <span className="text-[14px] leading-relaxed text-text-2">{p.note}</span>
                </li>
              ))}
            </ul>
            <P className="mt-5">
              Pick a fast model rather than a reasoning one: the interviewer speaks every reply, so a quick answer
              matters more than deep thought. Add a second provider if you like; it takes over when the first fails.
            </P>
            <P className="mt-3">
              For Ollama or LM Studio on the same computer, use <Code>http://host.docker.internal:11434/v1</Code>{" "}
              (Ollama) or <Code>http://host.docker.internal:1234/v1</Code> (LM Studio) as the base URL, not
              localhost. Inside Docker, localhost is the container itself.
            </P>
            <Check>Settings shows every key you added as saved, with only its last few characters.</Check>
          </Step>

          <Step id="extension" n={3} title="Add the Chrome extension">
            <P>
              The extension isn't on the Chrome Web Store yet, so you add it yourself. It takes five clicks.
            </P>

            <SubStep n="a" title="Download it and unzip it">
              <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-3">
                <ExtensionAction />
                <span className="text-[13px] text-text-3">leeview-extension.zip, from the latest release</span>
              </div>
              <P className="mt-3">
                Unzip it somewhere it can stay, such as Documents. Chrome loads it from there each time, so don't
                delete the folder.
              </P>
            </SubStep>

            <SubStep n="b" title="Open the extensions page">
              <P>Paste this into Chrome's address bar. Websites can't link to it, so it has to be typed or pasted.</P>
              <CodeBlock code="chrome://extensions" className="mt-3" />
            </SubStep>

            <SubStep n="c" title="Turn on Developer mode, then click Load unpacked">
              <P>
                The Developer mode switch is in the top right corner. Turning it on shows a row of buttons; Load
                unpacked is the first one, on the left.
              </P>
              <ExtensionsPageSketch />
            </SubStep>

            <SubStep n="d" title="Pick the leeview-extension folder">
              <P>
                Choose the folder that has <Code>manifest.json</Code> directly inside it. Windows often unzips into a
                folder inside a folder of the same name: if so, pick the inner one.
              </P>
            </SubStep>

            <SubStep n="e" title="Pin it">
              <P>
                Click the puzzle-piece icon next to the address bar and pin LeeView. Its popup shows whether the
                extension can reach the server.
              </P>
            </SubStep>

            <Check>LeeView appears in the list of extensions, switched on, with no errors.</Check>
          </Step>

          <Step id="interview" n={4} title="Your first interview">
            <P>
              Open any problem, for example <A href="https://leetcode.com/problems/two-sum/">Two Sum</A>. The LeeView
              panel appears in the bottom right corner of the page. You can drag it anywhere.
            </P>
            <LeetCodeSketch />
            <ol className="mt-5 flex flex-col gap-2 text-[14px] leading-relaxed text-text-2">
              <Bit>
                Click <B>Start interview</B>.
              </Bit>
              <Bit>
                Chrome asks to use your microphone. Click <B>Allow</B>.
              </Bit>
              <Bit>
                Chrome may also ask whether leetcode.com may reach devices on your local network. Click <B>Allow</B>:
                that is how the extension reaches LeeView on your computer.
              </Bit>
              <Bit>Explain your approach out loud and code in the LeetCode editor as usual. End the interview to get your score.</Bit>
            </ol>
            <Check>
              The debrief appears when you finish, and every interview is saved in the dashboard at localhost:8000.
            </Check>
          </Step>

          <Section id="update" title="Updating">
            <P>Get the new version and remove the old container. Your data is in the volume, so it is kept:</P>
            <CodeBlock code={UPDATE} className="mt-4" />
            <P className="mt-4">
              Then run the command from step 1 again. For a new extension, unzip it over the old folder and click the
              reload arrow on LeeView's card in chrome://extensions.
            </P>
          </Section>

          <Section id="help" title="If something is wrong">
            <dl className="flex flex-col">
              <Problem title="The panel says the server isn't responding">
                Check that Docker Desktop is running and the container is up: <Code>docker ps</Code> should list
                leeview. If it is stopped, run <Code>docker start leeview</Code>.
              </Problem>
              <Problem title="No panel on LeetCode">
                Reload the problem page after adding the extension, and check that LeeView is switched on in
                chrome://extensions. It only appears on leetcode.com/problems pages.
              </Problem>
              <Problem title="I clicked Block on the microphone or local network question">
                Click the icon at the left of the address bar on leetcode.com, open Site settings, and set Microphone
                and Local network access to Allow. Then reload the page.
              </Problem>
              <Problem title="Port 8000 is already in use">
                Run step 1 with <Code>-p 127.0.0.1:9000:8000</Code> instead. Then open LeeView's popup, go to
                Advanced: server address, and enter <Code>http://localhost:9000</Code>.
              </Problem>
              <Problem title="The interviewer never answers">
                Open Settings in the dashboard and check that the model key, base URL and model id are right. Try a
                different model: some free ones are too slow or too weak.
              </Problem>
            </dl>
            <P className="mt-6">
              Still stuck? <A href={`${REPO_URL}/issues`}>Open an issue on GitHub</A> with what you see.
            </P>
          </Section>
        </main>
      </div>

      <footer className="mt-20 border-t border-line">
        <div className="mx-auto flex max-w-[1200px] flex-col gap-6 px-5 py-8 text-[13px] text-text-3 sm:flex-row sm:items-center sm:justify-between sm:px-8">
          <Brand size={24} />
          <nav aria-label="Footer" className="flex flex-wrap items-center gap-x-6 gap-y-2">
            {[...sectionLinks(false), ["Docs", DOCS_URL], ["GitHub", REPO_URL]].map(([label, href]) => (
              <a key={label} href={href} className="transition-colors hover:text-text-1">
                {label}
              </a>
            ))}
            <span>MIT licence. Not affiliated with LeetCode.</span>
          </nav>
        </div>
      </footer>
    </div>
  );
}

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <section id={id} className="mt-16 scroll-mt-24 border-t border-line pt-10 sm:mt-20">
      <h2 className="font-display text-[28px] leading-tight tracking-[-0.02em] text-text-1 sm:text-[32px]">{title}</h2>
      <div className="mt-5">{children}</div>
    </section>
  );
}

function Step({ id, n, title, children }: { id: string; n: number; title: string; children: ReactNode }) {
  return (
    <section id={id} className="mt-16 scroll-mt-24 border-t border-line pt-10 sm:mt-20">
      <div className="flex items-baseline gap-4">
        <span aria-hidden="true" className="font-display text-[40px] leading-none tabular-nums text-signal">
          {n}
        </span>
        <h2 className="font-display text-[28px] leading-tight tracking-[-0.02em] text-text-1 sm:text-[32px]">
          <span className="sr-only">Step {n}: </span>
          {title}
        </h2>
      </div>
      <div className="mt-5">{children}</div>
    </section>
  );
}

function SubStep({ n, title, children }: { n: string; title: string; children: ReactNode }) {
  return (
    <div className="mt-8 flex gap-4">
      <span
        aria-hidden="true"
        className="grid h-7 w-7 shrink-0 place-items-center rounded-full border border-line-2 text-[13px] text-text-2"
      >
        {n}
      </span>
      <div className="min-w-0 flex-1">
        <h3 className="text-[17px] font-medium leading-7 text-text-1">{title}</h3>
        <div className="mt-1.5">{children}</div>
      </div>
    </div>
  );
}

function P({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <p className={`text-pretty text-[15px] leading-relaxed text-text-2 ${className}`}>{children}</p>;
}

function B({ children }: { children: ReactNode }) {
  return <strong className="font-medium text-text-1">{children}</strong>;
}

function A({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a href={href} className="text-text-1 underline decoration-line-2 underline-offset-4 transition-colors hover:decoration-signal">
      {children}
    </a>
  );
}

function Code({ children }: { children: ReactNode }) {
  return (
    <code className="rounded-chip bg-ink-2 px-1.5 py-0.5 font-mono text-[12.5px] text-text-1 [overflow-wrap:anywhere]">
      {children}
    </code>
  );
}

function Bit({ children }: { children: ReactNode }) {
  return (
    <li className="flex gap-3">
      <span aria-hidden="true" className="mt-[0.6em] h-1 w-1 shrink-0 rounded-full bg-text-3" />
      <span className="min-w-0">{children}</span>
    </li>
  );
}

function Need({ title, children }: { title: string; children: ReactNode }) {
  return (
    <li className="rounded-card border border-line-2 bg-ink-1 p-4">
      <p className="text-[15px] font-medium text-text-1">{title}</p>
      <p className="mt-1 text-[14px] leading-relaxed text-text-2">{children}</p>
    </li>
  );
}

function Check({ children }: { children: ReactNode }) {
  return (
    <p className="mt-6 flex gap-3 rounded-card bg-ok-soft px-4 py-3 text-[14px] leading-relaxed text-text-1">
      <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true" className="mt-[3px] shrink-0 text-ok">
        <path d="M3.5 8.5l3 3 6-7" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      <span className="min-w-0">
        <span className="sr-only">Check: </span>
        {children}
      </span>
    </p>
  );
}

function Problem({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="border-b border-line py-5 first:pt-0 last:border-b-0">
      <dt className="text-[15px] font-medium text-text-1">{title}</dt>
      <dd className="mt-1.5 text-[14px] leading-relaxed text-text-2">{children}</dd>
    </div>
  );
}

/** A drawing of chrome://extensions with the two things to click ringed in signal orange. */
function ExtensionsPageSketch() {
  return (
    <figure className="mt-4 overflow-hidden rounded-card border border-line-2 bg-ink-1" aria-label="Sketch of the Chrome extensions page">
      <div className="flex items-center gap-2 border-b border-line-2 bg-ink-2 px-3 py-2">
        <span className="h-2.5 w-2.5 rounded-full bg-ink-3" />
        <span className="h-2.5 w-2.5 rounded-full bg-ink-3" />
        <span className="ml-2 min-w-0 flex-1 truncate rounded-full bg-ink-0 px-3 py-1 font-mono text-[11px] text-text-3">
          chrome://extensions
        </span>
      </div>
      <div className="flex items-center justify-between gap-3 px-4 pt-4">
        <span className="text-[15px] text-text-1">Extensions</span>
        <span className="relative flex items-center gap-2 rounded-full px-2 py-1 ring-2 ring-signal">
          <span className="whitespace-nowrap text-[12px] text-text-1">Developer mode</span>
          <span className="flex h-4 w-7 items-center justify-end rounded-full bg-signal px-0.5">
            <span className="h-3 w-3 rounded-full bg-ink-0" />
          </span>
          <Marker n={1} className="-right-2 -top-3" />
        </span>
      </div>
      <div className="flex flex-wrap gap-2 px-4 pb-5 pt-4">
        <span className="relative rounded-btn px-3 py-1.5 text-[12px] font-medium text-text-1 ring-2 ring-signal">
          Load unpacked
          <Marker n={2} className="-left-2 -top-3" />
        </span>
        <span className="rounded-btn border border-line-2 px-3 py-1.5 text-[12px] text-text-3">Pack extension</span>
        <span className="rounded-btn border border-line-2 px-3 py-1.5 text-[12px] text-text-3">Update</span>
      </div>
      <figcaption className="border-t border-line-2 px-4 py-2.5 text-[12px] text-text-3">
        1: switch on Developer mode. 2: click Load unpacked.
      </figcaption>
    </figure>
  );
}

function Marker({ n, className }: { n: number; className: string }) {
  return (
    <span
      aria-hidden="true"
      className={`absolute grid h-5 w-5 place-items-center rounded-full bg-signal text-[11px] font-medium text-signal-ink ${className}`}
    >
      {n}
    </span>
  );
}

/** A drawing of a LeetCode problem page with the LeeView panel in its corner. */
function LeetCodeSketch() {
  return (
    <figure className="mt-4 overflow-hidden rounded-card border border-line-2 bg-ink-1" aria-label="Sketch of a LeetCode problem with the LeeView panel">
      <div className="flex items-center gap-2 border-b border-line-2 bg-ink-2 px-3 py-2">
        <span className="h-2.5 w-2.5 rounded-full bg-ink-3" />
        <span className="h-2.5 w-2.5 rounded-full bg-ink-3" />
        <span className="ml-2 min-w-0 flex-1 truncate rounded-full bg-ink-0 px-3 py-1 font-mono text-[11px] text-text-3">
          leetcode.com/problems/two-sum
        </span>
      </div>
      <div className="relative grid h-[210px] grid-cols-2 gap-3 p-3">
        <div className="flex flex-col gap-2 rounded-btn bg-ink-2 p-3">
          <span className="text-[13px] text-text-1">1. Two Sum</span>
          <span className="h-1.5 w-full rounded-full bg-ink-3" />
          <span className="h-1.5 w-5/6 rounded-full bg-ink-3" />
          <span className="h-1.5 w-2/3 rounded-full bg-ink-3" />
        </div>
        <div className="flex flex-col gap-2 rounded-btn bg-ink-2 p-3 font-mono text-[11px] text-text-3">
          <span>class Solution:</span>
          <span className="pl-3">def twoSum(...):</span>
        </div>
        <div className="absolute bottom-3 right-3 w-[150px] rounded-card border border-line-2 bg-ink-0 p-3 shadow-[0_12px_30px_rgba(0,0,0,0.5)] ring-2 ring-signal">
          <span className="block text-[12px] font-medium text-text-1">LeeView</span>
          <span className="mt-2 block rounded-btn bg-signal px-2 py-1.5 text-center text-[11px] font-medium text-signal-ink">
            Start interview
          </span>
        </div>
      </div>
    </figure>
  );
}
