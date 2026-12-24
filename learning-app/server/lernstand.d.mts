import type { IncomingMessage, ServerResponse } from "node:http";
/** Encrypted learning progress of the study app, see lernstand.mjs. Resolves to false when the request is not for it. */
export function lernstand(o: { dir: string; maxBytes?: number; maxTotal?: number; newPerHour?: number; perMinute?: number; keepDays?: number }):
  (req: IncomingMessage, res: ServerResponse, ip?: string) => Promise<boolean>;
