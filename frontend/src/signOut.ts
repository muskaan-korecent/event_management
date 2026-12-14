import type { ComputedRef, InjectionKey } from 'vue'

export interface SignOutContext {
  loading: ComputedRef<boolean>
  signOut: () => void
}

export const signOutKey: InjectionKey<SignOutContext> = Symbol('signOut')
