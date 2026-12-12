import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { keysApi, type KeysResponse } from "../services/api";
import { useExtensionInstalled } from "../hooks/useExtensionInstalled";
import { buttonClass } from "./ui/Button";
import { Card } from "./ui/Card";
import { EXTENSION_URL } from "./ExtensionAction";

/** The steps for loading the downloaded extension into Chrome, which every install does once. */
export const LOAD_UNPACKED_STEPS = [
  "Unzip the download somewhere you will keep it.",
  "Open chrome://extensions and turn on Developer mode, top right.",
  "Click Load unpacked and choose the unzipped folder.",
];

/** What a fresh install still lacks, or null when it can run an interview. */
export function missingSetup(keys: KeysResponse["keys"]): string | null {
  const model = keys.nvidia_nim.saved || keys.openrouter.saved || keys.openai_compatible.saved;
  const voice = keys.deepgram.saved;
  if (model && voice) return null;
  if (!model && !voice) return "Add a Deepgram key and a model key to start interviewing.";
  return voice ? "Add a model key to start interviewing." : "Add a Deepgram key to start interviewing.";
}

/** Shown on the overview until the keys an interview needs are saved. */
export function FirstRunPrompt() {
  const [missing, setMissing] = useState<string | null>(null);
  const installed = useExtensionInstalled();

  useEffect(() => {
    let active = true;
    keysApi
      .list()
      .then((data) => active && setMissing(missingSetup(data.keys)))
      .catch(() => {
        // The overview reports a server it cannot reach; this prompt stays out of the way.
      });
    return () => {
      active = false;
    };
  }, []);

  if (!missing) return null;

  return (
    <Card className="grid gap-6 border-signal/30 p-6 sm:p-8 md:grid-cols-[1fr_1.1fr]">
      <div className="flex flex-col items-start gap-3">
        <h2 className="font-display text-[26px] leading-tight text-text-1">Finish setting up LeeView</h2>
        <p className="max-w-[40ch] text-[15px] leading-relaxed text-text-2">{missing}</p>
        <Link to="/profile" className={buttonClass("primary", "md")}>
          Open Settings
        </Link>
      </div>
      {!installed && (
        <div>
          <p className="text-[15px] font-medium text-text-1">Then add the extension to Chrome</p>
          <ol className="mt-3 flex list-decimal flex-col gap-2 pl-5 text-[14px] leading-relaxed text-text-2">
            <li>
              <a href={EXTENSION_URL} download className="text-text-1 underline underline-offset-4">
                Download the extension
              </a>
              .
            </li>
            {LOAD_UNPACKED_STEPS.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
      )}
    </Card>
  );
}
