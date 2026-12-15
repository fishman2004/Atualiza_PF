import type { Agenda } from './agenda';
export interface Rule {
  kind: 'today' | 'text';
  sheet: string;
  cell: string;
  expected: string;
}
export interface FileItem {
  id: string;
  path: string;
  name: string;
  group: string;
  agenda: Agenda;
  enabled: boolean;
  due: number;
  timeout: number;
  backup: boolean;
  rule: Rule | null;
  status: string;
  success: number;
  message: string;
  retry: number;
}
export interface Job {
  id: string;
  attempt: number;
  source: string;
  stage: string;
  start: number;
}
export interface Log extends Job {
  name: string;
  path: string;
  status: string;
  message: string;
  end: number;
}
export interface Snapshot {
  files: FileItem[];
  paused: boolean;
  hold: boolean;
  notify: boolean;
  theme: string;
  active: Job | null;
  queue: Job[];
  history: Log[];
  startup: boolean;
  tray: boolean;
  error: string;
  now: number;
}
export type Cmd = (op: string, data?: Record<string, unknown>) => Promise<boolean>;
declare global {
  interface Window {
    pywebview?: {
      api: {
        status: () => Promise<Snapshot>;
        request: (op: string, data: unknown) => Promise<{ ok: boolean; message: string }>;
      };
    };
    solicitarSaida?: () => void;
  }
}
