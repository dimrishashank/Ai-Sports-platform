/**
 * Centralized API client for the Flask backend.
 * Auto-attaches JWT token, handles errors, and provides typed API methods.
 */

const API_BASE = '/api';

export interface ApiUser {
  id: string;
  name: string;
  email: string;
  dob?: string;
  age?: number;
  gender?: string;
  location?: string;
  role: 'athlete' | 'admin' | 'headadmin';
  admin_id?: string;
  status?: string;
  profile_photo?: string;
  created_at?: string;
}

export interface ApiAdminSummary {
  id: string;
  admin_id: string;
  name: string;
  email: string;
  status: string;
  created_at: string;
}

export interface ApiTestType {
  name: string;
  description: string;
  duration: string;
  unit: string;
  icon: string;
  status?: string;
}

export interface ApiTestHistoryItem {
  id: string;
  type: string;
  score: number;
  percentile: number;
  rating: string;
  date: string;
  unit?: string;
  status: 'pending' | 'approved' | 'flagged' | string;
  ai_verdict?: string;
  ai_confidence?: number;
  videoKey?: string | null;
}

export interface ApiTestSubmitResult {
  id: string;
  testType: string;
  score: number;
  percentile: number;
  rating: string;
  duration?: number;
  date: string;
  ai_verdict?: string;
  ai_confidence?: number;
  ai_flags?: string[];
  status?: string;
}

export interface ApiAthleteSummary {
  id: string;
  name: string;
  email?: string;
  age?: number;
  gender?: string;
  location?: string;
  tests: number;
  avgPct: number;
  status: 'active' | 'flagged' | 'inactive' | string;
  profile_photo?: string;
}

export interface ApiAthleteDetail extends Omit<ApiAthleteSummary, 'tests'> {
  tests_count: number;
  bestPct: number;
  results: ApiTestHistoryItem[];
}

export interface ApiSubmission {
  id: string;
  name: string;
  profile_photo?: string;
  age: number;
  gender: string;
  loc: string;
  test: string;
  score: number;
  pct: number;
  date: string;
  status: 'pending' | 'approved' | 'flagged';
  hasVideo?: boolean;
  ai_verdict?: string;
  ai_confidence?: number;
  ai_auto?: boolean;
  ai_rep_count?: number;
  admin_rep_count?: number | null;
  verified_rep_count?: number;
}

export interface ApiLeaderboardEntry {
  rank: number;
  name: string;
  age?: number;
  age_group?: string;
  gender?: string;
  location?: string;
  profile_photo?: string;
  score: number;
  percentile: number;
}

export interface ApiAthleteStats {
  testsCompleted: number;
  avgPercentile: number;
  bestScore: number;
  overallRating: string;
}

export interface ApiAdminDashboardData {
  stats: {
    totalAthletes: number;
    totalTests: number;
    elitePerformers: number;
    flaggedCount: number;
  };
  trend: { month: string; value: number }[];
  recentSubmissions: {
    id: string;
    name: string;
    loc: string;
    profile_photo?: string;
    test: string;
    score: number;
    pct: number;
    status: string;
  }[];
}

export interface ApiSupportReply {
  message: string;
  sender_name: string;
  sender_role: string;
  date: string;
}

export interface ApiSupportMessage {
  id: string;
  name: string;
  profile_photo?: string;
  email: string;
  subject: string;
  message: string;
  status: string;
  isGuest: boolean;
  target_role: string;
  date: string;
  userId?: string | null;
  replies?: ApiSupportReply[];
}

export interface ApiNotification {
  id: string;
  title: string;
  message: string;
  sender: string;
  date: string;
  target: string;
  type: string;
  read: boolean;
}

export interface ApiTrainingUploadResult {
  test_type: string;
  label: string;
  reps_detected: number;
  expected_reps?: number | null;
  rep_difference?: number | null;
  frames_analyzed: number;
  visibility: number;
  smoothness: number;
  bilateral_score: number;
  stability: number;
}

