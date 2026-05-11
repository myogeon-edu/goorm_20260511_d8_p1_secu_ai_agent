import { create } from "zustand";

type UiState = {
  auditAgentFilter: string;
  auditTypeFilter: string;
  setAuditAgentFilter: (v: string) => void;
  setAuditTypeFilter: (v: string) => void;
};

export const useUiStore = create<UiState>((set) => ({
  auditAgentFilter: "",
  auditTypeFilter: "",
  setAuditAgentFilter: (v) => set({ auditAgentFilter: v }),
  setAuditTypeFilter: (v) => set({ auditTypeFilter: v }),
}));
