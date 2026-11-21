import {
  HealthResponse,
  BlockchainStatusResponse,
  ValidateCredentialResponse,
  RegisterCredentialResponse,
  RevokeCredentialResponse,
  VerifyHashResponse,
  SkillAnalysisResponse,
  TokenResponse,
  UserProfile,
  CredentialHistoryResponse,
  SepoliaHistoryResponse,
  DashboardStatistics,
  ResumeProfile,
  ResumeProfileResponse,
} from '../types';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

class ApiError extends Error {
  status: number;
  data: any;

  constructor(message: string, status: number, data?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

let authToken: string | null = localStorage.getItem('blockintel_token');

export const setAuthToken = (token: string | null) => {
  authToken = token;
  if (token) {
    localStorage.setItem('blockintel_token', token);
  } else {
    localStorage.removeItem('blockintel_token');
  }
};

export const getAuthToken = (): string | null => {
  return authToken;
};

async function handleResponse<T>(response: Response): Promise<T> {
  const contentType = response.headers.get('content-type');
  const isJson = contentType && contentType.includes('application/json');

  let data: any = null;
  if (isJson) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  } else {
    data = await response.text();
  }

  if (!response.ok) {
    let errorMessage = `HTTP Error ${response.status}`;
    if (data && typeof data === 'object') {
      if (typeof data.detail === 'string') {
        errorMessage = data.detail;
      } else if (Array.isArray(data.detail)) {
        errorMessage = data.detail.map((err: any) => err.msg || JSON.stringify(err)).join(', ');
      } else if (data.message) {
        errorMessage = data.message;
      }
    } else if (typeof data === 'string' && data.length > 0) {
      errorMessage = data;
    }

    throw new ApiError(errorMessage, response.status, data);
  }

  return data as T;
}

function getAuthHeaders(headers: Record<string, string> = {}): Record<string, string> {
  const finalHeaders = { ...headers };
  if (authToken) {
    finalHeaders['Authorization'] = `Bearer ${authToken}`;
  }
  return finalHeaders;
}

export const api = {
  getBaseUrl(): string {
    return API_BASE_URL;
  },

  // ---------------------------------------------------------------------------
  // Authentication & User Management
  // ---------------------------------------------------------------------------

  async login(email: string, password: string): Promise<TokenResponse> {
    const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email, password }),
    });
    const data = await handleResponse<TokenResponse>(response);
    setAuthToken(data.access_token);
    return data;
  },

  async getMe(): Promise<UserProfile> {
    const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
      headers: getAuthHeaders(),
    });
    return await handleResponse<UserProfile>(response);
  },

  async logout(): Promise<void> {
    try {
      await fetch(`${API_BASE_URL}/api/auth/logout`, {
        method: 'POST',
        headers: getAuthHeaders(),
      });
    } catch {
      // Ignore network errors during logout
    } finally {
      setAuthToken(null);
    }
  },

  async listUsers(): Promise<UserProfile[]> {
    const response = await fetch(`${API_BASE_URL}/api/auth/users`, {
      headers: getAuthHeaders(),
    });
    return await handleResponse<UserProfile[]>(response);
  },

  async createUser(userData: {
    name: string;
    email: string;
    password: string;
    role: 'issuer' | 'viewer' | 'recruiter';
  }): Promise<UserProfile> {
    const response = await fetch(`${API_BASE_URL}/api/auth/users`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(userData),
    });
    return await handleResponse<UserProfile>(response);
  },

  async updateUserStatus(userId: string, isActive: boolean): Promise<UserProfile> {
    const response = await fetch(`${API_BASE_URL}/api/auth/users/${userId}/status`, {
      method: 'PATCH',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ is_active: isActive }),
    });
    return await handleResponse<UserProfile>(response);
  },

  async updateUserRole(userId: string, role: string): Promise<UserProfile> {
    const response = await fetch(`${API_BASE_URL}/api/auth/users/${userId}/role`, {
      method: 'PATCH',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ role }),
    });
    return await handleResponse<UserProfile>(response);
  },

  // ---------------------------------------------------------------------------
  // Core System & Blockchain
  // ---------------------------------------------------------------------------

  async getHealth(): Promise<HealthResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/health`);
      return await handleResponse<HealthResponse>(response);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      throw new ApiError(`Unable to connect to backend at ${API_BASE_URL}.`, 0);
    }
  },

  async getBlockchainStatus(): Promise<BlockchainStatusResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/api/blockchain/status`);
      return await handleResponse<BlockchainStatusResponse>(response);
    } catch (err: any) {
      if (err instanceof ApiError) throw err;
      throw new ApiError('Failed to fetch blockchain status. Backend or RPC unreachable.', 0);
    }
  },

  async validateCredential(file: File): Promise<ValidateCredentialResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/api/credentials/validate`, {
      method: 'POST',
      body: formData,
    });

    return await handleResponse<ValidateCredentialResponse>(response);
  },

  async registerCredentialUpload(file: File): Promise<RegisterCredentialResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/api/blockchain/register-upload`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });

    return await handleResponse<RegisterCredentialResponse>(response);
  },

  async revokeCredential(sha256Hash: string): Promise<RevokeCredentialResponse> {
    const response = await fetch(`${API_BASE_URL}/api/blockchain/revoke`, {
      method: 'POST',
      headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify({ sha256_hash: sha256Hash.trim() }),
    });

    return await handleResponse<RevokeCredentialResponse>(response);
  },

  async verifyCredentialHash(sha256Hash: string): Promise<VerifyHashResponse> {
    const response = await fetch(`${API_BASE_URL}/api/blockchain/verify`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        sha256_hash: sha256Hash.trim(),
      }),
    });

    return await handleResponse<VerifyHashResponse>(response);
  },

  async analyzeSkills(text: string): Promise<SkillAnalysisResponse> {
    const response = await fetch(`${API_BASE_URL}/api/credentials/analyze-skills`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        text,
      }),
    });

    return await handleResponse<SkillAnalysisResponse>(response);
  },

  // ---------------------------------------------------------------------------
  // History & Statistics
  // ---------------------------------------------------------------------------

  async getHistory(page: number = 1, limit: number = 10, query?: string): Promise<CredentialHistoryResponse> {
    const params = new URLSearchParams();
    params.set('page', String(page));
    params.set('limit', String(limit));
    if (query && query.trim()) {
      params.set('query', query.trim());
    }

    const response = await fetch(`${API_BASE_URL}/api/credentials/history?${params.toString()}`, {
      headers: getAuthHeaders(),
    });

    return await handleResponse<CredentialHistoryResponse>(response);
  },

  async getSepoliaHistory(page: number = 1, limit: number = 10, query?: string): Promise<SepoliaHistoryResponse> {
    const params = new URLSearchParams();
    params.set('page', String(page));
    params.set('limit', String(limit));
    if (query && query.trim()) {
      params.set('query', query.trim());
    }

    const response = await fetch(`${API_BASE_URL}/api/blockchain/history?${params.toString()}`);
    return await handleResponse<SepoliaHistoryResponse>(response);
  },

  async getCredentialDetails(hash: string): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/credentials/details/${hash.trim()}`, {
      headers: getAuthHeaders(),
    });
    return await handleResponse<any>(response);
  },

  async getStatistics(): Promise<DashboardStatistics> {
    const response = await fetch(`${API_BASE_URL}/api/credentials/statistics`, {
      headers: getAuthHeaders(),
    });
    return await handleResponse<DashboardStatistics>(response);
  },

  // ---------------------------------------------------------------------------
  // Resume Profile & Linked Certificates
  // ---------------------------------------------------------------------------

  async uploadResumeForProfile(file: File, targetUserId?: string): Promise<ResumeProfileResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const query = targetUserId ? `?target_user_id=${encodeURIComponent(targetUserId)}` : '';
    const response = await fetch(`${API_BASE_URL}/api/profile/resume${query}`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });

    return await handleResponse<ResumeProfileResponse>(response);
  },

  async getMyProfile(): Promise<ResumeProfile> {
    const response = await fetch(`${API_BASE_URL}/api/profile/me`, {
      headers: getAuthHeaders(),
    });
    return await handleResponse<ResumeProfile>(response);
  },

  async getProfilePreview(token: string): Promise<Blob> {
    const response = await fetch(
      `${API_BASE_URL}/api/profile/preview/${encodeURIComponent(token)}`,
      { headers: getAuthHeaders() },
    );
    if (!response.ok) {
      throw new ApiError('Preview is no longer available.', response.status);
    }
    return await response.blob();
  },

  async scoreResumesBulk(formData: FormData): Promise<any> {
    const response = await fetch(`${API_BASE_URL}/api/profile/score-resumes-bulk`, {
      method: 'POST',
      headers: getAuthHeaders(),
      body: formData,
    });
    return await handleResponse<any>(response);
  },
};

export { ApiError };
