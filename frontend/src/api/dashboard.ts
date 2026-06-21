import { get } from './request';
import { DashboardStats, RecentTask, ComplianceStatusData } from '@/types';

export const dashboardApi = {
  getStats: () =>
    get<DashboardStats>('/dashboard/stats'),

  getRecentTasks: (limit: number = 10) =>
    get<RecentTask[]>('/dashboard/recent-tasks', { limit }),

  getComplianceStatus: () =>
    get<ComplianceStatusData>('/dashboard/compliance-status'),
};

export default dashboardApi;
