import { get, post, put, del } from './request';
import {
  Port,
  PortCreate,
  PortUpdate,
  PortListResponse,
  DischargeRule,
  DischargeRuleCreate,
  DischargeRuleUpdate,
  DischargeRuleListResponse,
  ImportResult,
} from '@/types';

export const configApi = {
  getPorts: (params?: { page?: number; page_size?: number; keyword?: string; is_whitelist?: boolean }) =>
    get<PortListResponse>('/config/ports', params),

  getPort: (id: number) =>
    get<Port>(`/config/ports/${id}`),

  createPort: (data: PortCreate) =>
    post<Port>('/config/ports', data),

  updatePort: (id: number, data: PortUpdate) =>
    put<Port>(`/config/ports/${id}`, data),

  deletePort: (id: number) =>
    del(`/config/ports/${id}`),

  importPorts: (formData: FormData) =>
    post<ImportResult>('/config/ports/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  getRules: (params?: { page?: number; page_size?: number; rule_type?: string; is_active?: boolean }) =>
    get<DischargeRuleListResponse>('/config/rules', params),

  getRule: (id: number) =>
    get<DischargeRule>(`/config/rules/${id}`),

  createRule: (data: DischargeRuleCreate) =>
    post<DischargeRule>('/config/rules', data),

  updateRule: (id: number, data: DischargeRuleUpdate) =>
    put<DischargeRule>(`/config/rules/${id}`, data),

  deleteRule: (id: number) =>
    del(`/config/rules/${id}`),

  importRules: (formData: FormData) =>
    post<ImportResult>('/config/rules/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
};

export default configApi;
