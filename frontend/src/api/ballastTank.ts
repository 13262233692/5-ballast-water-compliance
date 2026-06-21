import { get, post, put, del } from './request';
import { BallastTank, BallastTankCreate, BallastTankUpdate, BallastTankListResponse } from '@/types';

export const ballastTankApi = {
  getBallastTanks: (params?: { page?: number; page_size?: number; ship_id?: number; keyword?: string }) =>
    get<BallastTankListResponse>('/ballast-tanks', params),

  getBallastTank: (id: number) =>
    get<BallastTank>(`/ballast-tanks/${id}`),

  createBallastTank: (data: BallastTankCreate) =>
    post<BallastTank>('/ballast-tanks', data),

  updateBallastTank: (id: number, data: BallastTankUpdate) =>
    put<BallastTank>(`/ballast-tanks/${id}`, data),

  deleteBallastTank: (id: number) =>
    del(`/ballast-tanks/${id}`),
};

export default ballastTankApi;
