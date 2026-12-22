import { create } from "zustand";
import { persist } from "zustand/middleware";
import { api } from "@/lib/api";
import type { TokenResponse, User } from "@/types";

export interface RegisterPayload {
  email: string;
  password: string;
  full_name?: string;
  organization?: string;
  role?: string;
}

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (data: RegisterPayload) => Promise<void>;
  fetchMe: () => Promise<User | null>;
  logout: () => void;
}

function cleanEmail(email: string): string {
  return email.trim().toLowerCase();
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,

      fetchMe: async () => {
        try {
          const { data } = await api.get<User>("/auth/me");
          set({ user: data });
          return data;
        } catch {
          return get().user;
        }
      },

      login: async (email, password) => {
        const { data } = await api.post<TokenResponse>("/auth/login", {
          email: cleanEmail(email),
          password,
        });
        localStorage.setItem("access_token", data.access_token);
        localStorage.setItem("refresh_token", data.refresh_token);
        set({ accessToken: data.access_token, refreshToken: data.refresh_token });

        // Populate the profile for the dashboard. The tokens are already
        // valid, so a profile hiccup must not fail an otherwise good login.
        await get().fetchMe();
      },

      register: async (payload) => {
        const cleaned: RegisterPayload = {
          email: cleanEmail(payload.email),
          password: payload.password,
          full_name: payload.full_name?.trim() || undefined,
          organization: payload.organization?.trim() || undefined,
          role: payload.role || "QS_PROFESSIONAL",
        };

        await api.post("/auth/register", cleaned);

        try {
          await get().login(cleaned.email, cleaned.password);
        } catch {
          throw new Error(
            "Your account was created, but automatic sign-in failed. Please sign in with your email and password."
          );
        }
      },

      logout: () => {
        localStorage.removeItem("access_token");
        localStorage.removeItem("refresh_token");
        set({ user: null, accessToken: null, refreshToken: null });
      },
    }),
    { name: "auth-store", partialize: (s) => ({ user: s.user }) }
  )
);
