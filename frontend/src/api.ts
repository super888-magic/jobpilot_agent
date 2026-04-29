import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('jobpilot_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export type Job = {
  id: number;
  company: string;
  title: string;
  city: string;
  salary: string;
  jd: string;
  source?: string;
  url?: string;
  tech_stack?: string;
  deadline?: string;
};

export type Recommendation = {
  id: number;
  job: Job;
  match_score: number;
  priority: string;
  reason: string;
  risks: string[];
  suggestions: string[];
  dimensions: Record<string, number>;
};

export type Task = {
  id: number;
  job: Job;
  title: string;
  due_date: string;
  status: string;
  reason: string;
};

export type SampleResume = {
  id: number;
  name: string;
  target_role: string;
  city: string;
  skills: string[];
  project: string;
  pdf: string;
};

export type Dashboard = {
  job_count: number;
  recommendation_count: number;
  task_count: number;
  done_task_count: number;
  todo_task_count: number;
  high_priority_count: number;
  run_count: number;
  top_recommendations: Array<{ company: string; title: string; score: number; priority: string }>;
};

export default api;
