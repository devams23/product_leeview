import { useCallback, useEffect, useState } from "react";
import { ApiError, sessionsApi } from "../services/api";
import { normaliseSession } from "../lib/normalise";
import type { InterviewSession } from "../types";

interface State {
  session: InterviewSession | null;
  loading: boolean;
  error: string | null;
  notFound: boolean;
}

/** Loads one session with its debrief, transcript (by timestamp) and code snapshots (by capture time). */
export function useSession(id: string | undefined) {
  const [state, setState] = useState<State>({ session: null, loading: true, error: null, notFound: false });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (!id) {
      setState({ session: null, loading: false, error: null, notFound: true });
      return;
    }
    let active = true;
    setState({ session: null, loading: true, error: null, notFound: false });

    sessionsApi.get(id).then(
      (data) => {
        if (!active) return;
        // The server returns the transcript and snapshots in the order they were written.
        const session = normaliseSession(data);
        setState({ session, loading: false, error: null, notFound: false });
      },
      (err: Error) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 404) {
          setState({ session: null, loading: false, error: null, notFound: true });
          return;
        }
        setState({ session: null, loading: false, error: err.message, notFound: false });
      },
    );

    return () => {
      active = false;
    };
  }, [id, attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);

  return { ...state, reload };
}
