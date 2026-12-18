import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

const AUTH_PUBLIC_PATHS = ['/auth/login/', '/auth/register/', '/auth/refresh/'];

// Single-flight promise so concurrent 401 responses share one refresh request
let refreshPromise = null;

client.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    const isPublicAuth = AUTH_PUBLIC_PATHS.some((path) => config.url?.includes(path));
    if (token && !isPublicAuth) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    const isPublicAuth = AUTH_PUBLIC_PATHS.some((path) => originalRequest?.url?.includes(path));

    if (error.response?.status === 401 && !isPublicAuth && !originalRequest?._retry) {
      originalRequest._retry = true;

      try {
        if (!refreshPromise) {
          const refreshToken = localStorage.getItem('refresh_token');
          if (!refreshToken) {
            throw new Error('No refresh token');
          }
          refreshPromise = axios
            .post(`${API_BASE_URL}/auth/refresh/`, { refresh: refreshToken })
            .then((res) => {
              const { access, refresh } = res.data;
              localStorage.setItem('access_token', access);
              if (refresh) {
                localStorage.setItem('refresh_token', refresh);
              }
              return access;
            })
            .finally(() => {
              refreshPromise = null;
            });
        }

        const newAccess = await refreshPromise;
        originalRequest.headers.Authorization = `Bearer ${newAccess}`;
        return client(originalRequest);
      } catch {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        if (window.location.pathname !== '/login' && window.location.pathname !== '/register') {
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    }

    return Promise.reject(error);
  }
);

export default client;
