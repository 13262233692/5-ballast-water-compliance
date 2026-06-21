import { get, post, put, del } from './request';
import { Ship, ShipCreate, ShipUpdate, ShipListResponse } from '@/types';

export const shipApi = {
  getShips: (params?: { page?: number; page_size?: number; keyword?: string; status?: string }) =>
    get<ShipListResponse>('/ships', params),

  getShip: (id: number) =>
    get<Ship>(`/ships/${id}`),

  createShip: (data: ShipCreate) =>
    post<Ship>('/ships', data),

  updateShip: (id: number, data: ShipUpdate) =>
    put<Ship>(`/ships/${id}`, data),

  deleteShip: (id: number) =>
    del(`/ships/${id}`),
};

export default shipApi;
