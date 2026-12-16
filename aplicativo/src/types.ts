import type { Agenda } from './agenda';
export interface Rule {
  kind: 'today' | 'text';
  sheet: string;
  cell: string;
  expected: string;
}
export interface FileItem {
  watch?: string | null;
  watchInfo?: string;
  watchState?: string;
  checked?: number;
  needs_test?: boolean;
  requires: string[];
  keep: number;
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
  waiting: string[];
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
  revision: number;
  files: FileItem[];
  paused: boolean;
  hold: boolean;
  notify: boolean;
  notifySuccess?: boolean;
  profileCopy?: number;
  interrupted?: string[];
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
export type TransferItem = {
  path: string;
  group: string;
  skip: boolean;
  linked: number;
  watch: string | null;
  backup: boolean;
  keep: number;
};
export type CheckResult = {
  id: string;
  path: string;
  status: 'new' | 'same' | 'changed' | 'missing' | 'access' | 'invalid' | 'readonly';
};
declare global {
  interface Window {
    pywebview?: {
      api: {
        pick_source: (key: string) => Promise<string | null>;
        preview_routines: () => Promise<{
          error?: string;
          token?: string;
          items?: TransferItem[];
        } | null>;
        performance: (days: number) => Promise<import('./performance').Report>;
        inspect_files: (ids: string[]) => Promise<CheckResult[]>;
        locate: (key: string) => Promise<{ path: string; token: string } | null>;
        versions: (
          key: string,
        ) => Promise<{ items?: { name: string; date: string; bytes: number }[]; error?: string }>;
        status: () => Promise<Snapshot>;
        request: (op: string, data: unknown) => Promise<{ ok: boolean; message: string }>;
      };
    };
    solicitarSaida?: () => void;
  }
}
