import axios, { type AxiosInstance, type AxiosRequestConfig, type AxiosResponse } from 'axios';

interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
}

const request: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  timeout: 10000,
});

request.interceptors.response.use(
  (response: AxiosResponse<ApiResponse<unknown>>) => {
    const res = response.data;
    if (res.code !== 0) {
      console.error('API Error:', res.message);
      return Promise.reject(new Error(res.message || 'Error'));
    }
    // Return the full response, data extraction happens in wrapper methods
    return response as AxiosResponse;
  },
  (error) => {
    console.error('Request Error:', error.message);
    return Promise.reject(error);
  }
);

// Create typed request wrapper
export interface TypedRequest {
  get<T>(url: string, config?: AxiosRequestConfig): Promise<T>;
  post<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T>;
  put<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T>;
  delete<T>(url: string, config?: AxiosRequestConfig): Promise<T>;
}

const typedRequest: TypedRequest = {
  get: async <T>(url: string, config?: AxiosRequestConfig) => {
    const response = await request.get<ApiResponse<T>>(url, config);
    return response.data.data;
  },
  post: async <T>(url: string, data?: unknown, config?: AxiosRequestConfig) => {
    const response = await request.post<ApiResponse<T>>(url, data, config);
    return response.data.data;
  },
  put: async <T>(url: string, data?: unknown, config?: AxiosRequestConfig) => {
    const response = await request.put<ApiResponse<T>>(url, data, config);
    return response.data.data;
  },
  delete: async <T>(url: string, config?: AxiosRequestConfig) => {
    const response = await request.delete<ApiResponse<T>>(url, config);
    return response.data.data;
  },
};

export default typedRequest;