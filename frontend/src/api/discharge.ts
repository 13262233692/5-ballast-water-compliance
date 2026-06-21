import { get, post, put } from './request';
import {
  DischargeDeclaration,
  DischargeDeclarationCreate,
  DischargeDeclarationUpdate,
  DischargeDeclarationListResponse,
  ComplianceCheckResult,
} from '@/types';

export const dischargeApi = {
  getDeclarations: (params?: { page?: number; page_size?: number; status?: string; voyage_id?: number; ship_id?: number }) =>
    get<DischargeDeclarationListResponse>('/discharge/declarations', params),

  getDeclaration: (id: number) =>
    get<DischargeDeclaration>(`/discharge/declarations/${id}`),

  createDeclaration: (data: DischargeDeclarationCreate) =>
    post<DischargeDeclaration>('/discharge/declarations', data),

  updateDeclaration: (id: number, data: DischargeDeclarationUpdate) =>
    put<DischargeDeclaration>(`/discharge/declarations/${id}`, data),

  submitDeclaration: (id: number) =>
    put<DischargeDeclaration>(`/discharge/declarations/${id}/submit`),

  checkCompliance: (id: number) =>
    get<ComplianceCheckResult>(`/discharge/declarations/${id}/compliance-check`),

  generateDeclaration: (voyageId: number) =>
    post<DischargeDeclaration>(`/discharge/declarations/generate`, { voyage_id: voyageId }),
};

export default dischargeApi;