export interface ApiTrainingStatusItem {
  test_type: string;
  correct_samples: number;
  foul_samples: number;
  total_samples: number;
  has_reference: boolean;
  last_trained: string | null;
}

export interface ApiTrainingSample {
  id: string;
  test_type: string;
  label: string;
  video_name: string;
  ai_rep_count: number;
  expected_reps: number | null;
  verified_rep_count: number;
  gdrive_file_id: string;
  frames_analyzed: number;
  visibility: number;
  smoothness: number;
  stability: number;
  bilateral_score: number;
  created_at: string;
}

export interface ApiClassifierStats {
  total_training_samples: number;
  correct_samples: number;
  foul_samples: number;
  samples_with_expected_reps: number;
  avg_rep_correction: number;
  min_samples_per_class: number;
  trained_models: Record<string, {
    test_type: string;
    trained_at: string;
    num_samples: number;
    accuracy: number;
    top_features: Array<{ name: string; importance: number } | [string, number]>;
  }>;
  per_test?: Record<string, {
    correct: number;
    foul: number;
    total: number;
    with_reps: number;
    avg_rep_correction: number;
  }>;
  can_train_form: boolean;
  can_train_reps: boolean;
}

function getToken(): string | null {
  return localStorage.getItem('sai_token');
}

function setToken(token: string) {
  localStorage.setItem('sai_token', token);
}

function clearToken() {
  localStorage.removeItem('sai_token');
  localStorage.removeItem('sai_user');
}

async function request<T = unknown>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  if (!(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (res.status === 401) {
    clearToken();
    window.location.href = '/login';
    throw new Error('Session expired');
  }

  const data = await res.json();

  if (!res.ok) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }

  return data as T;
}

