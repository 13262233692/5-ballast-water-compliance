import { get, post, put, del } from './request';
import { Voyage, VoyageCreate, VoyageUpdate, VoyageListResponse } from '@/types';

export const voyageApi = {
  getVoyages: (params?: { page?: number; page_size?: number; keyword?: string; status?: string; ship_id?: number }) =>
    get<VoyageListResponse>('/voyages', params),

  getVoyage: (id: number) =>
    get<Voyage>(`/voyages/${id}`),

  createVoyage: (data: VoyageCreate) =>
    post<Voyage>('/voyages', data),

  updateVoyage: (id: number, data: VoyageUpdate) =>
    put<Voyage>(`/voyages/${id}`, data),

  deleteVoyage: (id: number) =>
    del(`/voyages/${id}`),
};

export default voyageApi;
