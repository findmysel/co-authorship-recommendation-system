import axios from 'axios'

// Use absolute path for offline deployment (bypasses Vite proxy requirement)
const API_BASE = 'http://localhost:8000/api'

export const http = axios.create({ baseURL: API_BASE })

http.interceptors.request.use((config) => {
	const token = localStorage.getItem('token')
	if (token) config.headers = { ...(config.headers || {}), Authorization: `Bearer ${token}` }
	return config
})

export function setToken(token: string | null) {
	if (!token) localStorage.removeItem('token')
	else localStorage.setItem('token', token)
}

export function getToken(): string | null {
	return localStorage.getItem('token')
}