function uploadWithProgress<T = unknown>(
  endpoint: string,
  formData: FormData,
  onProgress?: (pct: number) => void
): Promise<T> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${API_BASE}${endpoint}`);

    const token = getToken();
    if (token) {
      xhr.setRequestHeader('Authorization', `Bearer ${token}`);
    }

    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        const pct = Math.round((e.loaded / e.total) * 100);
        onProgress(pct);
      }
    };

    xhr.onload = () => {
      try {
        const data = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(data as T);
        } else if (xhr.status === 401) {
          clearToken();
          window.location.href = '/login';
          reject(new Error('Session expired'));
        } else {
          reject(new Error(data.error || `Upload failed (${xhr.status})`));
        }
      } catch {
        reject(new Error('Failed to parse server response'));
      }
    };

    xhr.onerror = () => reject(new Error('Network error during upload'));
    xhr.ontimeout = () => reject(new Error('Upload timed out'));
    xhr.timeout = 300000;

    xhr.send(formData);
  });
}

// ── Auth API ─────────────────────────────────────────

export const authApi = {
  login: (email: string, password: string) =>
    request<{ token: string; user: ApiUser }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }).then((data) => {
      setToken(data.token);
      localStorage.setItem('sai_user', JSON.stringify(data.user));
      return data;
    }),

  register: (form: {
    name: string;
    email: string;
    password: string;
    dob?: string;
    age?: string;
    gender?: string;
    location?: string;
  }) =>
    request<{ token: string; user: ApiUser }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(form),
    }).then((data) => {
      setToken(data.token);
      localStorage.setItem('sai_user', JSON.stringify(data.user));
      return data;
    }),

  me: () => request<{ user: ApiUser }>('/auth/me'),

  logout: () => {
    clearToken();
  },

  forgotPassword: (email: string) =>
    request<{ message: string; reset_token: string }>('/auth/forgot-password', {
      method: 'POST',
      body: JSON.stringify({ email }),
    }),

  resetPassword: (token: string, password: string) =>
    request<{ message: string }>('/auth/reset-password', {
      method: 'POST',
      body: JSON.stringify({ token, password }),
    }),

  updateProfile: (data: { name?: string; dob?: string; age?: number | string; gender?: string; location?: string }) =>
    request<{ user: ApiUser; message: string }>('/auth/profile', {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  uploadProfilePhoto: (photo: File) => {
    const formData = new FormData();
    formData.append('photo', photo);
    return uploadWithProgress<{ user: ApiUser; message: string }>('/auth/profile/photo', formData);
  },

  createAdmin: (data: { name: string; email: string; password: string }) =>
    request<{ message: string; admin: ApiAdminSummary }>('/auth/create-admin', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  listAdmins: () =>
    request<{ admins: ApiAdminSummary[] }>('/auth/admins'),

  deleteAdmin: (id: string) =>
    request<{ message: string }>('/auth/admins/' + id, { method: 'DELETE' }),
};

// ── Tests API ────────────────────────────────────────

export const testsApi = {
  getTypes: () =>
    request<{ types: ApiTestType[] }>('/tests/types'),

  submit: (
    data: {
      test_type: string;
      score: number;
      duration: number;
      video?: Blob;
      landmarks_data?: string;
    },
    onProgress?: (pct: number) => void
  ) => {
    const formData = new FormData();
    formData.append('test_type', data.test_type);
    formData.append('score', String(data.score));
    formData.append('duration', String(data.duration));
    if (data.landmarks_data) {
      formData.append('landmarks_data', data.landmarks_data);
    }
    if (data.video) {
      formData.append('video', data.video, `test_${Date.now()}.webm`);
    }

    return uploadWithProgress<{ result: ApiTestSubmitResult }>('/tests/submit', formData, onProgress);
  },

  upload: (
    data: {
      test_type: string;
      video: File;
      score?: number;
    },
    onProgress?: (pct: number) => void
  ) => {
    const formData = new FormData();
    formData.append('test_type', data.test_type);
    formData.append('video', data.video);
    if (data.score !== undefined) {
      formData.append('score', String(data.score));
    }

    return uploadWithProgress<{ result: ApiTestSubmitResult }>('/tests/upload', formData, onProgress);
  },

  getHistory: () =>
    request<{ tests: ApiTestHistoryItem[] }>('/tests/history'),

  getResult: (id: string) =>
    request<{ test: ApiTestSubmitResult & { videoKey?: string } }>(`/tests/${id}`),

  getTestVideoUrl: (id: string) =>
    request<{ url: string }>(`/tests/${id}/video`),
};

// ── Athletes API (Admin) ─────────────────────────────

export const athletesApi = {
  list: (params?: { q?: string; status?: string; region?: string }) => {
    const qs = new URLSearchParams();
    if (params?.q) qs.set('q', params.q);
    if (params?.status) qs.set('status', params.status);
    if (params?.region) qs.set('region', params.region);
    const query = qs.toString();
    return request<{ athletes: ApiAthleteSummary[] }>(`/athletes${query ? '?' + query : ''}`);
  },

  get: (id: string) =>
    request<{ athlete: ApiAthleteDetail }>(`/athletes/${id}`),

  updateStatus: (id: string, status: string) =>
    request<{ message: string; status: string }>(`/athletes/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),

  create: (data: { name: string; email: string; password: string; age?: number; gender?: string; location?: string }) =>
    request<{ message: string; athlete: { id: string; name: string; email: string } }>('/athletes', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
};

// ── Submissions API (Admin) ──────────────────────────

