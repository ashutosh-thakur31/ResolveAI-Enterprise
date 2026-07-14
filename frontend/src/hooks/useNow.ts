import { useEffect, useState } from "react";

/** Returns a Date that updates every `intervalMs`, used to drive live countdowns. */
export function useNow(intervalMs = 30000): Date {
  const [now, setNow] = useState(new Date());

  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), intervalMs);
    return () => clearInterval(id);
  }, [intervalMs]);

  return now;
}
