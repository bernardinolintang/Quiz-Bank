import create from 'zustand'
import { persist } from 'zustand/middleware'
// npm i cors
// 'cors' is not needed in frontend code

type User = { email?: string, role?: 'instructor'|'admin'|'guest' }

type AuthState = {
  token: string | null
  user: User | null
  setToken: (t: string | null) => void
  logout: () => void
  setUser: (u: User | null) => void
}

export const useAuth = create<AuthState>()(
  persist<AuthState>((set: (s: Partial<AuthState>) => void) => ({
    token: null,
    user: null,
    setToken: (t: string | null) => set({ token: t }),
    logout: () => set({ token: null, user: null }),
    setUser: (u: User | null) => set({ user: u })
  }), { 
    name: 'jwt', 
    partialize: (s: AuthState) => ({
      token: s.token,
      user: s.user,
      setToken: s.setToken,
      logout: s.logout,
      setUser: s.setUser
    }) 
  })
)

// Removed Express app.use(cors(...)) as it's not applicable in frontend code

export default useAuth