export const submissionsApi = {
  list: (params?: { status?: string; test_type?: string; region?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set('status', params.status);
    if (params?.test_type) qs.set('test_type', params.test_type);
    if (params?.region) qs.set('region', params.region);
    const query = qs.toString();
    return request<{ submissions: ApiSubmission[] }>(`/submissions${query ? '?' + query : ''}`);
  },

  update: (id: string, status: 'approved' | 'flagged', adminRepCount?: number) =>
    request<{ message: string; status: string }>(`/submissions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status, admin_rep_count: adminRepCount }),
    }),

  updateRepCount: (id: string, adminRepCount: number) =>
    request<{ ai_rep_count: number; admin_rep_count: number; difference: number }>(`/submissions/${id}/rep-count`, {
      method: 'PATCH',
      body: JSON.stringify({ admin_rep_count: adminRepCount }),
    }),

  getVideoUrl: (id: string) =>
    request<{ url: string }>(`/submissions/${id}/video`),
};

// ── Leaderboard API ──────────────────────────────────

export const leaderboardApi = {
  get: (params?: { gender?: string; age_group?: string }) => {
    const qs = new URLSearchParams();
    if (params?.gender) qs.set('gender', params.gender);
    if (params?.age_group) qs.set('age_group', params.age_group);
    const query = qs.toString();
    return request<{ leaderboard: ApiLeaderboardEntry[] }>(`/leaderboard${query ? '?' + query : ''}`);
  },
};

// ── Dashboard API ────────────────────────────────────

export const dashboardApi = {
  athlete: () =>
    request<{ stats: ApiAthleteStats }>('/dashboard/athlete'),

  admin: () =>
    request<ApiAdminDashboardData>('/dashboard/admin'),
};

// ── Support API ──────────────────────────────────────
export const supportApi = {
  sendMessage: (data: { name?: string; email?: string; subject: string; message: string; target_role?: string; target_user_id?: string; message_id?: string }) =>
    request<{ message: string }>('/support/message', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  listMessages: () =>
    request<{ messages: ApiSupportMessage[] }>('/support/messages'),
};

// ── Notifications API ────────────────────────────────
export const notificationsApi = {
  broadcast: (data: { title: string; message: string; target: string }) =>
    request<{ message: string }>('/notifications/broadcast', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  send: (data: { title: string; message: string }) =>
    request<{ message: string }>('/notifications/send', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  list: () =>
    request<{ notifications: ApiNotification[] }>('/notifications'),
};

// ── Training API (HeadAdmin) ─────────────────────────
export const trainingApi = {
  upload: (
    data: { test_type: string; label: string; video: File; expected_reps?: number },
    onProgress?: (pct: number) => void
  ) => {
    const formData = new FormData();
    formData.append('test_type', data.test_type);
    formData.append('label', data.label);
    formData.append('video', data.video);
    if (data.expected_reps !== undefined && data.expected_reps !== null) {
      formData.append('expected_reps', String(data.expected_reps));
    }
    return uploadWithProgress<{ message: string; result: ApiTrainingUploadResult }>('/training/upload', formData, onProgress);
  },

  getStatus: () =>
    request<{ training: ApiTrainingStatusItem[] }>('/training/status'),

  getSamples: (testType?: string) => {
    const qs = new URLSearchParams();
    if (testType) qs.set('test_type', testType);
    const query = qs.toString();
    return request<{ samples: ApiTrainingSample[] }>(`/training/samples${query ? '?' + query : ''}`);
  },

  deleteSample: (id: string) =>
    request<{ message: string }>('/training/samples/' + id, { method: 'DELETE' }),

  updateSample: (id: string, data: { expected_reps: number }) =>
    request<{ message: string; expected_reps: number }>('/training/samples/' + id, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  getSampleVideoUrl: (id: string) =>
    request<{ url: string }>(`/training/samples/${id}/video`),

  exportDataset: () =>
    request<{ dataset: Record<string, unknown>[]; total: number }>('/training/export-dataset'),

  getClassifierStats: () =>
    request<{ classifier: ApiClassifierStats }>('/training/classifier-stats'),

  trainModel: (testType?: string) =>
    request<{ form_classifier: Record<string, unknown>; rep_calibrator: Record<string, unknown> }>('/training/train-model', {
      method: 'POST',
      body: JSON.stringify({ test_type: testType }),
    }),
};

export const demoVideosApi = {
  getAll: () =>
    request<{ demos: Record<string, { file_id: string; url: string }> }>('/videos/demo'),

  upload: (testType: string, videoFile: File, onProgress?: (pct: number) => void) => {
    const formData = new FormData();
    formData.append('test_type', testType);
    formData.append('video', videoFile);
    return uploadWithProgress<{ message: string; file_id: string }>('/videos/demo/upload', formData, onProgress);
  },

  delete: (testType: string) =>
    request<{ message: string }>(`/videos/demo/${testType}`, { method: 'DELETE' }),
};
