import { useCallback, useEffect, useState } from "react";
import { sessionsApi } from "../services/api";
import { normaliseSession } from "../lib/normalise";
import type { InterviewSession } from "../types";

interface State {
  interviews: InterviewSession[];
  loading: boolean;
  error: string | null;
}

export function useInterviews() {
  const [state, setState] = useState<State>({ interviews: [], loading: true, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    setState((s) => ({ ...s, loading: true, error: null }));

    // Newest first, as the server returns them.
    sessionsApi.all().then(
      (rows) => {
        if (active) setState({ interviews: rows.map(normaliseSession), loading: false, error: null });
      },
      (err: Error) => {
        if (active) setState({ interviews: [], loading: false, error: err.message });
      },
    );

    return () => {
      active = false;
    };
  }, [attempt]);

  const reload = useCallback(() => setAttempt((n) => n + 1), []);

  return { interviews: state.interviews, loading: state.loading, error: state.error, reload };
}
