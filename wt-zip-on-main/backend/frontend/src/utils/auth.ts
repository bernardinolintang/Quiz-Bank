export function getToken(): string | null {
  return localStorage.getItem('jwt')
}

export function setToken(token: string){
  localStorage.setItem('jwt', token)
}

export function clearToken(){
  localStorage.removeItem('jwt')
}

export function isAuthenticated(): boolean {
  return !!getToken()
}
